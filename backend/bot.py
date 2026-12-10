import asyncio
import html
import json
import logging
import os
from typing import Any

from aiohttp import ClientSession, ClientTimeout, web
from aiogram import Bot, Dispatcher, F, Router
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.exceptions import TelegramConflictError, TelegramNetworkError
from aiogram.filters import CommandStart
from aiogram.types import (
    KeyboardButton,
    MenuButtonWebApp,
    Message,
    ReplyKeyboardMarkup,
    WebAppInfo,
)
from dotenv import load_dotenv

from client_chat_handlers import client_router
from client_rooms import (
    api_open_room,
    bootstrap_rooms_store,
    get_runtime_stats,
    welcome_personal_chat,
)
from staff_reminders import staff_reply_reminder_loop
from direct_message import send_direct_message

load_dotenv()

BOT_TOKEN = os.environ["BOT_TOKEN"]
WEBAPP_URL = os.environ["WEBAPP_URL"].rstrip("/")
PORT = int(os.getenv("PORT", "8080"))
SELF_URL = os.getenv("RENDER_EXTERNAL_URL", "").rstrip("/")

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
logger = logging.getLogger("sdv_bot")


def load_recipient_ids() -> list[int]:
    """Собирает ID главного админа и до 3 менеджеров без дублей."""
    raw_values = [
        os.getenv("ADMIN_CHAT_ID", ""),
        os.getenv("MANAGER_1_ID", "447208738"),
        os.getenv("MANAGER_2_ID", ""),
        os.getenv("MANAGER_3_ID", ""),
    ]
    ids: list[int] = []
    for raw in raw_values:
        for part in raw.split(","):
            val = part.strip()
            if val and val.lstrip("-").isdigit():
                chat_id = int(val)
                if chat_id not in ids:
                    ids.append(chat_id)
    return ids


RECIPIENT_IDS = load_recipient_ids()

LEAD_ACK_HTML = (
    "✅ <b>Заявка принята!</b>\n"
    "Персональный инженер-куратор СДВ свяжется с вами в течение часа.\n\n"
    "💬 <b>Нужно быстрее?</b> Откройте Mini App — на главной кнопка "
    "«Написать руководству сейчас» (персональный чат только для вас)."
)

router = Router()

MODE_LABELS = {
    "estimate_48h": "📐 План и смета за 48 часов",
    "order_project": "📐 Заказ проекта",
    "order_mount": "🛠 Заказ монтажа",
    "order_service": "⚙️ Обслуживание (ТО)",
    "audit": "🔍 Инженерный аудит",
    "consultation": "📞 Запрос консультации",
    "office_viewing": "🔒 Закрытый просмотр в офисе (NDA)",
    "partner_b2b": "🤝 Партнёрство (Архитекторы / Дизайнеры)",
    "question": "💬 Вопрос инженеру-куратору",
}


def format_admin_lead(data: dict[str, Any], tg_user: Any = None) -> str:
    mode = data.get("mode", "estimate_48h")
    header = MODE_LABELS.get(mode, "📩 Новая заявка СДВ")

    name = html.escape(str(data.get("name") or "Не указано"))
    phone = html.escape(str(data.get("phone") or "Не указан"))
    context_badge = html.escape(str(data.get("contextBadge") or ""))
    project_title = data.get("projectTitle")
    service_title = data.get("serviceTitle")
    area = data.get("area")
    stage = data.get("stage")
    systems = data.get("systems") or []
    comment = data.get("comment")

    tg_id = data.get("telegramUserId") or (tg_user.id if tg_user else None)
    tg_username = data.get("telegramUsername") or (tg_user.username if tg_user else None)

    lines = [
        f"<b>{header}</b>",
        f"<i>Контекст:</i> {context_badge}" if context_badge else "",
        "",
        f"👤 <b>Имя:</b> {name}",
        f"📞 <b>Телефон:</b> <code>{phone}</code>",
    ]

    if project_title:
        lines.append(f"🏛 <b>Объект:</b> {html.escape(str(project_title))}")
    if service_title:
        lines.append(f"⚙️ <b>Раздел:</b> {html.escape(str(service_title))}")
    if area:
        lines.append(f"📏 <b>Площадь:</b> {html.escape(str(area))}")
    if stage:
        lines.append(f"📌 <b>Стадия / Формат:</b> {html.escape(str(stage))}")
    if systems:
        sys_str = ", ".join(html.escape(str(s)) for s in systems)
        lines.append(f"🛠 <b>Системы:</b> {sys_str}")
    if comment:
        lines.append(f"📝 <b>Комментарий:</b> {html.escape(str(comment))}")

    if tg_id or tg_username:
        user_ref = f"@{tg_username}" if tg_username else f"ID: <code>{tg_id}</code>"
        if tg_username and tg_id:
            user_ref = f"@{tg_username} (<code>{tg_id}</code>)"
        lines.append(f"\n✈️ <b>Telegram:</b> {user_ref}")

    return "\n".join(line for line in lines if line is not None and line != "")


async def broadcast_lead(bot: Bot, text: str) -> None:
    """Отправляет заявку главному админу и всем подключённым менеджерам."""
    for chat_id in RECIPIENT_IDS:
        try:
            await bot.send_message(chat_id=chat_id, text=text)
        except Exception as exc:
            logger.warning("Failed to send lead to %s: %s", chat_id, exc)


@router.message(CommandStart())
async def cmd_start(message: Message) -> None:
    if message.from_user and message.text:
        parts = message.text.split(maxsplit=1)
        if len(parts) > 1 and parts[1].startswith("room_"):
            payload = parts[1].replace("room_", "", 1)
            lane: str | None = None
            uid = 0
            if "_" in payload:
                uid_part, lane_part = payload.split("_", 1)
                try:
                    uid = int(uid_part)
                except ValueError:
                    uid = 0
                lane = lane_part.lower() if lane_part else None
            else:
                try:
                    uid = int(payload)
                except ValueError:
                    uid = 0
            if uid == message.from_user.id:
                await welcome_personal_chat(message.bot, message, uid, lane=lane)
                return

    keyboard = ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(
                    text="🏛 Открыть СДВ Инжиниринг",
                    web_app=WebAppInfo(url=WEBAPP_URL),
                )
            ]
        ],
        resize_keyboard=True,
    )

    await message.answer(
        "<b>СДВ Инжиниринг</b> — инженерные системы премиальных домов под ключ (Москва и МО).\n\n"
        "Откройте приложение, чтобы изучить услуги, стандарты тишины ≤25 дБ, "
        "закрытые NDA-объекты и запросить план со сметой за 48 часов.\n\n"
        "💬 <b>Прямая линия руководства</b> — персональный чат на главной Mini App.",
        reply_markup=keyboard,
    )


@router.message(F.web_app_data)
async def handle_web_app_data(message: Message, bot: Bot) -> None:
    try:
        payload = json.loads(message.web_app_data.data)
    except json.JSONDecodeError:
        logger.warning("Invalid JSON from web_app_data: %s", message.web_app_data.data)
        return

    admin_text = format_admin_lead(payload, tg_user=message.from_user)
    await broadcast_lead(bot, admin_text)

    await message.answer(LEAD_ACK_HTML)


@web.middleware
async def cors_middleware(request: web.Request, handler):
    if request.method == "OPTIONS":
        resp = web.Response(status=204)
    else:
        resp = await handler(request)
    resp.headers["Access-Control-Allow-Origin"] = "*"
    resp.headers["Access-Control-Allow-Methods"] = "POST, GET, HEAD, OPTIONS"
    resp.headers["Access-Control-Allow-Headers"] = "Content-Type"
    return resp


def create_http_app(bot: Bot) -> web.Application:
    app = web.Application(middlewares=[cors_middleware])

    async def health(_: web.Request) -> web.Response:
        return web.json_response(
            {
                "status": "ok",
                "build": "ceo-cto-lanes-2026-12-10",
                "recipients": len(RECIPIENT_IDS),
                **get_runtime_stats(),
            }
        )

    async def receive_lead(request: web.Request) -> web.Response:
        try:
            payload = await request.json()
        except Exception:
            return web.json_response({"error": "Invalid JSON"}, status=400)

        admin_text = format_admin_lead(payload)
        await broadcast_lead(bot, admin_text)

        tg_user_id = payload.get("telegramUserId")
        if tg_user_id:
            try:
                await bot.send_message(chat_id=int(tg_user_id), text=LEAD_ACK_HTML)
            except Exception as exc:
                logger.info("Could not DM user %s: %s", tg_user_id, exc)

        return web.json_response({"ok": True})

    app.router.add_get("/", health)
    app.router.add_get("/health", health)
    async def receive_direct_message(request: web.Request) -> web.Response:
        try:
            payload = await request.json()
        except Exception:
            return web.json_response({"error": "Invalid JSON"}, status=400)

        try:
            ok, detail = await send_direct_message(bot, BOT_TOKEN, payload)
        except Exception as exc:
            logger.exception("direct-message failed: %s", exc)
            return web.json_response({"error": "Send failed"}, status=500)

        if not ok:
            status = 403 if detail == "Invalid initData" else 400
            return web.json_response({"error": detail}, status=status)
        return web.json_response({"ok": True})

    async def receive_client_room(request: web.Request) -> web.Response:
        try:
            payload = await request.json()
        except Exception:
            return web.json_response({"error": "Invalid JSON"}, status=400)

        try:
            ok, detail, body = await api_open_room(bot, BOT_TOKEN, payload)
        except Exception as exc:
            logger.exception("client-room failed: %s", exc)
            return web.json_response({"error": "Room setup failed"}, status=500)

        if not ok:
            status = 403 if detail == "Invalid initData" else 503 if "not configured" in detail else 400
            payload_out: dict[str, Any] = {"error": detail, "ok": False}
            if body.get("botUrl"):
                payload_out["botUrl"] = body["botUrl"]
            return web.json_response(payload_out, status=status)
        return web.json_response({"ok": True, **body})

    app.router.add_post("/api/lead", receive_lead)
    app.router.add_post("/api/direct-message", receive_direct_message)
    app.router.add_post("/api/client-room", receive_client_room)
    return app


async def keep_alive_loop() -> None:
    if not SELF_URL:
        logger.info("RENDER_EXTERNAL_URL not set; self-ping disabled.")
        return

    ping_url = f"{SELF_URL}/health"
    timeout = ClientTimeout(total=10)
    logger.info("Keep-alive loop started -> %s", ping_url)

    while True:
        await asyncio.sleep(600)
        try:
            async with ClientSession(timeout=timeout) as session:
                async with session.get(ping_url) as resp:
                    logger.info("Keep-alive ping %s -> %s", ping_url, resp.status)
        except Exception as exc:
            logger.warning("Keep-alive ping failed: %s", exc)


async def on_startup(bot: Bot) -> None:
    logger.info("Lead recipients configured: %s", RECIPIENT_IDS)
    try:
        await bootstrap_rooms_store(bot)
    except Exception as exc:
        logger.exception("Rooms store bootstrap failed: %s", exc)
    try:
        await bot.set_chat_menu_button(
            menu_button=MenuButtonWebApp(
                text="СДВ Инжиниринг",
                web_app=WebAppInfo(url=WEBAPP_URL),
            )
        )
        logger.info("Menu Button configured -> %s", WEBAPP_URL)
    except Exception as exc:
        logger.warning("Could not set menu button: %s", exc)


async def run_polling_forever(dp: Dispatcher, bot: Bot) -> None:
    while True:
        try:
            await bot.delete_webhook(drop_pending_updates=True)
            await dp.start_polling(bot, handle_signals=False)
        except TelegramConflictError:
            logger.warning("Conflict with old instance during deploy. Retrying in 5s...")
            await asyncio.sleep(5)
        except TelegramNetworkError as exc:
            logger.warning("Telegram network error: %s. Retrying in 5s...", exc)
            await asyncio.sleep(5)
        except asyncio.CancelledError:
            break
        except Exception as exc:
            logger.exception("Unexpected polling error: %s. Retrying in 5s...", exc)
            await asyncio.sleep(5)


async def main() -> None:
    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher()
    dp.include_router(router)
    dp.include_router(client_router)
    dp.startup.register(on_startup)

    http_app = create_http_app(bot)
    runner = web.AppRunner(http_app)
    await runner.setup()
    site = web.TCPSite(runner, host="0.0.0.0", port=PORT)
    await site.start()
    logger.info("HTTP server listening on port %s", PORT)

    keep_alive_task = asyncio.create_task(keep_alive_loop())
    reminder_task = asyncio.create_task(staff_reply_reminder_loop(bot))

    try:
        await run_polling_forever(dp, bot)
    finally:
        keep_alive_task.cancel()
        reminder_task.cancel()
        await runner.cleanup()
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
