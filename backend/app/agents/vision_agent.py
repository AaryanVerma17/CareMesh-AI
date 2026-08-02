"""
CareMesh AI - Vision Agent.

Responsibility: consume frames/pose data from the configured vision
backend (simulation / OpenCV / MediaPipe / YOLO — see app/vision/) and
produce structured vision events: human presence, possible falls, and
prolonged inactivity.

The MVP relies on a deterministic simulated detector so the emergency demo
is reproducible without a camera. Real backends implement the same
`VisionBackend` interface (see app/vision/interfaces.py) and can be swapped
in via VISION_BACKEND without touching this agent.
"""
from __future__ import annotations

from app.agents.base import BaseAgent
from app.schemas.events import AgentStatus, Severity, StructuredEvent
from app.vision.interfaces import get_vision_backend


class VisionAgent(BaseAgent):
    name = "vision_agent"

    def __init__(self) -> None:
        super().__init__()
        self.backend = get_vision_backend()
        self.inactivity_seconds = 0

    def process_frame(self, forced_event: str | None = None) -> StructuredEvent:
        """Process a single simulated/real frame and return a structured
        vision event. `forced_event` lets the simulation engine inject a
        deterministic outcome (e.g. "possible_fall") for the demo."""
        self.set_status(AgentStatus.PROCESSING, "Analyzing camera frame...")

        result = self.backend.analyze_frame(forced_event=forced_event)

        event = StructuredEvent(
            source=self.name,
            event_type=result["event_type"],
            confidence=result["confidence"],
            severity=self._severity_for(result["event_type"], result["confidence"]),
            metadata=result.get("metadata", {}),
        )

        self.set_status(
            AgentStatus.ACTIVE,
            summary=f"Last detection: {result['event_type']} ({result['confidence']:.0%})",
            output=event.model_dump(),
        )
        return event

    @staticmethod
    def _severity_for(event_type: str, confidence: float) -> Severity:
        if event_type == "possible_fall" and confidence > 0.8:
            return Severity.HIGH
        if event_type in ("possible_fall", "inactivity"):
            return Severity.MODERATE
        return Severity.LOW
