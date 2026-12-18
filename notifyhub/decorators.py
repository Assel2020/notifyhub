"""STRUCTURAL: Decorator - add behaviour to a channel without subclassing."""
from __future__ import annotations
import time
from typing import Callable, List
from .channels import Channel
from .models import DeliveryError, DeliveryResult, Message


class ChannelDecorator(Channel):
    def __init__(self, inner: Channel):
        self._inner = inner
        self.type = inner.type

    def send(self, message: Message) -> DeliveryResult:
        return self._inner.send(message)

    # abstract steps are never called directly on a decorator
    def format(self, message): return self._inner.format(message)
    def deliver(self, recipient, payload): return self._inner.deliver(recipient, payload)


class LoggingChannel(ChannelDecorator):
    def __init__(self, inner: Channel, log: List[str]):
        super().__init__(inner)
        self.log = log

    def send(self, message: Message) -> DeliveryResult:
        self.log.append(f"[{self.type.value}] -> {message.recipient}")
        try:
            res = super().send(message)
            self.log.append(f"[{self.type.value}] OK")
            return res
        except DeliveryError as e:
            self.log.append(f"[{self.type.value}] FAIL: {e}")
            raise


class RetryChannel(ChannelDecorator):
    def __init__(self, inner: Channel, attempts: int = 3, delay: float = 0.0,
                 sleep: Callable[[float], None] = time.sleep):
        super().__init__(inner)
        self.attempts, self.delay, self._sleep = attempts, delay, sleep

    def send(self, message: Message) -> DeliveryResult:
        last: Exception | None = None
        for i in range(1, self.attempts + 1):
            try:
                res = super().send(message)
                res.attempts = i
                return res
            except DeliveryError as e:
                last = e
                if i < self.attempts:
                    self._sleep(self.delay * i)
        raise DeliveryError(f"failed after {self.attempts} attempts: {last}")


class RateLimitedChannel(ChannelDecorator):
    def __init__(self, inner: Channel, max_calls: int):
        super().__init__(inner)
        self.max_calls, self._calls = max_calls, 0

    def send(self, message: Message) -> DeliveryResult:
        if self._calls >= self.max_calls:
            raise DeliveryError("rate limit exceeded")
        self._calls += 1
        return super().send(message)
