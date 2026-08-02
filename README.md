# CareMesh AI

**An Agentic Multimodal Healthcare Safety & Remote Monitoring System** — a
hackathon prototype for elderly people, vulnerable individuals, patients
under home monitoring, and people living alone.

> ⚠️ **Safety disclaimer**: CareMesh AI is a **prototype safety monitoring
> system**. It does **not** diagnose disease, does **not** provide medical
> treatment advice, and does **not** replace professional medical care or
> emergency services (call your local emergency number in a real
> emergency). All risk thresholds are prototype heuristics and are **not
> clinically validated**. All sensor data is simulated unless real
> hardware is explicitly connected.

## What it demonstrates

Four AI Arena themes in one pipeline:

- **AI Vision** — fall/presence/inactivity detection (layered simulation → OpenCV → MediaPipe → YOLO backends)
- **AI Biology** — patient-specific vitals baseline + statistical anomaly detection
- **AI Voice** — mic → STT → intent → TTS pipeline, works with simulated transcripts
- **AI IoT** — hardware abstraction layer + ESP32 Smart Patient Band firmware skeleton

```
Sensors → Event ingestion → Agents → Sensor fusion → Risk engine
        → Explainable decision → Patient interaction → Caregiver
        escalation → WebSocket → React dashboard → Continuous monitoring
```

Eight specialized agents (Vision, Vitals, Voice, Fusion, Risk, Protocol,
Patient, Caregiver) each with a single responsibility and structured
input/output — see [`docs/architecture.md`](docs/architecture.md) for the
full design.

## Project structure

```
caremesh-ai/
├── backend/          FastAPI + agents + risk engine + SQLite + WebSocket
├── frontend/          React dashboard (Vite)
├── hardware/esp32/    ESP32 Smart Patient Band firmware (PlatformIO)
├── data/protocols/    Local safety-protocol knowledge base (JSON)
├── docs/              Architecture documentation
├── docker-compose.yml One-command local stack
└── .env.example        All environment variables, documented
```

## Quick start

### 1. Backend

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate        # Windows: .venv\Scripts\activate
pip install -r requirements.txt

cp ../.env.example ../.env       # edit if needed; defaults work out of the box

uvicorn app.main:app --reload --port 8000
```

Backend is now running at `http://localhost:8000` (docs at `/docs`),
generating simulated vitals in the background every 2 seconds
(`SIMULATION_MODE=true` by default — no hardware required).

### 2. Frontend

```bash
cd frontend
npm install
cp .env.example .env.local        # points at localhost:8000 by default
npm run dev
```

Dashboard is now running at `http://localhost:5173` and connects to the
backend's `/ws` WebSocket for live updates.

### 3. Or run both with Docker Compose

```bash
cp .env.example .env
docker compose up --build
```

## The emergency demo

The most important workflow. From the dashboard, click **"Fall + No
Response"** (or `POST /api/simulation/emergency` with
`{"patient_responds": false}`), and watch:

1. Patient starts **SAFE** with normal vitals.
2. Vision Agent detects a possible fall.
3. Vitals Agent detects a sudden acceleration + motion loss.
4. Fusion Agent combines the evidence, computing multimodal agreement.
5. Risk Agent raises the score; the dashboard's gauge and severity update live.
6. Patient Agent prompts: *"I noticed that you may have fallen. Are you okay?"*
7. No response is simulated.
8. Risk escalates further.
9. Protocol Agent retrieves the matching safety workflow from `data/protocols/`.
10. Caregiver Agent dispatches a simulated escalation.
11. Dashboard flips to **CRITICAL**, alert panel and event timeline show every stage.
12. Explanation panel shows exactly *why* the risk increased.
13. Monitoring continues automatically afterward.

Other demo buttons: Normal Activity, Simulate Fall, Fall + Response,
Abnormal Vitals, Voice Distress, Trigger SOS, Sensor Failure, Recover
Sensor.

## Environment variables

See [`.env.example`](.env.example) for the full, documented list. Key ones:

| Variable | Default | Purpose |
|---|---|---|
| `SIMULATION_MODE` | `true` | Runs the built-in ambient data simulator |
| `VISION_BACKEND` | `simulation` | `simulation \| opencv \| mediapipe \| yolo` |
| `LLM_PROVIDER` | `mock` | Voice/LLM provider; app works with no key set |
| `DATABASE_URL` | local SQLite | Swap for Postgres/MySQL later, no code change |
| `RISK_LOW_MAX` / `RISK_MODERATE_MAX` / `RISK_HIGH_MAX` | `25` / `50` / `75` | Prototype severity band cutoffs |

No API keys are required to run the full demo. Nothing is hard-coded —
copy `.env.example` to `.env` and adjust as needed. `.env` is git-ignored.

## API

REST (`/api/...`): `GET /health`, `GET /patient`, `GET /vitals`,
`GET /risk`, `GET /events`, `GET /agents`, `GET /sensors`, `GET /alerts`,
`GET /history`, `GET /snapshot`, plus `POST /simulation/{normal, fall,
emergency, voice, sos, abnormal-vitals, sensor-failure, recover}`.

WebSocket: `/ws` — pushes `snapshot`, `vitals_update`, `risk_update`,
`agent_status`, `event`, `alert`, `patient_interaction`,
`emergency_timeline`, and `sensor_health` messages. Full interactive docs
at `http://localhost:8000/docs`.

## Testing

```bash
cd backend
source .venv/bin/activate
pytest tests/ -v
```

24 tests cover: risk-score computation and severity bands, sensor fusion,
baseline deviation, the full API surface, sensor failure → degraded mode →
recovery, and both branches of the emergency workflow (response /
no-response). All passing as of this build. Lint: `ruff check app/`.

## Hardware integration

The software runs completely without physical hardware
(`SIMULATION_MODE=true`). To connect real devices:

- **Smart Patient Band** (ESP32 + MAX30102 + MPU6050 + MLX90614 + SOS
  button): firmware skeleton in `hardware/esp32/`, built with PlatformIO.
- **Guardian Station** (camera/mic/speaker/display edge device): runs the
  same backend, with `VISION_BACKEND=opencv` or `mediapipe` and a real
  microphone wired into `app/voice/interface.py`.

See [`hardware/README.md`](hardware/README.md) for details. All hardware
communication is abstracted (`HARDWARE_TRANSPORT=simulation|http|mqtt`)
so the software never depends on physical devices being present.

## Limitations

- Vision/voice real-hardware backends are structural interfaces, not
  hardware-validated in this environment (no camera/mic available here).
- Risk thresholds are illustrative prototype heuristics, not clinically
  validated — see the disclaimer at the top of this document.
- Protocol retrieval is keyword-based (RAG-lite), not embeddings-based;
  the interface is ready for a vector-search upgrade.
- ESP32 firmware compiles structurally but sensor driver calls are
  commented out pending real hardware bring-up.
- Single demo patient (`demo-patient`); the data model supports more, but
  the UI is built around one patient for the hackathon demo.

## Next highest-priority improvements

1. Wire a real camera/microphone into the Guardian Station backends for a
   live (non-simulated) end-to-end hardware demo.
2. Replace keyword protocol retrieval with embeddings-based search once a
   larger protocol library exists.
3. Add authentication/authorization before any real caregiver PII is
   involved (out of scope for this prototype).
4. Persist and surface historical trends beyond the in-memory rolling
   window (e.g. a dedicated `/api/history` pagination + downsampling).
5. Multi-patient support in the dashboard (patient switcher).
