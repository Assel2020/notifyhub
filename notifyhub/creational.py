"""CREATIONAL patterns: Singleton, Factory Method, Builder."""
from __future__ import annotations
from typing import Callable, Dict
from .adapters import EmailChannel, PushChannel, SmsChannel, TelegramChannel
from .channels import Channel
from .models import ChannelType, Message, Priority
from .providers import FcmService, SmsGateway, SmtpClient, TelegramBotApi


class Config:
    """Singleton: one shared configuration object."""
    _instance: "Config | None" = None

    def __new__(cls):
        if cls._instance is None:
            cls._instance = super().__new__(cls)
            cls._instance.settings = {"retry_attempts": 3, "sms_limit": 160}
        return cls._instance

    @classmethod
    def reset(cls) -> None:
        cls._instance = None


class ChannelFactory:
    """Factory: creates a channel by type; open for extension via register()."""

    def __init__(self):
        self._creators: Dict[ChannelType, Callable[[], Channel]] = {
            ChannelType.EMAIL: lambda: EmailChannel(SmtpClient()),
            ChannelType.SMS: lambda: SmsChannel(SmsGateway()),
            ChannelType.PUSH: lambda: PushChannel(FcmService()),
            ChannelType.TELEGRAM: lambda: TelegramChannel(TelegramBotApi()),
        }

    def register(self, ctype: ChannelType, creator: Callable[[], Channel]) -> None:
        self._creators[ctype] = creator

    def create(self, ctype: ChannelType) -> Channel:
        try:
            return self._creators[ctype]()
        except KeyError:
            raise ValueError(f"unknown channel type: {ctype}") from None


class MessageBuilder:
    """Builder: step-by-step construction of an immutable Message."""

    def __init__(self):
        self._recipient = ""
        self._body = ""
        self._subject = ""
        self._priority = Priority.NORMAL
        self._meta: Dict[str, str] = {}

    def to(self, recipient: str): self._recipient = recipient; return self
    def body(self, text: str): self._body = text; return self
    def subject(self, text: str): self._subject = text; return self
    def priority(self, p: Priority): self._priority = p; return self
    def meta(self, k: str, v: str): self._meta[k] = v; return self

    def build(self) -> Message:
        if not self._body:
            raise ValueError("message body is required")
        return Message(self._recipient, self._body, self._subject, self._priority, dict(self._meta))
