"""
CareMesh AI - Voice Agent.

Responsibility: turn microphone (or simulated) audio into a structured
VoiceEvent via the VoiceInterface pipeline (STT -> intent -> state), and
produce spoken responses through TTS.
"""
from __future__ import annotations

from app.agents.base import BaseAgent
from app.schemas.events import AgentStatus, Severity, StructuredEvent, VoiceIntent
from app.voice.interface import VoiceInterface

_INTENT_SEVERITY = {
    VoiceIntent.HELP_REQUEST: Severity.CRITICAL,
    VoiceIntent.DISTRESS: Severity.HIGH,
    VoiceIntent.CALL_CAREGIVER: Severity.HIGH,
    VoiceIntent.CHECK_IN_RESPONSE_YES: Severity.LOW,
    VoiceIntent.CHECK_IN_RESPONSE_NO_RESPONSE: Severity.MODERATE,
    VoiceIntent.UNKNOWN: Severity.LOW,
}


class VoiceAgent(BaseAgent):
    name = "voice_agent"

    def __init__(self) -> None:
        super().__init__()
        self.interface = VoiceInterface()

    def inject_transcript(self, text: str, language: str = "en") -> None:
        self.interface.inject_transcript(text, language)

    def process(self, patient_id: str, transcript: str | None = None) -> StructuredEvent | None:
        self.set_status(AgentStatus.PROCESSING, "Listening...")

        text = transcript if transcript is not None else self.interface.listen()
        if not text:
            self.set_status(AgentStatus.ACTIVE, "No speech detected.")
            return None

        voice_event = self.interface.process(text)
        severity = _INTENT_SEVERITY.get(voice_event.intent, Severity.LOW)

        self.set_status(
            AgentStatus.ACTIVE,
            summary=f'Heard: "{text}" -> intent={voice_event.intent.value}',
            output=voice_event.model_dump(),
        )

        return StructuredEvent(
            source=self.name,
            event_type=f"voice_{voice_event.intent.value}",
            confidence=voice_event.confidence,
            severity=severity,
            patient_id=patient_id,
            metadata={"transcript": text, "intent": voice_event.intent.value, "language": voice_event.language},
        )

    def speak(self, text: str) -> dict:
        return self.interface.speak(text)
