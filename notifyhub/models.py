"""Domain models shared by every layer."""
from __future__ import annotations
from dataclasses import dataclass, field
from enum import Enum
from typing import Dict


class ChannelType(str, Enum):
    EMAIL = "email"
    SMS = "sms"
    PUSH = "push"
    TELEGRAM = "telegram"


class Priority(int, Enum):
    LOW = 1
    NORMAL = 2
    HIGH = 3


@dataclass(frozen=True)
class Message:
    recipient: str
    body: str
    subject: str = ""
    priority: Priority = Priority.NORMAL
    metadata: Dict[str, str] = field(default_factory=dict)


@dataclass
class DeliveryResult:
    channel: ChannelType
    success: bool
    detail: str = ""
    attempts: int = 1


class DeliveryError(Exception):
    """Raised by a channel when a message cannot be delivered."""
