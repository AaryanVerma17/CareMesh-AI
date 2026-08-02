"""
CareMesh AI - Base Agent.

Every agent in the system inherits from BaseAgent, giving all of them a
uniform status lifecycle (ACTIVE / PROCESSING / DEGRADED / OFFLINE) that the
dashboard can display, plus a consistent way to emit structured events.
"""
from __future__ import annotations

import logging

from app.schemas.events import AgentStatus, AgentStatusSnapshot


class BaseAgent:
    name: str = "base_agent"

    def __init__(self) -> None:
        self.status: AgentStatus = AgentStatus.ACTIVE
        self.last_summary: str = "Idle."
        self.last_output: dict = {}
        self.logger = logging.getLogger(f"caremesh.agents.{self.name}")

    def set_status(self, status: AgentStatus, summary: str = "", output: dict | None = None) -> None:
        self.status = status
        if summary:
            self.last_summary = summary
        if output is not None:
            self.last_output = output

    def snapshot(self) -> AgentStatusSnapshot:
        return AgentStatusSnapshot(
            agent_name=self.name,
            status=self.status,
            summary=self.last_summary,
            last_output=self.last_output,
        )
