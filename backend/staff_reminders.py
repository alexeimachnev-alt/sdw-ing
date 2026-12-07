# -*- coding: utf-8 -*-
"""Напоминание staff в форум-ветке, если клиент ждёт ответа дольше N часов."""
from __future__ import annotations

import asyncio
import logging
import os
from datetime import datetime, timezone

from aiogram import Bot

from rooms_persistence import commit_rooms, load_rooms

logger = logging.getLogger("sdv_bot.staff_reminders")

CHECK_INTERVAL_SEC = 900


def _parse_iso(value: str | None) -> datetime | None:
    if not value:
        return None
    try:
        return datetime.fromisoformat(value.replace("Z", "+00:00"))
    except ValueError:
        return None


async def run_staff_reply_reminders(bot: Bot) -> int:
    forum_raw = os.getenv("STAFF_FORUM_CHAT_ID", "").strip()
    if not forum_raw or not forum_raw.lstrip("-").isdigit():
        return 0

    forum_id = int(forum_raw)
    hours = float(os.getenv("STAFF_REPLY_REMINDER_HOURS", "4"))
    threshold_sec = max(hours, 0.5) * 3600
    now = datetime.now(timezone.utc)
    sent = 0

    data = load_rooms()
    rooms = data.get("rooms") or {}
    changed = False

    for uid, raw in list(rooms.items()):
        thread_id = int(raw.get("thread_id", 0) or 0)
        if not thread_id:
            continue
        last_client = _parse_iso(raw.get("last_client_at"))
        if not last_client:
            continue
        last_staff = _parse_iso(raw.get("last_staff_at"))
        if last_staff and last_staff >= last_client:
            continue

        waiting_sec = (now - last_client).total_seconds()
        if waiting_sec < threshold_sec:
            continue

        reminder_at = _parse_iso(raw.get("reminder_sent_at"))
        if reminder_at and reminder_at >= last_client:
            continue

        try:
            await bot.send_message(
                chat_id=forum_id,
                message_thread_id=thread_id,
                text=(
                    "⏰ <b>Напоминание</b>: клиент ждёт ответа "
                    f"более {hours:.0f} ч. Ответьте в этой ветке."
                ),
                disable_notification=True,
            )
            raw["reminder_sent_at"] = now.isoformat()
            sent += 1
            changed = True
        except Exception as exc:
            logger.warning("Staff reminder failed uid=%s: %s", uid, exc)

    if changed:
        await commit_rooms(bot, data)
    return sent


async def staff_reply_reminder_loop(bot: Bot) -> None:
    logger.info("Staff reply reminder loop started (every %ss)", CHECK_INTERVAL_SEC)
    while True:
        await asyncio.sleep(CHECK_INTERVAL_SEC)
        try:
            count = await run_staff_reply_reminders(bot)
            if count:
                logger.info("Staff reminders sent: %s", count)
        except Exception as exc:
            logger.warning("Staff reminder loop error: %s", exc)