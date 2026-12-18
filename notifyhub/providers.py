"""Fake third-party SDKs with *incompatible* interfaces.
They are wrapped by Adapters (see adapters.py)."""
from __future__ import annotations


class SmtpClient:
    def __init__(self, fail_times: int = 0):
        self.fail_times = fail_times
        self.outbox: list[tuple[str, str, str]] = []

    def send_mail(self, to_addr: str, title: str, text: str) -> int:
        if self.fail_times > 0:
            self.fail_times -= 1
            return 500
        self.outbox.append((to_addr, title, text))
        return 250


class SmsGateway:
    def __init__(self, available: bool = True):
        self.available = available
        self.sent: list[tuple[str, str]] = []

    def push_sms(self, phone: str, payload: str) -> bool:
        if not self.available:
            return False
        self.sent.append((phone, payload))
        return True


class FcmService:
    def __init__(self):
        self.sent: list[dict] = []

    def notify_device(self, token: str, data: dict) -> dict:
        self.sent.append({"token": token, **data})
        return {"status": "ok"}


class TelegramBotApi:
    def __init__(self):
        self.sent: list[tuple[str, str]] = []

    def sendMessage(self, chat_id: str, text: str) -> dict:  # noqa: N802
        self.sent.append((chat_id, text))
        return {"ok": True}
