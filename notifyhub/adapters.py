"""STRUCTURAL: Adapter - make incompatible SDKs fit the Channel interface."""
from __future__ import annotations
from .channels import Channel
from .models import ChannelType, DeliveryError, Message
from .providers import FcmService, SmsGateway, SmtpClient, TelegramBotApi


class EmailChannel(Channel):
    type = ChannelType.EMAIL

    def __init__(self, client: SmtpClient):
        self._c = client
        self._subject = ""

    def validate(self, message: Message) -> None:
        super().validate(message)
        if "@" not in message.recipient:
            raise DeliveryError("invalid email address")
        self._subject = message.subject or "(no subject)"

    def format(self, message: Message) -> str:
        return message.body

    def deliver(self, recipient: str, payload: str) -> None:
        if self._c.send_mail(recipient, self._subject, payload) != 250:
            raise DeliveryError("SMTP error")


class SmsChannel(Channel):
    type = ChannelType.SMS

    def __init__(self, gateway: SmsGateway):
        self._g = gateway

    def validate(self, message: Message) -> None:
        super().validate(message)
        if not message.recipient.lstrip("+").isdigit():
            raise DeliveryError("invalid phone number")

    def format(self, message: Message) -> str:
        return message.body[:160]  # SMS limit

    def deliver(self, recipient: str, payload: str) -> None:
        if not self._g.push_sms(recipient, payload):
            raise DeliveryError("SMS gateway unavailable")


class PushChannel(Channel):
    type = ChannelType.PUSH

    def __init__(self, service: FcmService):
        self._s = service
        self._title = ""

    def validate(self, message: Message) -> None:
        super().validate(message)
        self._title = message.subject

    def format(self, message: Message) -> str:
        return message.body

    def deliver(self, recipient: str, payload: str) -> None:
        r = self._s.notify_device(recipient, {"title": self._title, "body": payload})
        if r.get("status") != "ok":
            raise DeliveryError("FCM error")


class TelegramChannel(Channel):
    type = ChannelType.TELEGRAM

    def __init__(self, api: TelegramBotApi):
        self._a = api

    def format(self, message: Message) -> str:
        return f"*{message.subject}*\n{message.body}" if message.subject else message.body

    def deliver(self, recipient: str, payload: str) -> None:
        if not self._a.sendMessage(recipient, payload).get("ok"):
            raise DeliveryError("Telegram API error")
