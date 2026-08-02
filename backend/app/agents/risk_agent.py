"""
CareMesh AI - Risk Agent.

Responsibility: invoke the deterministic risk engine (app/risk/engine.py)
on the latest MultimodalEvidence and produce a RiskAssessment, updating its
own status snapshot for the dashboard.
"""
from __future__ import annotations

from app.agents.base import BaseAgent
from app.risk.engine import compute_risk
from app.schemas.events import AgentStatus, MultimodalEvidence, RiskAssessment


class RiskAgent(BaseAgent):
    name = "risk_agent"

    def assess(
        self,
        evidence: MultimodalEvidence,
        event_label: str = "monitoring_update",
        no_patient_response: bool = False,
    ) -> RiskAssessment:
        self.set_status(AgentStatus.PROCESSING, "Computing risk score...")

        assessment = compute_risk(evidence, event_label=event_label, no_patient_response=no_patient_response)

        self.set_status(
            AgentStatus.ACTIVE,
            summary=f"Risk {assessment.risk_score} ({assessment.severity.value})",
            output=assessment.model_dump(),
        )
        return assessment
