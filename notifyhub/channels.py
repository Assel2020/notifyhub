"""Channel abstraction (target interface) + Template Method."""
from __future__ import annotations
from abc import ABC, abstractmethod
from .models import ChannelType, DeliveryError, DeliveryResult, Message


class Channel(ABC):
    """Template Method: `send` fixes the algorithm, subclasses fill the steps."""
    type: ChannelType

    def send(self, message: Message) -> DeliveryResult:
        self.validate(message)
        payload = self.format(message)
        self.deliver(message.recipient, payload)
        return DeliveryResult(self.type, True, "delivered")

    def validate(self, message: Message) -> None:
        if not message.recipient:
            raise DeliveryError("recipient is empty")

    @abstractmethod
    def format(self, message: Message) -> str: ...

    @abstractmethod
    def deliver(self, recipient: str, payload: str) -> None: ...
