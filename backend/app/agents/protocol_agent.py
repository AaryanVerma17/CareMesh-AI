"""
CareMesh AI - Protocol Agent.

Responsibility: given an event/risk label, retrieve the matching safety
escalation protocol from the local protocol knowledge base
(data/protocols/) via the ProtocolStore retrieval abstraction. Never
generates treatment advice; if nothing matches, returns a safe placeholder.
"""
from __future__ import annotations

from app.agents.base import BaseAgent
from app.rag.protocol_store import ProtocolStore, protocol_store
from app.schemas.events import AgentStatus, ProtocolResult


class ProtocolAgent(BaseAgent):
    name = "protocol_agent"

    def __init__(self, store: ProtocolStore = protocol_store) -> None:
        super().__init__()
        self.store = store

    def lookup(self, query: str) -> ProtocolResult:
        self.set_status(AgentStatus.PROCESSING, f"Looking up protocol for: {query}")
        result = self.store.retrieve(query)
        self.set_status(
            AgentStatus.ACTIVE,
            summary=f"Matched protocol: {result.title}",
            output=result.model_dump(),
        )
        return result
