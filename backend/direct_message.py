# -*- coding: utf-8 -*-
"""POST /api/direct-message — сообщение руководству из Mini App."""
from __future__ import annotations

import html
import logging
import os
from typing import Any

from aiogram import Bot
from aiogram.exceptions import TelegramBadRequest
from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup

from telegram_webapp import parse_webapp_user

logger = logging.getLogger("sdv_bot.direct_message")

RECIPIENT_LABELS = {
    "cto": "Технический директор",
    "ceo": "Генеральный директор",
}


def _chat_id_for(recipient: str) -> int | None:
    key = "CTO_CHAT_ID" if recipient == "cto" else "CEO_CHAT_ID"
    raw = os.getenv(key, "").strip()
    if not raw.lstrip("-").isdigit():
        defaults = {"cto": "551209811", "ceo": "447208738"}
        raw = defaults.get(recipient, "")
    return int(raw) if raw.lstrip("-").isdigit() else None


def _client_button_url(user: dict[str, Any]) -> str | None:
    username = user.get("username")
    user_id = user.get("id")
    if username:
        return f"https://t.me/{username}"
    if user_id:
        return f"tg://user?id={user_id}"
    return None


def format_direct_message_text(
    recipient: str,
    message: str,
    phone: str | None,
    user: dict[str, Any] | None,
) -> str:
    role = RECIPIENT_LABELS.get(recipient, recipient)
    lines = [
        f"<b>✉️ Прямая связь — {html.escape(role)}</b>",
        "",
        f"<b>Сообщение:</b>\n{html.escape(message)}",
    ]
    if phone:
        lines.append(f"\n📞 <b>Телефон:</b> <code>{html.escape(phone)}</code>")
    if user:
        name = " ".join(
            p for p in (user.get("first_name"), user.get("last_name")) if p
        ).strip() or "Клиент"
        uname = user.get("username")
        uid = user.get("id")
        lines.append(f"\n👤 <b>Клиент:</b> {html.escape(name)}")
        if uname:
            lines.append(f"✈️ @{html.escape(str(uname))}")
        if uid:
            lines.append(f"ID: <code>{uid}</code>")
    return "\n".join(lines)


async def send_direct_message(bot: Bot, bot_token: str, payload: dict[str, Any]) -> tuple[bool, str]:
    recipient = str(payload.get("recipient") or "").lower()
    if recipient not in ("cto", "ceo"):
        return False, "Invalid recipient"

    message = str(payload.get("message") or "").strip()
    if not message:
        return False, "Message required"

    init_data = str(payload.get("initData") or "")
    user = parse_webapp_user(init_data, bot_token)
    if not user:
        return False, "Invalid initData"

    phone = str(payload.get("phone") or "").strip() or None
    chat_id = _chat_id_for(recipient)
    if chat_id is None:
        return False, "Recipient not configured"

    text = format_direct_message_text(recipient, message, phone, user)
    button_url = _client_button_url(user)
    markup = None
    if button_url:
        markup = InlineKeyboardMarkup(
            inline_keyboard=[[InlineKeyboardButton(text="💬 Написать клиенту", url=button_url)]]
        )

    try:
        await bot.send_message(chat_id=chat_id, text=text, reply_markup=markup)
    except TelegramBadRequest as exc:
        err = str(exc)
        if "BUTTON_USER_PRIVACY_RESTRICTED" in err or "button_user_privacy_restricted" in err.lower():
            logger.info("Privacy-restricted chat button; sending without URL button")
            await bot.send_message(chat_id=chat_id, text=text + "\n\n<i>Кнопка чата недоступна — настройки приватности клиента.</i>")
        else:
            raise

    return True, "ok"