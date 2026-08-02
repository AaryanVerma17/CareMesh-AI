# CareMesh AI — Architecture

## System overview

```
 Smart Patient Band          CareMesh Guardian Station
 (ESP32 + sensors)           (camera / mic / speaker / display)
        │                              │
        │  MQTT / HTTP (or simulated)  │
        └───────────────┬──────────────┘
                         ▼
                 Sensor / Event Ingestion
                         ▼
                     Event Bus
                         ▼
        ┌────────────────────────────────────┐
        │              AI Agents              │
        │  Vision · Vitals · Voice · Fusion   │
        │  Risk · Protocol · Patient          │
        │  Caregiver                          │
        └────────────────────────────────────┘
                         ▼
                  Response Engine
        (patient check-in ↔ caregiver escalation)
                         ▼
                     WebSocket
                         ▼
                 React Dashboard
```

## Agent responsibilities

| Agent | Input | Output | File |
|---|---|---|---|
| Vision | camera frame (real or simulated) | presence / possible_fall / inactivity | `app/agents/vision_agent.py` |
| Vitals | HR, SpO2, temp, motion | validated reading + baseline deviation | `app/agents/vitals_agent.py` |
| Voice | transcript (real or injected) | intent (help / distress / check-in reply) | `app/agents/voice_agent.py` |
| Fusion | vision + vitals + voice + sensor health | `MultimodalEvidence` (deterministic) | `app/agents/fusion_agent.py` |
| Risk | `MultimodalEvidence` | `RiskAssessment` (0-100, severity) | `app/agents/risk_agent.py` + `app/risk/engine.py` |
| Protocol | event/risk label | matched safety workflow from `data/protocols/` | `app/agents/protocol_agent.py` |
| Patient | risk event | check-in prompt + response tracking | `app/agents/patient_agent.py` |
| Caregiver | `RiskAssessment` | escalation action + simulated notification | `app/agents/caregiver_agent.py` |

All agents inherit `BaseAgent` (`app/agents/base.py`), which gives every
one of them a uniform `ACTIVE / PROCESSING / DEGRADED / OFFLINE` status
that the dashboard's Agent Mesh panel renders directly.

## Event pipeline

Every emitted event conforms to `StructuredEvent`
(`app/schemas/events.py`):

```json
{
  "event_id": "...",
  "timestamp": "...",
  "source": "vision_agent",
  "event_type": "possible_fall",
  "confidence": 0.91,
  "severity": "HIGH",
  "patient_id": "demo-patient",
  "metadata": {}
}
```

The `Orchestrator` (`app/agents/orchestrator.py`) is the single place that
wires agents together: it calls each agent in sequence, persists
`StructuredEvent`s and `Alert`s to SQLite, and broadcasts typed WebSocket
messages (`snapshot`, `vitals_update`, `risk_update`, `agent_status`,
`event`, `alert`, `patient_interaction`, `emergency_timeline`,
`sensor_health`) to every connected dashboard client.

## Risk scoring

`app/risk/engine.py::compute_risk` is a **pure, deterministic function**
(no hidden state, fully unit-testable) that turns `MultimodalEvidence`
into a `RiskAssessment`. Weights per modality and severity band cutoffs
are configurable via environment variables (see `.env.example`). This is
a prototype safety heuristic, explicitly **not clinically validated** —
every `RiskAssessment` carries a `disclaimer` field saying so, and the
dashboard surfaces it.

## Fusion / explainability

`FusionAgent.fuse()` builds a `contributing_factors` list in plain English
("Vision detected rapid posture change...", "No patient response to
check-in prompt") that flows straight through to the Risk Agent's
`evidence` field and the dashboard's "Why this score" panel — there is no
opaque scoring step between raw signals and the explanation shown to a
caregiver.

## Protocol retrieval (RAG-lite)

`app/rag/protocol_store.py` loads JSON documents from `data/protocols/`
and retrieves the best keyword match for a query. It never invents
medical instructions: an unmatched query returns an explicit placeholder
rather than a hallucinated workflow. The interface
(`ProtocolStore.retrieve()`) is designed so a real embeddings/vector
search backend (e.g. Pinecone) can implement it identically later without
touching `ProtocolAgent`.

## Patient baseline

`app/vitals/baseline.py::BaselineEngine` keeps a rolling per-patient,
per-metric mean/std-dev (z-score based) instead of relying only on
generic medical ranges. New readings are scored by deviation from *that
patient's own* baseline, and the baseline itself adapts as more readings
arrive. This is intentionally simple statistics rather than a black-box
model, so every deviation score is explainable; the storage shape is
ready for a proper ML anomaly detector to replace it later.

## Hardware abstraction

`app/vision/interfaces.py` implements four layered vision backends
(simulation, OpenCV, MediaPipe, YOLO) behind one interface, selected via
`VISION_BACKEND`. `app/voice/interface.py` similarly abstracts
mic → STT → intent → TTS, and works with injected transcripts when no
microphone is present. `HARDWARE_TRANSPORT` (simulation | http | mqtt)
governs how sensor data reaches the backend from real devices — see
`hardware/README.md` for the ESP32 firmware skeleton.

## Data layer

SQLite by default (`data/caremesh.db`), accessed through SQLAlchemy
(`app/database/db.py`, `app/database/models.py`). Swapping in
Postgres/MySQL later is a `DATABASE_URL` change, not a code change.
Tables: `patients`, `sensor_readings`, `events`, `alerts`, `agent_events`,
`baseline_data`.

## Safety framing

CareMesh AI is a **safety monitoring and escalation prototype**. It does
not diagnose disease, does not issue treatment advice, and does not
replace professional medical care or emergency services. This framing is
enforced structurally: the Protocol Agent refuses to invent medical
instructions, every `RiskAssessment` carries a disclaimer, and the API
`/health` endpoint states the same thing.
