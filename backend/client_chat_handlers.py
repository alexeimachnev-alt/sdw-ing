# -*- coding: utf-8 -*-
import os

from aiogram import F, Router
from aiogram.types import Message

from client_rooms import relay_client_message, relay_staff_reply

client_router = Router()


def _staff_forum_chat_id() -> int | None:
    raw = os.getenv("STAFF_FORUM_CHAT_ID", "").strip()
    if not raw or not raw.lstrip("-").isdigit():
        return None
    return int(raw)


@client_router.message(F.chat.type == "private")
async def private_client_messages(message: Message) -> None:
    await relay_client_message(message.bot, message)


@client_router.message(F.chat.type.in_({"group", "supergroup"}))
async def staff_forum_messages(message: Message) -> None:
    forum_id = _staff_forum_chat_id()
    if forum_id is None or message.chat.id != forum_id:
        return
    await relay_staff_reply(message.bot, message)