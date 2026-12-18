"""STRUCTURAL: Facade - one simple entry point over the whole subsystem."""
from __future__ import annotations
from typing import List, Optional
from .behavioral import (BroadcastStrategy, DeliveryStrategy, EventBus, Handler)
from .channels import Channel
from .models import DeliveryError, DeliveryResult, Message


class NotificationService:
    def __init__(self, channels: List[Channel], strategy: Optional[DeliveryStrategy] = None,
                 pipeline: Optional[Handler] = None, bus: Optional[EventBus] = None):
        self.channels = channels
        self.strategy = strategy or BroadcastStrategy()
        self.pipeline = pipeline
        self.bus = bus or EventBus()

    def set_strategy(self, strategy: DeliveryStrategy) -> None:
        self.strategy = strategy

    def send(self, message: Message) -> List[DeliveryResult]:
        try:
            if self.pipeline:
                message = self.pipeline.handle(message)
        except DeliveryError as e:
            self.bus.publish("failed", {"reason": str(e), "message": message})
            return [DeliveryResult(self.channels[0].type if self.channels else None, False, str(e))]
        results = self.strategy.deliver(self.channels, message)
        for r in results:
            self.bus.publish("delivered" if r.success else "failed",
                             {"channel": r.channel, "detail": r.detail})
        return results
