"""
CareMesh AI - lightweight in-process async event bus.

Agents publish StructuredEvent objects here; the orchestrator and the
WebSocket layer subscribe. This decouples "who generated the event" from
"who needs to react to it" (fusion, risk engine, dashboard, etc.).
"""
from __future__ import annotations

import logging
from collections import defaultdict
from collections.abc import Awaitable, Callable

logger = logging.getLogger("caremesh.event_bus")

Handler = Callable[[dict], Awaitable[None]]


class EventBus:
    def __init__(self) -> None:
        self._subscribers: dict[str, list[Handler]] = defaultdict(list)
        self._history: list[dict] = []
        self._max_history = 500

    def subscribe(self, topic: str, handler: Handler) -> None:
        self._subscribers[topic].append(handler)

    async def publish(self, topic: str, payload: dict) -> None:
        self._history.append({"topic": topic, "payload": payload})
        if len(self._history) > self._max_history:
            self._history.pop(0)

        handlers = self._subscribers.get(topic, []) + self._subscribers.get("*", [])
        for handler in handlers:
            try:
                await handler(payload)
            except Exception:
                logger.exception("Error in event bus handler for topic=%s", topic)

    def recent(self, limit: int = 50) -> list[dict]:
        return self._history[-limit:]


event_bus = EventBus()
