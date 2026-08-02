"""
CareMesh AI - Caregiver Agent.

Responsibility: translate a RiskAssessment severity into an escalation
action. In the MVP this is simulation-only (dashboard alert + a simulated
SMS/email/webhook adapter that logs what WOULD be sent) so the prototype
never depends on a paid external notification service.
"""
from __future__ import annotations

from app.agents.base import BaseAgent
from app.config import get_settings
from app.schemas.events import (
    AgentStatus,
    CaregiverEscalation,
    RiskAssessment,
    Severity,
)

_ESCALATION_POLICY = {
    Severity.LOW: "continue_monitoring",
    Severity.MODERATE: "interact_with_patient",
    Severity.HIGH: "notify_caregiver",
    Severity.CRITICAL: "immediate_escalation",
}


class CaregiverAgent(BaseAgent):
    name = "caregiver_agent"

    def __init__(self) -> None:
        super().__init__()
        self.settings = get_settings()

    def evaluate(self, assessment: RiskAssessment) -> CaregiverEscalation | None:
        action = _ESCALATION_POLICY[assessment.severity]

        if action == "continue_monitoring":
            self.set_status(AgentStatus.ACTIVE, "No escalation needed. Continuing monitoring.")
            return None

        message = (
            f"[CareMesh AI - {assessment.severity.value}] Risk score {assessment.risk_score}/100 "
            f"(confidence {assessment.confidence}%). Event: {assessment.event}. "
            f"Evidence: {'; '.join(assessment.evidence)}. Recommended action: {assessment.recommended_action}"
        )

        escalation = CaregiverEscalation(
            level=assessment.severity,
            action=action,
            channel="simulated_webhook" if self.settings.NOTIFY_WEBHOOK_URL else "dashboard",
            message=message,
        )

        self._dispatch_simulated(escalation)

        self.set_status(
            AgentStatus.ACTIVE,
            summary=f"Escalation dispatched: {action} via {escalation.channel}",
            output=escalation.model_dump(),
        )
        return escalation

    def _dispatch_simulated(self, escalation: CaregiverEscalation) -> None:
        """Simulated notification adapters. Logging stands in for a real
        SMS/email/webhook integration, which can be wired in later behind
        this same method without touching the rest of the agent."""
        self.logger.info(
            "SIMULATED NOTIFICATION [%s] via %s: %s",
            escalation.level.value,
            escalation.channel,
            escalation.message,
        )
