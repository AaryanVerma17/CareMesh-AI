"""
CareMesh AI - Patient Agent.

Responsibility: manage the patient-facing interaction loop. When a
possible-risk event occurs, the Patient Agent issues a check-in prompt
(delivered via the Voice Agent's TTS) and tracks whether/how the patient
responds. This state is what lets the emergency demo visibly show:

  fall detected -> "Are you okay?" -> [response | no response] -> risk update
"""
from __future__ import annotations

from app.agents.base import BaseAgent
from app.agents.voice_agent import VoiceAgent
from app.schemas.events import AgentStatus, PatientInteractionState

DEFAULT_PROMPT = "I noticed that you may have fallen. Are you okay?"


class PatientAgent(BaseAgent):
    name = "patient_agent"

    def __init__(self, voice_agent: VoiceAgent) -> None:
        super().__init__()
        self.voice_agent = voice_agent
        self.state = PatientInteractionState(status="idle")

    def prompt_check_in(self, prompt: str = DEFAULT_PROMPT) -> PatientInteractionState:
        self.set_status(AgentStatus.PROCESSING, "Prompting patient for check-in...")
        self.voice_agent.speak(prompt)
        self.state = PatientInteractionState(status="awaiting_response", prompt=prompt)
        self.set_status(AgentStatus.ACTIVE, summary=f'Prompted: "{prompt}"', output=self.state.model_dump())
        return self.state

    def record_response(self, response: str | None) -> PatientInteractionState:
        if response is None:
            self.state = PatientInteractionState(
                status="no_response", prompt=self.state.prompt, response=None
            )
            self.set_status(AgentStatus.DEGRADED, "No response from patient.", output=self.state.model_dump())
        else:
            self.state = PatientInteractionState(
                status="responded_ok", prompt=self.state.prompt, response=response
            )
            self.set_status(AgentStatus.ACTIVE, f'Patient responded: "{response}"', output=self.state.model_dump())
        return self.state

    def reset(self) -> None:
        self.state = PatientInteractionState(status="idle")
        self.set_status(AgentStatus.ACTIVE, "Idle.", output=self.state.model_dump())
