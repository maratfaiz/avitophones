from __future__ import annotations

import logging
from typing import Protocol

import httpx

from app.config import get_settings

logger = logging.getLogger(__name__)
settings = get_settings()


class NotificationSender(Protocol):
    def send(self, destination: str, message: str) -> None: ...


class TelegramSender:
    """Sends via the Telegram Bot API when TELEGRAM_BOT_TOKEN is
    configured; otherwise degrades to logging what would have been sent, so
    the notification pipeline is exercisable in dev/tests without a real
    bot."""

    def send(self, destination: str, message: str) -> None:
        if not settings.telegram_bot_token:
            logger.info("telegram (no bot token configured): to=%s message=%s", destination, message)
            return

        response = httpx.post(
            f"https://api.telegram.org/bot{settings.telegram_bot_token}/sendMessage",
            json={"chat_id": destination, "text": message},
            timeout=10,
        )
        response.raise_for_status()


class EmailSender:
    """Placeholder: no SMTP/email-provider integration wired up yet - logs
    what would have been sent instead of raising, matching the "заглушка"
    the spec allows for billing/notification providers."""

    def send(self, destination: str, message: str) -> None:
        logger.info("email (not configured): to=%s message=%s", destination, message)


def get_notification_sender(channel: str) -> NotificationSender:
    if channel == "telegram":
        return TelegramSender()
    return EmailSender()
