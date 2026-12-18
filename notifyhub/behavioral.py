"""BEHAVIORAL patterns: Strategy, Observer, Chain of Responsibility, Command."""
from __future__ import annotations
from abc import ABC, abstractmethod
from collections import deque
from typing import Callable, Deque, Dict, List, Optional
from .channels import Channel
from .models import ChannelType, DeliveryError, DeliveryResult, Message, Priority


# ---------- Strategy: how a message is routed over channels ----------
class DeliveryStrategy(ABC):
    @abstractmethod
    def deliver(self, channels: List[Channel], message: Message) -> List[DeliveryResult]: ...


class BroadcastStrategy(DeliveryStrategy):
    """Send via every channel; collect all results."""
    def deliver(self, channels, message):
        out = []
        for ch in channels:
            try:
                out.append(ch.send(message))
            except DeliveryError as e:
                out.append(DeliveryResult(ch.type, False, str(e)))
        return out


class FallbackStrategy(DeliveryStrategy):
    """Try channels in order, stop at first success."""
    def deliver(self, channels, message):
        out = []
        for ch in channels:
            try:
                out.append(ch.send(message))
                break
            except DeliveryError as e:
                out.append(DeliveryResult(ch.type, False, str(e)))
        return out


# ---------- Observer: delivery events ----------
class EventBus:
    def __init__(self):
        self._subs: Dict[str, List[Callable[[str, dict], None]]] = {}

    def subscribe(self, event: str, handler: Callable[[str, dict], None]) -> None:
        self._subs.setdefault(event, []).append(handler)

    def unsubscribe(self, event: str, handler) -> None:
        self._subs.get(event, []).remove(handler)

    def publish(self, event: str, payload: dict) -> None:
        for h in list(self._subs.get(event, [])):
            h(event, payload)


class StatsObserver:
    def __init__(self):
        self.sent = self.failed = 0

    def __call__(self, event: str, payload: dict) -> None:
        if event == "delivered": self.sent += 1
        elif event == "failed": self.failed += 1


# ---------- Chain of Responsibility: pre-send filters ----------
class Handler(ABC):
    def __init__(self):
        self._next: Optional["Handler"] = None

    def set_next(self, nxt: "Handler") -> "Handler":
        self._next = nxt
        return nxt

    def handle(self, message: Message) -> Message:
        message = self.process(message)
        return self._next.handle(message) if self._next else message

    @abstractmethod
    def process(self, message: Message) -> Message: ...


class NotEmptyHandler(Handler):
    def process(self, m):
        if not m.body.strip():
            raise DeliveryError("empty body")
        return m


class ProfanityHandler(Handler):
    BAD = {"badword"}

    def process(self, m):
        if any(w in m.body.lower() for w in self.BAD):
            raise DeliveryError("message blocked by profanity filter")
        return m


class TruncateHandler(Handler):
    def __init__(self, limit: int = 1000):
        super().__init__()
        self.limit = limit

    def process(self, m):
        if len(m.body) <= self.limit:
            return m
        return Message(m.recipient, m.body[: self.limit], m.subject, m.priority, m.metadata)


# ---------- Command: queued, undoable sends ----------
class Command(ABC):
    @abstractmethod
    def execute(self) -> List[DeliveryResult]: ...


class SendCommand(Command):
    def __init__(self, service, message: Message):
        self.service, self.message = service, message
        self.cancelled = False

    def execute(self):
        return [] if self.cancelled else self.service.send(self.message)


class CommandQueue:
    """Invoker: higher priority first, FIFO inside a priority; commands can be cancelled."""
    def __init__(self):
        self._q: Dict[Priority, Deque[SendCommand]] = {p: deque() for p in Priority}

    def add(self, cmd: SendCommand) -> None:
        self._q[cmd.message.priority].append(cmd)

    def cancel(self, cmd: SendCommand) -> None:
        cmd.cancelled = True

    def run_all(self) -> List[List[DeliveryResult]]:
        results = []
        for p in sorted(Priority, reverse=True):
            while self._q[p]:
                results.append(self._q[p].popleft().execute())
        return results
