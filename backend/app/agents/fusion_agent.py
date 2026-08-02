"""
CareMesh AI - Fusion Agent.

Responsibility: combine evidence from vision, motion/vitals, voice, patient
baseline, and sensor reliability into a single, explainable
MultimodalEvidence object. Deterministic by design (no black-box ML) so
every number in the emergency demo can be traced back to a rule.
"""
from __future__ import annotations

from app.agents.base import BaseAgent
from app.schemas.events import AgentStatus, MultimodalEvidence, StructuredEvent


class FusionAgent(BaseAgent):
    name = "fusion_agent"

    def fuse(
        self,
        vision_event: StructuredEvent | None,
        vitals_event: StructuredEvent | None,
        voice_event: StructuredEvent | None,
        sensor_health: dict[str, str],
    ) -> MultimodalEvidence:
        self.set_status(AgentStatus.PROCESSING, "Fusing multimodal evidence...")

        vision_score = 0.0
        motion_score = 0.0
        vitals_score = 0.0
        voice_score = 0.0
        baseline_deviation_score = 0.0
        factors: list[str] = []
        degraded: list[str] = []

        if vision_event is not None:
            if vision_event.event_type == "possible_fall":
                vision_score = vision_event.confidence
                factors.append("Vision detected rapid posture change consistent with a fall")
            elif vision_event.event_type == "inactivity":
                vision_score = vision_event.confidence * 0.6
                factors.append("Vision detected prolonged inactivity")
            elif vision_event.event_type == "no_person":
                degraded.append("vision")

        if vitals_event is not None:
            meta = vitals_event.metadata or {}
            deviation = (meta.get("deviation") or {}).get("overall_deviation", 0.0)
            vitals_score = deviation
            baseline_deviation_score = deviation
            motion_penalty = (meta.get("deviation") or {}).get("motion_penalty", 0.0)
            motion_score = motion_penalty
            if vitals_event.event_type == "sensor_failure":
                degraded.append("vitals")
            elif deviation >= 0.45:
                factors.append("Heart-rate / vitals deviated significantly from patient baseline")
            if motion_penalty >= 0.5:
                factors.append("Sudden loss of motion detected (no movement)")
            elif motion_penalty >= 0.25:
                factors.append("Reduced motion detected")

        if voice_event is not None:
            if voice_event.event_type in ("voice_help_request", "voice_distress"):
                voice_score = voice_event.confidence
                factors.append("Voice agent detected a distress phrase")
            elif voice_event.event_type == "voice_no_response":
                voice_score = 0.6
                factors.append("Patient did not respond to check-in prompt")

        reliability = 1.0
        offline_or_failed = [s for s, v in sensor_health.items() if v in ("OFFLINE", "FAILED")]
        if offline_or_failed:
            reliability = max(0.4, 1.0 - 0.15 * len(offline_or_failed))
            degraded.extend(offline_or_failed)
            factors.append(f"Reduced confidence: {', '.join(offline_or_failed)} unavailable")

        agreeing = sum(1 for s in (vision_score, motion_score, vitals_score, voice_score) if s >= 0.5)
        if agreeing >= 3:
            agreement = "HIGH"
        elif agreeing == 2:
            agreement = "MODERATE"
        else:
            agreement = "LOW"

        evidence = MultimodalEvidence(
            vision_score=round(vision_score, 2),
            motion_score=round(motion_score, 2),
            vitals_score=round(vitals_score, 2),
            voice_score=round(voice_score, 2),
            baseline_deviation_score=round(baseline_deviation_score, 2),
            sensor_reliability=round(reliability, 2),
            multimodal_agreement=agreement,
            contributing_factors=factors,
            degraded_modalities=sorted(set(degraded)),
        )

        self.set_status(
            AgentStatus.ACTIVE,
            summary=f"Multimodal agreement: {agreement}",
            output=evidence.model_dump(),
        )
        return evidence
