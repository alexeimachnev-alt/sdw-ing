# -*- coding: utf-8 -*-
"""Персональный «чат» на клиента: ЛС с ботом ↔ отдельная ветка (топик) в форум-группе staff."""
from __future__ import annotations

import html
import logging
import os
from dataclasses import dataclass
from datetime import datetime, timezone
from typing import Any

import aiohttp
from aiogram import Bot
from aiogram.methods import CreateForumTopic
from aiogram.types import Message

from rooms_persistence import (
    commit_rooms,
    load_rooms,
    parse_uid_from_topic_name,
    restore_from_pinned_on_startup,
)
from telegram_webapp import parse_webapp_user

logger = logging.getLogger("sdv_bot.client_rooms")

LANE_TITLES = {
    "cto": "Техдиректор",
    "ceo": "Гендиректор",
    "partner": "Партнёрство B2B",
}

LANE_FROM_TITLE = {
    "техдиректор": "cto",
    "гендиректор": "ceo",
    "партнёрство": "partner",
    "b2b": "partner",
}

CHAT_INPUT_HINT = (
    "📝 <b>Как написать в этом чате</b>\n"
    "Внизу экрана — строка сообщения в Telegram.\n"
    "• Слева — <b>скрепка 📎</b>: прикрепите фото, план, PDF или другой файл.\n"
    "• Справа от скрепки — поле текста: напишите сообщение и нажмите отправить.\n"
    "Всё, что вы отправите здесь, увидит только команда СДВ по выбранному направлению."
)

ATTACHMENT_HINT = (
    "📎 Файлы отправляйте через <b>скрепку</b> слева от поля ввода; текст — в поле справа от скрепки."
)


@dataclass
class ClientRoom:
    user_id: int
    thread_id: int
    lane: str
    title: str


def _infer_lane_from_title(title: str) -> str:
    low = title.lower()
    for key, lane in LANE_FROM_TITLE.items():
        if key in low:
            return lane
    return "cto"


def _room_key(user_id: int, lane: str) -> str:
    return f"{int(user_id)}:{lane}"


def _normalize_rooms_inplace(data: dict[str, Any]) -> bool:
    """Старый формат rooms[user_id] → rooms[user_id:lane]; активная ветка в active_lanes."""
    rooms = data.get("rooms")
    if not isinstance(rooms, dict):
        data["rooms"] = {}
        rooms = data["rooms"]
    active = data.get("active_lanes")
    if not isinstance(active, dict):
        data["active_lanes"] = {}
        active = data["active_lanes"]

    changed = False
    migrated: dict[str, Any] = {}
    for key, raw in list(rooms.items()):
        if not isinstance(raw, dict):
            changed = True
            continue
        if ":" in str(key):
            migrated[str(key)] = raw
            continue
        lane = str(raw.get("lane") or "cto")
        if lane not in LANE_TITLES:
            lane = "cto"
        new_key = _room_key(int(key), lane)
        migrated[new_key] = raw
        if str(key) not in active:
            active[str(key)] = lane
        changed = True

    if changed or migrated != rooms:
        data["rooms"] = migrated
        changed = True
    return changed


def _rooms_snapshot() -> dict[str, Any]:
    data = load_rooms()
    if _normalize_rooms_inplace(data):
        # Нормализация только в памяти до следующего commit; диск обновится при записи.
        pass
    return data


def get_active_lane(user_id: int) -> str:
    data = _rooms_snapshot()
    lane = str((data.get("active_lanes") or {}).get(str(user_id)) or "cto")
    return lane if lane in LANE_TITLES else "cto"


async def set_active_lane(bot: Bot, user_id: int, lane: str) -> None:
    lane = lane if lane in LANE_TITLES else "cto"
    data = load_rooms()
    _normalize_rooms_inplace(data)
    data.setdefault("active_lanes", {})[str(user_id)] = lane
    await commit_rooms(bot, data)


def get_room(user_id: int, lane: str | None = None) -> ClientRoom | None:
    data = _rooms_snapshot()
    rooms = data.get("rooms") or {}
    uid = int(user_id)
    target_lane = lane if lane in LANE_TITLES else get_active_lane(uid)

    raw = rooms.get(_room_key(uid, target_lane))
    if not raw:
        # Запас: единственная комната пользователя (после миграции или старые данные).
        matches = [
            entry
            for entry in rooms.values()
            if isinstance(entry, dict) and int(entry.get("user_id", 0) or 0) == uid
        ]
        if len(matches) == 1:
            raw = matches[0]
        elif matches:
            for entry in matches:
                if str(entry.get("lane") or "") == target_lane:
                    raw = entry
                    break

    if not raw:
        return None
    return ClientRoom(
        user_id=int(raw["user_id"]),
        thread_id=int(raw["thread_id"]),
        lane=str(raw.get("lane") or target_lane),
        title=str(raw.get("title") or ""),
    )


def _now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def get_runtime_stats() -> dict[str, int]:
    data = load_rooms()
    meta = data.get("meta") if isinstance(data.get("meta"), dict) else {}
    return {
        "rooms_count": len(data.get("rooms") or {}),
        "client_room_opens": int(meta.get("client_room_opens", 0)),
    }


async def _increment_room_opens(bot: Bot) -> None:
    try:
        data = load_rooms()
        meta = data.setdefault("meta", {})
        meta["client_room_opens"] = int(meta.get("client_room_opens", 0)) + 1
        await commit_rooms(bot, data)
    except Exception as exc:
        logger.warning("increment room opens failed: %s", exc)


async def _patch_room(bot: Bot, user_id: int, lane: str | None = None, **fields: Any) -> None:
    data = load_rooms()
    _normalize_rooms_inplace(data)
    room = get_room(user_id, lane)
    if not room:
        return
    key = _room_key(room.user_id, room.lane)
    if key not in data["rooms"]:
        return
    data["rooms"][key].update(fields)
    await commit_rooms(bot, data)


def get_user_by_thread(thread_id: int) -> int | None:
    data = load_rooms()["rooms"]
    for uid, raw in data.items():
        if int(raw.get("thread_id", 0)) == thread_id:
            return int(uid)
    return None


def _client_title(user: dict[str, Any], lane: str) -> str:
    """Название ветки с Telegram ID клиента в конце (для восстановления после редеплоя)."""
    uid = int(user["id"])
    name = " ".join(
        p for p in (user.get("first_name"), user.get("last_name")) if p
    ).strip() or "Клиент"
    uname = user.get("username")
    lane_label = LANE_TITLES.get(lane, lane)
    if uname:
        base = f"{name} (@{uname}) · {lane_label} [{uid}]"
    else:
        base = f"{name} · {lane_label} [{uid}]"
    if len(base) > 128:
        # Сохраняем суффикс [uid] целиком
        suffix = f" · {lane_label} [{uid}]"
        max_name = 128 - len(suffix)
        trimmed = (name[: max(1, max_name - 3)] + "…") if max_name > 4 else name[:1]
        base = f"{trimmed}{suffix}"
    return base[:128]


async def _upsert_room_record(
    bot: Bot,
    *,
    user_id: int,
    thread_id: int,
    lane: str,
    title: str,
) -> ClientRoom:
    data = load_rooms()
    _normalize_rooms_inplace(data)
    key = _room_key(user_id, lane)
    prev = data["rooms"].get(key) or {}
    data["rooms"][key] = {
        "user_id": user_id,
        "thread_id": thread_id,
        "lane": lane,
        "title": title,
        "status": prev.get("status") or "open",
        "last_client_at": prev.get("last_client_at"),
        "last_staff_at": prev.get("last_staff_at"),
        "reminder_sent_at": prev.get("reminder_sent_at"),
    }
    data.setdefault("active_lanes", {})[str(user_id)] = lane
    await commit_rooms(bot, data)
    return ClientRoom(user_id=user_id, thread_id=thread_id, lane=lane, title=title)


async def _fetch_forum_topic_name(bot: Bot, chat_id: int, thread_id: int) -> str | None:
    """Имя топика: aiogram GetForumTopic (если есть) или прямой вызов Telegram API."""
    try:
        from aiogram.methods import GetForumTopic

        topic = await bot(GetForumTopic(chat_id=chat_id, message_thread_id=thread_id))
        return topic.name
    except ImportError:
        pass
    except Exception as exc:
        logger.debug("GetForumTopic failed thread=%s: %s", thread_id, exc)

    token = getattr(bot, "token", None)
    if not token:
        return None
    url = f"https://api.telegram.org/bot{token}/getForumTopic"
    try:
        timeout = aiohttp.ClientTimeout(total=15)
        async with aiohttp.ClientSession(timeout=timeout) as session:
            async with session.post(
                url,
                json={"chat_id": chat_id, "message_thread_id": thread_id},
            ) as resp:
                payload = await resp.json(content_type=None)
                if payload.get("ok"):
                    return (payload.get("result") or {}).get("name")
    except Exception as exc:
        logger.debug("HTTP getForumTopic failed thread=%s: %s", thread_id, exc)
    return None


async def _resolve_topic_name(bot: Bot, message: Message) -> str | None:
    forum_id = int(os.environ["STAFF_FORUM_CHAT_ID"])
    thread_id = message.message_thread_id
    if thread_id is None:
        return None

    reply = message.reply_to_message
    if reply and reply.forum_topic_created:
        return reply.forum_topic_created.name

    return await _fetch_forum_topic_name(bot, forum_id, thread_id)


async def _recover_user_id_for_thread(bot: Bot, message: Message) -> int | None:
    thread_id = message.message_thread_id
    if thread_id is None:
        return None

    topic_name = await _resolve_topic_name(bot, message)
    uid = parse_uid_from_topic_name(topic_name)
    if uid is None:
        return None

    lane = _infer_lane_from_title(topic_name or "")
    title = topic_name or f"Клиент [{uid}]"
    await _upsert_room_record(
        bot,
        user_id=uid,
        thread_id=thread_id,
        lane=lane,
        title=title,
    )
    logger.info("Rehydrated room uid=%s thread=%s from topic title", uid, thread_id)
    return uid


async def ensure_client_room(
    bot: Bot,
    user: dict[str, Any],
    lane: str,
) -> ClientRoom:
    lane = lane if lane in LANE_TITLES else "cto"
    uid = int(user["id"])
    existing = get_room(uid, lane)
    if existing:
        await set_active_lane(bot, uid, lane)
        return existing

    forum_id = int(os.environ["STAFF_FORUM_CHAT_ID"])
    title = _client_title(user, lane)
    topic = await bot(CreateForumTopic(chat_id=forum_id, name=title))
    thread_id = topic.message_thread_id

    room = await _upsert_room_record(
        bot,
        user_id=uid,
        thread_id=thread_id,
        lane=lane,
        title=title,
    )

    uname = user.get("username")
    intro = (
        f"<b>Новый персональный диалог</b>\n"
        f"👤 {html.escape(title)}\n"
        f"ID клиента: <code>{uid}</code>\n\n"
        f"Отвечайте <b>в этой ветке</b> — сообщение уйдёт клиенту в чат с ботом."
    )
    if uname:
        intro += f"\n✈️ Открыть профиль: @{html.escape(str(uname))}"
    try:
        await bot.send_message(chat_id=forum_id, message_thread_id=thread_id, text=intro)
    except Exception as exc:
        logger.warning("Forum intro message failed uid=%s: %s", uid, exc)
    await set_active_lane(bot, uid, lane)
    logger.info("Created client room uid=%s lane=%s thread=%s", uid, lane, thread_id)
    return room


def bot_chat_url(username: str) -> str:
    """Прямо в ЛС с ботом, без /start — клиент сразу попадает в чат."""
    user = (username or "").lstrip("@")
    return f"https://t.me/{user}"


def bot_deeplink(username: str, user_id: int) -> str:
    user = (username or "").lstrip("@")
    return f"https://t.me/{user}?start=room_{user_id}"


def client_channel_welcome_html(room: ClientRoom) -> str:
    lane_title = html.escape(LANE_TITLES.get(room.lane, room.lane))
    return (
        "<b>Ваш персональный канал с руководством СДВ</b>\n\n"
        f"Сейчас открыт диалог: <b>{lane_title}</b>.\n"
        "Пишите в этом окне чата с ботом — сообщение попадёт только в закрытую рабочую ветку "
        "по этому направлению. Другие клиенты ваши сообщения не видят.\n\n"
        f"{CHAT_INPUT_HINT}\n\n"
        f"{ATTACHMENT_HINT}"
    )


async def notify_client_channel_ready(bot: Bot, user_id: int, room: ClientRoom) -> None:
    try:
        await bot.send_message(
            chat_id=user_id,
            text=client_channel_welcome_html(room),
        )
    except Exception as exc:
        logger.info("Welcome DM to client %s skipped: %s", user_id, exc)


async def api_open_room(bot: Bot, bot_token: str, payload: dict[str, Any]) -> tuple[bool, str, dict[str, Any]]:
    init_data = str(payload.get("initData") or "")
    user = parse_webapp_user(init_data, bot_token)
    if not user or "id" not in user:
        return False, "Invalid initData", {}

    forum = os.getenv("STAFF_FORUM_CHAT_ID", "").strip()
    username = os.getenv("BOT_USERNAME", "").strip()
    if not forum or not forum.lstrip("-").isdigit():
        return False, "STAFF_FORUM_CHAT_ID not configured", {}
    if not username:
        me = await bot.get_me()
        username = me.username or ""

    lane = str(payload.get("lane") or "cto").lower()
    if lane not in LANE_TITLES:
        lane = "cto"

    link = bot_chat_url(username)
    if not link or link == "https://t.me/":
        return False, "BOT_USERNAME not configured", {}

    try:
        room = await ensure_client_room(bot, user, lane)
    except Exception as exc:
        logger.exception("ensure_client_room failed uid=%s: %s", user.get("id"), exc)
        return False, "Room setup failed", {"botUrl": link}

    await _increment_room_opens(bot)
    await notify_client_channel_ready(bot, room.user_id, room)

    data = load_rooms()
    _normalize_rooms_inplace(data)
    status = str(
        (data.get("rooms") or {})
        .get(_room_key(room.user_id, room.lane), {})
        .get("status")
        or "open"
    )
    return True, "ok", {
        "botUrl": link,
        "threadId": room.thread_id,
        "status": status,
        "lane": room.lane,
        "laneTitle": LANE_TITLES.get(room.lane, room.lane),
    }


def format_client_message(message: Message) -> str:
    user = message.from_user
    name = user.full_name if user else "Клиент"
    body = message.text or message.caption or "[вложение]"
    return f"<b>Клиент:</b> {html.escape(name)}\n{html.escape(body)}"


async def relay_client_message(bot: Bot, message: Message) -> bool:
    if not message.from_user or message.chat.type != "private":
        return False
    if message.text and message.text.startswith("/"):
        return False

    lane = get_active_lane(message.from_user.id)
    room = get_room(message.from_user.id, lane)
    if not room:
        await message.answer(
            "Сначала откройте «Прямая связь с руководством» в приложении СДВ и выберите "
            "<b>техдиректора</b> или <b>гендиректора</b> — для каждого направления свой канал."
        )
        return True

    forum_id = int(os.environ["STAFF_FORUM_CHAT_ID"])
    if message.text:
        await bot.send_message(
            chat_id=forum_id,
            message_thread_id=room.thread_id,
            text=format_client_message(message),
        )
    else:
        await bot.copy_message(
            chat_id=forum_id,
            message_thread_id=room.thread_id,
            from_chat_id=message.chat.id,
            message_id=message.message_id,
        )
        await bot.send_message(
            chat_id=forum_id,
            message_thread_id=room.thread_id,
            text=f"<i>↑ от {html.escape(message.from_user.full_name)}</i>",
        )

    lane_label = LANE_TITLES.get(room.lane, room.lane)
    await message.answer(
        "🟡 <b>Статус:</b> сообщение передано руководству "
        f"(<b>{html.escape(lane_label)}</b>). Ожидайте ответ в этом чате."
    )
    await _patch_room(
        bot,
        message.from_user.id,
        lane=room.lane,
        status="awaiting_staff",
        last_client_at=_now_iso(),
    )
    return True


async def _deliver_staff_reply_to_client(bot: Bot, message: Message, user_id: int) -> None:
    if message.text and message.text.startswith("/"):
        return

    await bot.send_message(
        chat_id=user_id,
        text="🟢 <b>Статус:</b> ответ от руководства СДВ",
    )

    prefix = f"<b>СДВ:</b> {html.escape(message.from_user.full_name if message.from_user else 'СДВ')}\n"
    if message.text:
        await bot.send_message(chat_id=user_id, text=prefix + html.escape(message.text))
    else:
        await bot.send_message(chat_id=user_id, text=prefix.strip())
        try:
            await bot.copy_message(
                chat_id=user_id,
                from_chat_id=message.chat.id,
                message_id=message.message_id,
            )
        except Exception as exc:
            logger.warning("copy to client failed: %s", exc)

    room = get_room(user_id)
    await _patch_room(
        bot,
        user_id,
        lane=room.lane if room else None,
        status="staff_replied",
        last_staff_at=_now_iso(),
    )


async def relay_staff_reply(bot: Bot, message: Message) -> bool:
    forum_id = int(os.environ["STAFF_FORUM_CHAT_ID"])
    if message.chat.id != forum_id or not message.is_topic_message:
        return False
    if not message.from_user or message.from_user.is_bot:
        return False
    if message.message_thread_id is None:
        return False

    user_id = get_user_by_thread(message.message_thread_id)
    if not user_id:
        user_id = await _recover_user_id_for_thread(bot, message)
    if not user_id:
        return False

    await _deliver_staff_reply_to_client(bot, message, user_id)
    return True


async def welcome_personal_chat(
    bot: Bot,
    message: Message,
    user_id: int,
    *,
    lane: str | None = None,
) -> None:
    if lane in LANE_TITLES:
        await set_active_lane(bot, user_id, lane)
    room = get_room(user_id, lane)
    if not room:
        await message.answer(
            "Персональный канал ещё не создан. "
            "Откройте Mini App → «Прямая связь с руководством» и выберите нужного руководителя."
        )
        return
    await message.answer(client_channel_welcome_html(room))


async def bootstrap_rooms_store(bot: Bot) -> None:
    """Вызывается из on_startup бота."""
    await restore_from_pinned_on_startup(bot)
    data = load_rooms()
    if _normalize_rooms_inplace(data):
        await commit_rooms(bot, data)