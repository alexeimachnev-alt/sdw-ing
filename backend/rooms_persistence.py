# -*- coding: utf-8 -*-
"""Локальный client_rooms.json + резервная копия в закреплённом файле Telegram (General)."""
from __future__ import annotations

import asyncio
import json
import logging
import os
import re
from copy import deepcopy
from pathlib import Path
from typing import Any

from aiogram import Bot
from aiogram.methods import DeleteMessage, EditMessageMedia, PinChatMessage
from aiogram.types import BufferedInputFile, InputMediaDocument, Message

logger = logging.getLogger("sdv_bot.rooms_persistence")

DATA_PATH = Path(os.getenv("CLIENT_ROOMS_DB", "client_rooms.json"))
BACKUP_FILENAME = "client_rooms_backup.json"
CAPTION_MARKER = "#SDW_ROOMS_DB"
BACKUP_CAPTION = (
    f"{CAPTION_MARKER}\n"
    "Системная база чатов (не удалять и не откреплять)"
)

_TOPIC_UID_RE = re.compile(r"\[(\d{5,})\]\s*$")

_rooms_lock = asyncio.Lock()
_cache: dict[str, Any] | None = None
_backup_message_id: int | None = None


def _empty_store() -> dict[str, Any]:
    return {"rooms": {}, "meta": {"backup_message_id": None}}


def _read_disk() -> dict[str, Any]:
    if not DATA_PATH.exists():
        return _empty_store()
    try:
        raw = json.loads(DATA_PATH.read_text(encoding="utf-8"))
    except Exception:
        logger.warning("Corrupt %s, resetting structure", DATA_PATH)
        return _empty_store()
    if "rooms" not in raw or not isinstance(raw["rooms"], dict):
        raw["rooms"] = {}
    meta = raw.get("meta")
    if not isinstance(meta, dict):
        raw["meta"] = {"backup_message_id": None}
    return raw


def _write_disk(data: dict[str, Any]) -> None:
    DATA_PATH.parent.mkdir(parents=True, exist_ok=True)
    DATA_PATH.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def _merge_stores(local: dict[str, Any], remote: dict[str, Any]) -> dict[str, Any]:
    """Объединение: при конфликте по user_id побеждает запись из remote (бэкап)."""
    merged = _empty_store()
    merged["rooms"] = deepcopy(local.get("rooms") or {})
    for uid, entry in (remote.get("rooms") or {}).items():
        merged["rooms"][str(uid)] = entry
    r_meta = remote.get("meta") if isinstance(remote.get("meta"), dict) else {}
    l_meta = local.get("meta") if isinstance(local.get("meta"), dict) else {}
    mid = r_meta.get("backup_message_id") or l_meta.get("backup_message_id")
    merged["meta"] = {"backup_message_id": mid}
    return merged


def load_rooms() -> dict[str, Any]:
    """Синхронное чтение (кэш после init или с диска)."""
    global _cache
    if _cache is not None:
        return deepcopy(_cache)
    return deepcopy(_read_disk())


def get_backup_message_id() -> int | None:
    return _backup_message_id


def _set_cache(data: dict[str, Any]) -> None:
    global _cache, _backup_message_id
    _cache = deepcopy(data)
    meta = _cache.get("meta") if isinstance(_cache.get("meta"), dict) else {}
    bid = meta.get("backup_message_id")
    _backup_message_id = int(bid) if bid else None


def store_json_bytes(data: dict[str, Any]) -> bytes:
    payload = deepcopy(data)
    meta = payload.setdefault("meta", {})
    if _backup_message_id:
        meta["backup_message_id"] = _backup_message_id
    return json.dumps(payload, ensure_ascii=False, indent=2).encode("utf-8")


def parse_uid_from_topic_name(name: str | None) -> int | None:
    if not name:
        return None
    m = _TOPIC_UID_RE.search(name.strip())
    if not m:
        return None
    try:
        return int(m.group(1))
    except ValueError:
        return None


def _forum_chat_id() -> int | None:
    raw = os.getenv("STAFF_FORUM_CHAT_ID", "").strip()
    if not raw or not raw.lstrip("-").isdigit():
        return None
    return int(raw)


def _pinned_is_backup(message: Message | None) -> bool:
    if not message or not message.document:
        return False
    fname = (message.document.file_name or "").strip()
    caption = message.caption or ""
    return fname == BACKUP_FILENAME or CAPTION_MARKER in caption


async def _download_document(bot: Bot, message: Message) -> dict[str, Any] | None:
    if not message.document:
        return None
    try:
        tg_file = await bot.get_file(message.document.file_id)
        buf = await bot.download_file(tg_file.file_path)
        if buf is None:
            return None
        raw = buf.read() if hasattr(buf, "read") else buf
        return json.loads(raw.decode("utf-8"))
    except Exception as exc:
        logger.warning("Failed to download rooms backup: %s", exc)
        return None


async def restore_from_pinned_on_startup(bot: Bot) -> None:
    """Старт: восстановить client_rooms.json из закреплённого файла в staff-форуме."""
    forum_id = _forum_chat_id()
    if forum_id is None:
        logger.info("STAFF_FORUM_CHAT_ID not set; Telegram rooms restore skipped.")
        _set_cache(_read_disk())
        return

    local = _read_disk()
    remote: dict[str, Any] | None = None
    pinned_mid: int | None = None

    try:
        chat = await bot.get_chat(forum_id)
        pinned = getattr(chat, "pinned_message", None)
        if _pinned_is_backup(pinned):
            pinned_mid = pinned.message_id
            remote = await _download_document(bot, pinned)
    except Exception as exc:
        logger.warning("get_chat / pinned restore failed: %s", exc)

    if remote:
        merged = _merge_stores(local, remote)
        if pinned_mid:
            merged.setdefault("meta", {})["backup_message_id"] = pinned_mid
        _write_disk(merged)
        _set_cache(merged)
        logger.info(
            "Rooms restored from Telegram backup (%s rooms)",
            len(merged.get("rooms", {})),
        )
    else:
        _set_cache(local)
        logger.info("Rooms loaded from disk (%s rooms)", len(local.get("rooms", {})))


async def _send_new_backup_document(
    bot: Bot,
    forum_id: int,
    data: dict[str, Any],
) -> int:
    global _backup_message_id
    content = store_json_bytes(data)
    doc = BufferedInputFile(content, filename=BACKUP_FILENAME)
    sent = await bot.send_document(
        chat_id=forum_id,
        document=doc,
        caption=BACKUP_CAPTION,
        disable_notification=True,
    )
    try:
        await bot(
            PinChatMessage(
                chat_id=forum_id,
                message_id=sent.message_id,
                disable_notification=True,
            )
        )
    except Exception as exc:
        logger.warning("pin_chat_message failed: %s", exc)

    old_id = _backup_message_id
    _backup_message_id = sent.message_id
    if old_id and old_id != sent.message_id:
        try:
            await bot(DeleteMessage(chat_id=forum_id, message_id=old_id))
        except Exception as exc:
            logger.info("Could not delete old backup message %s: %s", old_id, exc)
    return sent.message_id


async def sync_backup_to_telegram(bot: Bot, data: dict[str, Any]) -> None:
    """Обновить закреплённый JSON в General (edit или новая отправка)."""
    forum_id = _forum_chat_id()
    if forum_id is None:
        return

    content = store_json_bytes(data)
    mid = _backup_message_id or (data.get("meta") or {}).get("backup_message_id")

    if mid:
        try:
            media = InputMediaDocument(
                media=BufferedInputFile(content, filename=BACKUP_FILENAME),
                caption=BACKUP_CAPTION,
            )
            await bot(
                EditMessageMedia(
                    chat_id=forum_id,
                    message_id=int(mid),
                    media=media,
                )
            )
            _backup_message_id = int(mid)
            return
        except Exception as exc:
            logger.warning("edit_message_media failed (%s), sending new backup", exc)

    new_id = await _send_new_backup_document(bot, forum_id, data)
    data.setdefault("meta", {})["backup_message_id"] = new_id


async def commit_rooms(bot: Bot | None, data: dict[str, Any]) -> None:
    """Атомарно: диск + кэш + (опционально) Telegram backup."""
    global _backup_message_id
    async with _rooms_lock:
        if _backup_message_id:
            data.setdefault("meta", {})["backup_message_id"] = _backup_message_id
        _write_disk(data)
        _set_cache(data)
        if bot is not None:
            try:
                await sync_backup_to_telegram(bot, data)
                data.setdefault("meta", {})["backup_message_id"] = _backup_message_id
                _write_disk(data)
                _set_cache(data)
            except Exception as exc:
                logger.warning("Telegram backup sync failed (rooms saved locally): %s", exc)