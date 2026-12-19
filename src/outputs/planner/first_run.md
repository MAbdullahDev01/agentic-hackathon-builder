# Implementation Plan: AstroHealth – Astronaut Self-Health Assessment & Clinical Guidance Dashboard

## 1. Architecture Overview & Tech Stack
- **Core Demo Flow (P0):** Astronaut opens the dashboard → selects mission environment (Spacecraft/Station/Lunar Base/Rover) → views interactive 3-D body map color-coded by real-time health status → taps any organ/system to see metric trends, spaceflight risk rationale, and step-by-step self-exam instructions → logs new vitals via manual form or camera upload (ultrasound/skin/ocular) → receives instant Nominal/Caution/Critical triage with countermeasure checklist → completes daily gamified check-in to maintain adherence streak.
- **Tech Stack:**
  - **Frontend:** React 18 + TypeScript + Vite, Tailwind CSS, `@react-three/fiber` + `@react-three/drei` + `open-anatomy-3d-react` for interactive 3-D anatomy, Recharts for time-series, React Hook Form + Zod for validation.
  - **Backend:** Python 3.11 + FastAPI, Pydantic v2 for schemas, SQLite (file-based, zero-config) for hackathon demo, `node-rules`–style forward-chaining engine ported to Python for triage logic.
  - **ML/Data Pipeline:** OpenCV + MediaPipe for offline ultrasound/skin frame analysis (fallback when no model server), synthetic dataset generator using NumPy/Pandas seeded from NASA HRP ranges.
  - **Infra/Dev:** Docker Compose (backend + frontend), `.env.example` for config, Playwright for E2E smoke tests, pytest for unit tests.
- **Out of Scope (Deferred):** Real device Bluetooth/USB drivers, multi-crew synchronization, flight-surgeon comms latency simulation beyond UI selector, full i18n, 3-D model streaming optimization.

## 2. Repository Structure & File Ownership
```text
project-root/
├── .env.example                      # [Orchestrator / Setup]
├── docker-compose.yml                # [Orchestrator / Setup]
├── backend/                          # [Backend Agent]
│   ├── app/
│   │   ├── __init__.py
│   │   ├── main.py                   # FastAPI app factory, CORS, routes
│   │   ├── config.py                 # Pydantic Settings from .env
│   │   ├── models/
│   │   │   ├── __init__.py
│   │   │   ├── health.py             # SQLAlchemy ORM + Pydantic schemas
│   │   │   └── enums.py              # StatusTier, Environment, BodySystem
│   │   ├── schemas/
│   │   │   ├── __init__.py
│   │   │   ├── ingestion.py          # Request/Response DTOs
│   │   │   └── triage.py             # TriageOutput, Countermeasure, BodyMapNode
│   │   ├── services/
│   │   │   ├── __init__.py
│   │   │   ├── triage_engine.py      # Rule engine + NASA HRP thresholds
│   │   │   ├── synthetic_data.py     # Multi-day mission dataset generator
│   │   │   └── image_analysis.py     # OpenCV/MediaPipe offline fallback
│   │   ├── api/
│   │   │   ├── __init__.py
│   │   │   ├── v1/
│   │   │   │   ├── __init__.py
│   │   │   │   ├── health.py         # POST /ingest, GET /history, GET /body-map
│   │   │   │   ├── triage.py         # POST /triage
│   │   │   │   └── mission.py        # GET /environments, POST /checkin
│   │   │   └── router.py             # APIRouter aggregation
│   │   └── db/
│   │       ├── __init__.py
│   │       ├── session.py            # SQLAlchemy engine/session
│   │       └── init_db.py            # create_all + seed synthetic data
│   ├── tests/
│   │   ├── __init__.py
│   │   ├── test_triage_engine.py
│   │   └── test_api.py
│   ├── requirements.txt
│   └── Dockerfile
├── frontend/                         # [Frontend Agent]
│   ├── src/
│   │   ├── main.tsx
│   │   ├── App.tsx
│   │   ├── vite-env.d.ts
│   │   ├── styles/
│   │   │   └── index.css             # Tailwind directives
│   │   ├── components/
│   │   │   ├── AnatomyViewer.tsx     # Wrapper around open-anatomy-3d-react
│   │   │   ├── BodyMapNode.tsx       # Clickable organ → modal
│   │   │   ├── DiagnosticCard.tsx    # Color-coded metric + rationale + actions
│   │   │   ├── TimeSeriesChart.tsx   # Recharts wrapper with threshold lines
│   │   │   ├── SelfExamGuide.tsx     # Step-by-step accordion
│   │   │   ├── EnvironmentSelector.tsx
│   │   │   ├── CheckinTracker.tsx    # Gamified daily routine
│   │   │   ├── ImageUploadDropzone.tsx
│   │   │   └── VitalsForm.tsx        # Manual structured entry
│   │   ├── hooks/
│   │   │   ├── useHealthData.ts      # SWR/TanStack Query wrappers
│   │   │   └── useTriage.ts
│   │   ├── services/
│   │   │   ├── api.ts                # Axios instance + typed endpoints
│   │   │   └── imageUtils.ts         # File → base64 / blob helpers
│   │   ├── types/
│   │   │   └── index.ts              # Mirror of backend schemas (generated)
│   │   └── utils/
│   │       ├── colorScale.ts         # Nominal/Caution/Critical → hex
│   │       └── format.ts             # Units, dates, locale
│   ├── index.html
│   ├── package.json
│   ├── tsconfig.json
│   ├── tailwind.config.js
│   ├── vite.config.ts
│   └── Dockerfile
├── shared/                           # [Orchestrator / Setup – locked contracts]
│   ├── openapi.yaml                  # Single source of truth for API
│   └── schemas/
│       ├── health_metric.json        # JSON Schema for metric payload
│       └── triage_output.json        # JSON Schema for triage response
└── tests/                            # [Integration/QA Agent]
    ├── e2e/
    │   ├── demo_flow.spec.ts         # Playwright full demo script
    │   └── image_upload.spec.ts
    ├── fixtures/
    │   ├── sample_ultrasound.png
    │   └── sample_skin_rash.jpg
    └── pytest.ini
```

## 3. Shared Contracts & Interfaces
### Environment Variables (`.env.example`)
```bash
# Backend
DATABASE_URL=sqlite:///./astrohealth.db
API_HOST=0.0.0.0
API_PORT=8000
CORS_ORIGINS=http://localhost:5173
SYNTHETIC_SEED=42
MISSION_DAYS=30

# Frontend
VITE_API_BASE_URL=http://localhost:8000/api/v1
VITE_WS_URL=ws://localhost:8000/ws   # reserved for future live updates
```

### Data Schemas (Pydantic / TypeScript mirror)
```python
# backend/app/models/enums.py
class StatusTier(str, Enum): NOMINAL = "Nominal"; CAUTION = "Caution"; CRITICAL = "Critical"
class Environment(str, Enum): SPACECRAFT = "Spacecraft"; STATION = "Space Station"; LUNAR_BASE = "Lunar/Planetary Base"; ROVER = "Rover"
class BodySystem(str, Enum): CARDIOVASCULAR = "Cardiovascular"; MUSCULOSKELETAL = "Musculoskeletal"; NEUROVESTIBULAR = "Neurovestibular"; METABOLIC = "Metabolic"; RADIATION = "Radiation"; BEHAVIORAL = "Behavioral"

# backend/app/schemas/ingestion.py
class HealthMetricBase(BaseModel):
    metric_id: str                    # e.g., "blood_glucose", "bmd_lumbar"
    value: float
    unit: str                         # "mg/dL", "g/cm3", "mmHg", "mSv/day", "hours", "score"
    timestamp: datetime
    source: Literal["manual", "wearable", "ultrasound", "camera", "saliva"]
    mission_day: int
    environment: Environment

class HealthMetricCreate(HealthMetricBase): pass
class HealthMetricRead(HealthMetricBase):
    id: int
    class Config: from_attributes = True

# backend/app/schemas/triage.py
class Countermeasure(BaseModel):
    title: str
    description: str
    priority: Literal["immediate", "today", "this_week"]

class BodyMapNode(BaseModel):
    anatomy_key: str                  # FMA ID from open-anatomy-3d (e.g., "heart", "femur_l")
    label: str                        # Human-readable
    system: BodySystem
    status: StatusTier
    current_value: Optional[float] = None
    unit: Optional[str] = None
    trend: Literal["improving", "stable", "worsening"]
    rationale: str                    # Plain-language why this matters in spaceflight
    countermeasures: List[Countermeasure]
    escalation: Optional[str] = None  # Flight-surgeon trigger text

class TriageOutput(BaseModel):
    overall_status: StatusTier
    nodes: List[BodyMapNode]
    generated_at: datetime
```

### API Endpoints (locked in `shared/openapi.yaml`)
| Method | Route | Request | Response | Owner |
|--------|-------|---------|----------|-------|
| POST | `/api/v1/health/ingest` | `HealthMetricCreate` | `HealthMetricRead` | Backend |
| GET | `/api/v1/health/history?metric_id={id}&days={n}` | — | `List[HealthMetricRead]` | Backend |
| GET | `/api/v1/health/body-map?mission_day={d}&environment={env}` | — | `TriageOutput` | Backend |
| POST | `/api/v1/triage/evaluate` | `List[HealthMetricCreate]` | `TriageOutput` | Backend |
| GET | `/api/v1/mission/environments` | — | `List[Environment]` | Backend |
| POST | `/api/v1/mission/checkin` | `{mission_day:int, completed_tasks:string[]}` | `{streak:int, badges:string[]}` | Backend |
| POST | `/api/v1/health/analyze-image` | `multipart/form-data: file, metric_id, mission_day` | `HealthMetricCreate` (with derived value) | Backend |

## 4. Coding Agent Work Orders

### Agent 1: Backend & Clinical Triage Engine
- **Owned Files:** Everything under `backend/` except `tests/` (see structure above).
- **Dependencies:** None (starts first). Must publish `shared/openapi.yaml` and TypeScript types to `frontend/src/types/index.ts` via `openapi-typescript` before Frontend Agent begins.
- **Implementation Tasks:**
  1. **Scaffold & Config:** Initialize FastAPI app (`main.py`), Pydantic Settings (`config.py`), SQLAlchemy + SQLite (`db/`), CORS for `VITE_API_BASE_URL` origin.
  2. **Data Models & Migrations:** Implement `HealthMetric` ORM model with indexes on `(metric_id, mission_day)`, `Checkin` table for gamification. Run `init_db.py` on startup.
  3. **Synthetic Dataset Generator (`services/synthetic_data.py`):** Create `generate_mission_dataset(days=30, seed=42) -> List[HealthMetricCreate]` that produces physiologically plausible multi-day curves for all 10 indicators in Research Report Table 3, with injected anomalies on days 7, 14, 21 to demo Caution/Critical tiers. Seed via `SYNTHETIC_SEED` env var for deterministic judging.
  4. **Triage Rule Engine (`services/triage_engine.py`):** Implement forward-chaining rules mapped 1:1 from Research Report Table 4 (Alert Thresholds). Each rule returns `BodyMapNode` with:
     - `status` computed via thresholds (e.g., BMD loss >5% → Caution, >10% → Critical).
     - `rationale` string quoting the hazard (e.g., "Microgravity drives bone resorption; 5 % loss triggers daily resistance protocol per NASA HRP").
     - `countermeasures` from Table 5 (Mitigation Actions).
     - `escalation` text when threshold crosses flight-surgeon column.
     Expose `evaluate(metrics: List[HealthMetricRead], mission_day: int, environment: Environment) -> TriageOutput`.
  5. **Image Analysis Fallback (`services/image_analysis.py`):** Implement `analyze_ultrasound(frame: np.ndarray) -> float` returning simulated BMD g/cm³ via texture variance (OpenCV); `analyze_skin(frame: np.ndarray) -> dict` returning rash severity score 0-3 via MediaPipe segmentation + HSV clustering; `analyze_ocular(frame: np.ndarray) -> float` returning simulated ICP proxy via optic nerve sheath diameter measurement (Hough transform). All functions pure, no external model weights—works offline for live judging.
  6. **API Routes:** Wire all endpoints in `api/v1/` using dependency injection for DB session. `/body-map` calls triage engine with latest metric per `metric_id` for given `mission_day`. `/analyze-image` saves upload to `/tmp`, runs fallback, returns `HealthMetricCreate` ready for `/ingest`.
  7. **Unit Tests:** `test_triage_engine.py` covers every threshold row in Table 4 with param fixtures; `test_api.py` tests CRUD + triage integration.
- **Definition of Done (Verification):**
  ```bash
  cd backend && pip install -r requirements.txt && pytest -q
  # Then start server:
  uvicorn app.main:app --host 0.0.0.0 --port 8000
  # Smoke curl:
  curl -X POST http://localhost:8000/api/v1/health/ingest \
    -H "Content-Type: application/json" \
    -d '{"metric_id":"blood_glucose","value":185,"unit":"mg/dL","timestamp":"2024-01-15T08:00:00Z","source":"manual","mission_day":5,"environment":"Space Station"}'
  # Expect 201 with id. Then:
  curl http://localhost:8000/api/v1/health/body-map?mission_day=5&environment=Space%20Station
  # Expect JSON with overall_status "Caution" and nodes including metabolic system.
  ```

### Agent 2: Frontend & Interactive Anatomy UI
- **Owned Files:** Everything under `frontend/` (see structure above).
- **Dependencies:** Requires `shared/openapi.yaml` and generated `frontend/src/types/index.ts` (run `npx openapi-typescript shared/openapi.yaml -o src/types/index.ts` after Backend Agent publishes contracts). Must adhere strictly to API schemas.
- **Implementation Tasks:**
  1. **Scaffold & Theme:** Vite + React + TS + Tailwind. Configure `vite.config.ts` with `@vitejs/plugin-react`, path aliases `@/* → src/*`. Add `open-anatomy-3d-react` + `three` + `@react-three/fiber` + `@react-three/drei` deps.
  2. **API Layer (`services/api.ts`):** Axios instance with `VITE_API_BASE_URL`, typed helpers for every endpoint returning Zod-validated responses.
  3. **Anatomy Viewer (`components/AnatomyViewer.tsx`):** Wrap `open-anatomy-3d-react`'s `AnatomyViewer`. Accept `nodes: BodyMapNode[]` prop. Map `node.anatomy_key` to viewer’s `pins` array; color each pin via `status` (Nominal=#22c55e, Caution=#f59e0b, Critical=#ef4444). Implement `onStructureClick` → open `BodyMapNodeModal`.
  4. **BodyMapNodeModal (`components/BodyMapNode.tsx`):** Modal (Headless UI Dialog) showing: large metric card with current value + unit, trend sparkline (Recharts `AreaChart` mini), `rationale` markdown, expandable `countermeasures` checklist, `escalation` banner if present.
  5. **TimeSeriesChart (`components/TimeSeriesChart.tsx`):** Reusable `LineChart` with X=mission day, Y=metric value, horizontal threshold lines (green/yellow/red from triage engine), tooltip with timestamp + source. Accept `metric_id` + `days` props, fetch via `useHealthData` hook.
  6. **SelfExamGuide (`components/SelfExamGuide.tsx`):** Accordion (Radix UI) per organ system. Steps sourced from static JSON in `src/data/self_exam_guides.json` (authored from Research Report measurement methods). Example: "Quadriceps Ultrasound – 1) Apply gel, 2) Place probe transverse mid-thigh, 3) Capture 3 frames, 4) Upload".
  7. **EnvironmentSelector (`components/EnvironmentSelector.tsx`):** Segmented control (4 options). On change, refetch `/body-map` with new `environment` param; latency badge shows "Comm delay: 0.3 s / 1.3 s / 2.6 s / 20 min" per environment.
  8. **CheckinTracker (`components/CheckinTracker.tsx`):** Daily card grid: "Vitals Logged", "Exercise Done", "Sleep ≥7h", "Mood Checked". POST to `/mission/checkin`; display streak + badges (localStorage cache for offline demo).
  9. **VitalsForm & ImageUploadDropzone (`components/*.tsx`):** React Hook Form + Zod validation matching `HealthMetricCreate`. Dropzone accepts `image/*`, shows preview, calls `/analyze-image`, pre-fills derived value for review before submit.
  10. **Dashboard Layout (`App.tsx`):** Top bar: mission day selector (slider 1-30), environment selector. Left panel: AnatomyViewer (70% width). Right panel: tabbed – Overview (diagnostic cards grid), Trends (TimeSeriesChart picker), Self-Exam, Check-in. Responsive ≤768 px stacks vertically.
- **Definition of Done (Verification):**
  ```bash
  cd frontend && npm ci && npm run build   # no TypeScript errors
  npm run dev -- --host 0.0.0.0 --port 5173
  # Open http://localhost:5173 – verify:
  # 1. 3-D body loads, pins colored, click opens modal with data.
  # 2. Mission day slider updates body map + charts.
  # 3. Environment selector changes latency badge + refetches.
  # 4. Manual form submits → appears in history chart.
  # 5. Image dropzone → analyze → pre-fills form.
  ```

### Agent 3: Multimodal Input & Integration QA
- **Owned Files:** `tests/e2e/`, `tests/fixtures/`, `tests/pytest.ini`, plus integration wiring in `frontend/src/services/api.ts` (already owned by Frontend but QA validates contracts) and `backend/app/services/image_analysis.py` (owned by Backend but QA validates fallback accuracy).
- **Dependencies:** Backend & Frontend servers running (Phase 2).
- **Implementation Tasks:**
  1. **Fixtures:** Commit `sample_ultrasound.png` (femur cross-section), `sample_skin_rash.jpg` (erythema), `sample_ocular.jpg` (fundus) – all CC0 or synthetic.
  2. **Playwright E2E Suite (`tests/e2e/demo_flow.spec.ts`):** Script the exact 3-minute demo narrative:
     - Load dashboard → verify day 1 all Nominal.
     - Slide to day 7 → verify Cardiovascular Caution (orthostatic HR spike), Musculoskeletal Caution (BMD -6%).
     - Click femur → modal shows rationale + "Initiate daily resistance exercise" countermeasure.
     - Switch to Lunar Base → latency badge updates.
     - Upload `sample_ultrasound.png` → analyze → BMD value appears → submit → body map updates.
     - Complete check-in → streak increments.
  3. **Image Upload Tests (`tests/e2e/image_upload.spec.ts`):** Parametrize over three fixtures; assert `/analyze-image` returns plausible numeric ranges (BMD 0.8-1.2, rash 0-3, ONSD 4-6 mm).
  4. **Contract Tests:** `pytest tests/contract/` using `schemathesis` against running `/openapi.json` to ensure no drift.
  5. **Performance Budget:** Assert AnatomyViewer first-frame < 2 s on M1 Mac (CI), API p95 < 200 ms.
  6. **Docker Compose Integration:** Add `test` service in `docker-compose.yml` that runs Playwright against `frontend` + `backend` containers.
- **Definition of Done (Verification):**
  ```bash
  docker compose up --build -d backend frontend
  sleep 10
  docker compose run --rm test npx playwright test tests/e2e/demo_flow.spec.ts
  # All tests green. Final manual walkthrough with judges’ script passes.
  ```

## 5. Execution & Integration Sequence
1. **Phase 1 – Contracts & Parallel Build (Day 1-2):**
   - Orchestrator locks `shared/openapi.yaml`, `.env.example`, `docker-compose.yml`.
   - Backend Agent starts scaffold → publishes OpenAPI → runs `openapi-typescript` → Frontend Agent pulls types.
   - Backend & Frontend agents work **in parallel** on their owned trees.
   - Integration/QA Agent prepares fixtures & Playwright config in parallel.
2. **Phase 2 – Integration & Wiring (Day 3 morning):**
   - `docker compose up -d backend frontend` → verify health endpoints.
   - Frontend consumes live API; fix any CORS / type mismatches.
   - QA runs contract tests (`schemathesis`) → zero failures.
3. **Phase 3 – End-to-End Demo Smoke Test (Day 3 mid-day):**
   ```bash
   # 1. Seed synthetic 30-day mission
   curl -X POST http://localhost:8000/api/v1/health/seed   # custom dev endpoint in Backend
   # 2. Run full Playwright demo script
   docker compose run --rm test npx playwright test tests/e2e/demo_flow.spec.ts --headed
   # 3. Manual judge walkthrough (3 min):
   #    - Open http://localhost:5173
   #    - Slide mission day 1 → 7 → 14 → 21 → 30, narrate color changes
   #    - Click heart → show orthostatic intolerance rationale + fluid-loading countermeasure
   #    - Upload ultrasound → see BMD drop → submit → body map updates
   #    - Switch to Rover → note 20-min latency badge
   #    - Complete check-in → earn "Consistent Monitor" badge
   ```
4. **Go/No-Go:** All Phase 3 steps pass → submit.