"""
CareMesh AI - Voice interface abstraction.

Pipeline: microphone -> speech recognition -> intent detection -> patient
state -> response -> text-to-speech.

The MVP never requires a physical microphone: transcripts can be injected
directly via the simulation API (`inject_transcript`). Intent detection
uses simple, transparent keyword matching for the prototype so behaviour is
explainable and deterministic during a demo; an LLM-based intent classifier
can be plugged in later via `LLM_PROVIDER` without changing the interface.

Language: English is implemented. `language` is threaded through the
pipeline so Hindi (or others) can be added by supplying a new keyword map
and TTS voice, without changing the calling agent.
"""
from __future__ import annotations

from app.schemas.events import VoiceEvent, VoiceIntent

_EN_INTENT_KEYWORDS: dict[VoiceIntent, list[str]] = {
    VoiceIntent.HELP_REQUEST: ["help", "i need help", "emergency", "fell", "can't get up"],
    VoiceIntent.CALL_CAREGIVER: ["call my caregiver", "call caregiver", "call my son", "call my daughter", "call family"],
    VoiceIntent.CHECK_IN_RESPONSE_YES: ["i'm okay", "i am okay", "i'm fine", "yes", "i am fine"],
    VoiceIntent.DISTRESS: ["are you there", "somebody help", "please", "hurts", "pain"],
}


class VoiceInterface:
    """Abstraction over microphone capture + STT + intent + TTS.

    In simulation mode (default), `listen()` returns whatever transcript was
    last injected via `inject_transcript`, instead of reading real audio.
    """

    def __init__(self) -> None:
        self._pending_transcript: str | None = None
        self._language = "en"

    def inject_transcript(self, text: str, language: str = "en") -> None:
        self._pending_transcript = text
        self._language = language

    def listen(self) -> str | None:
        """Simulated microphone capture. Returns None if no speech pending."""
        transcript = self._pending_transcript
        self._pending_transcript = None
        return transcript

    def detect_intent(self, transcript: str, language: str = "en") -> tuple[VoiceIntent, float]:
        text = transcript.lower().strip()
        keyword_map = _EN_INTENT_KEYWORDS  # only English implemented for MVP

        best_intent = VoiceIntent.UNKNOWN
        best_score = 0.0
        for intent, phrases in keyword_map.items():
            for phrase in phrases:
                if phrase in text:
                    score = min(1.0, 0.6 + 0.1 * len(phrase.split()))
                    if score > best_score:
                        best_score = score
                        best_intent = intent

        if best_intent == VoiceIntent.UNKNOWN and text:
            best_score = 0.3

        return best_intent, round(best_score, 2)

    def process(self, transcript: str, language: str = "en") -> VoiceEvent:
        intent, confidence = self.detect_intent(transcript, language)
        return VoiceEvent(transcript=transcript, intent=intent, confidence=confidence, language=language)

    def speak(self, text: str) -> dict:
        """Simulated text-to-speech: returns what WOULD be spoken.

        Real hardware (Guardian Station speaker) can consume this same
        payload; only the transport differs.
        """
        return {"tts_text": text, "language": self._language, "simulated": True}
