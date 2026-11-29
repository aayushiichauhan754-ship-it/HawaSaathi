# HawaSaathi — AI-Powered Urban Air Quality Companion

**Tagline:** *Breathe Smarter. Live Healthier. Build a Cleaner Tomorrow.*

HawaSaathi is a full-stack GenAI web application built to help Indian families, students, commuters, and neighborhoods navigate urban air pollution and severe winter smog by translating live atmospheric forecasts and CPCB National Air Quality Index (NAQI) thresholds into personalized daily routines, vulnerable-group & school advisories, indoor air hygiene checklists, transparent emission impact comparisons, and grounded AI guidance.

---

## Problem Statement

Every autumn and winter, millions of residents across North India and major Indian metro corridors face recurring air-quality emergencies driven by converging seasonal and urban factors:

1. **Crop Residue (Parali) Burning (Oct–Nov):** Post-monsoon paddy harvest fires across Punjab, Haryana, and western Uttar Pradesh generate dense smoke plumes transported into Delhi-NCR and the Indo-Gangetic Plain.
2. **Diwali & Festival Pollution Spikes:** Firecracker emissions release acute overnight bursts of ultrafine PM2.5, sulfur compounds, and metallic aerosols into calm, cooling night air.
3. **Winter Smog & Thermal Inversions (Nov–Jan):** Cold surface temperatures trap vehicular exhaust, road dust, DG-set emissions, and open waste-burning smoke beneath a shallow boundary layer—causing early-morning and late-evening AQI spikes into **Very Poor (301–400)** and **Severe (401–500)** categories.
4. **Actionability & Trust Gap:** Existing AQI apps display raw pollutant numbers without explaining *when* it is safer to commute, *how* to protect children, elders, and asthma/heart patients, *how* indoor cooking/incense practices amplify exposure, or *which* sustainable daily habits measurably reduce emissions—while keeping model estimates distinct from official CPCB ground monitors.

HawaSaathi bridges this gap by combining deterministic environmental classification, Indian-context health & school advisories, bilingual (English/Hindi) accessibility, and schema-grounded Google Gemini AI guidance.

---

## Indian Context & Relevance

- **CPCB National Air Quality Index (NAQI) Alignment:** Server-side sub-index calculation across all 6 official Indian categories (*Good* 0–50, *Satisfactory* 51–100, *Moderately Polluted* 101–200, *Poor* 201–300, *Very Poor* 301–400, *Severe* 401–500) and India 24h NAAQS benchmarks (`60 µg/m³` for PM2.5, `100 µg/m³` for PM10).
- **Seasonal Smog Intelligence:** Dedicated context on Punjab/Haryana harvest smoke plumes, Diwali cracker spikes, and winter temperature inversions across the Landing and Dashboard views.
- **Vulnerable Household & School Protection:** Dedicated advisories for children, senior citizens (60+), and asthma/COPD/heart conditions, plus AQI-tiered school outdoor assembly and sports guidance aligned with GRAP awareness.
- **Indian Household Reality:** Accounts for LPG/tadka cooking ventilation, agarbatti/dhoop/diya and mosquito-coil smoke indoors, Indian commute modes (Metro Rail, city bus, two-wheeler, CNG auto, carpool), and open leaf/waste burning prevention.
- **English & Hindi Language Support:** Built-in English (`en`) and Hindi (`hi`) translations (`frontend/src/i18n/translations.ts`) switchable from Settings.

---

## Features Mapped to Requirements

| Requirement Area | Implemented Module & Capabilities | Location |
|---|---|---|
| **Indian Smog Awareness & Context** | Crop-burning season (Oct–Nov), Diwali spikes, winter thermal inversion, India AQI benchmarks, and health impact awareness | [LandingPage.tsx](frontend/src/pages/LandingPage.tsx) |
| **Real-Time AQI & Forecast Dashboard** | Open-Meteo AQI & Weather, optional official CPCB `data.gov.in` station feed, 24h forecast chart, cleaner/peak windows, seasonal context banner, vulnerable-group advisory, AQI-based school advisory, CPCB provenance note, medical disclaimer | [DashboardPage.tsx](frontend/src/pages/DashboardPage.tsx) |
| **Smart Threshold Alerts** | Automated in-app alerts for Poor/Very Poor/Severe AQI, elevated PM2.5, calm-wind inversions, and upcoming 24h forecast peaks | [SmartAlertsPanel.tsx](frontend/src/components/dashboard/SmartAlertsPanel.tsx) |
| **AI Daily Routine Planner** | Gemini structured-JSON (or deterministic rule-based fallback) Morning, Afternoon, and Evening schedule adapted to role, commute, household routine, and sensitive members | [RoutinePlannerPage.tsx](frontend/src/pages/RoutinePlannerPage.tsx) |
| **Indoor Air Quality Intelligence** | Interactive room, cooking, ventilation, indoor smoke, and filtration profiler generating a persistent checklist with scientific rationale and honest no-sensor disclaimer | [IndoorAssistantPage.tsx](frontend/src/pages/IndoorAssistantPage.tsx) |
| **Emission Impact Calculator** | Compares solo petrol/diesel cars, two-wheelers, CNG autos, carpools, buses, metro, EVs, cycling/walking, electricity savings, and waste composting vs. open burning with transparent CO2e factors | [ImpactCalculatorPage.tsx](frontend/src/pages/ImpactCalculatorPage.tsx) |
| **HawaSaathi AI Companion** | Context-aware conversational assistant grounded in live city AQI, weather, and user lifestyle, returning structured recommendation cards and uncertainty notes | [AssistantChatPage.tsx](frontend/src/pages/AssistantChatPage.tsx) |
| **Community Action Center** | India-specific weekly challenges (no firecrackers, carpool, public transit, zero leaf/waste burning, red-light engine off), festival environmental pledges, per-challenge CO2e & PM2.5 impact metrics, and clearly labeled sample benchmarks | [CommunityPage.tsx](frontend/src/pages/CommunityPage.tsx) |
| **Household Profiles, Alerts & i18n** | Family member profiles (child, elderly, pregnant, outdoor commuter), health conditions (asthma, heart disease, COPD, allergies), notification threshold controls, English/Hindi language toggle, and backend readiness check | [SettingsPage.tsx](frontend/src/pages/SettingsPage.tsx) |

---

## GenAI Usage Details (Google Gemini API)

HawaSaathi integrates the Google **Gemini API** (`google-genai`, default model `gemini-2.5-flash`) strictly on the **server side** (`backend/app/services/gemini_service.py`) so API keys are never exposed to the browser:

1. **Conversational AI Companion (`/api/v1/assistant/chat`):**
   - Grounded in the user's selected city, live Indian NAQI, dominant pollutant, weather dispersion metrics, and saved routine preferences.
   - Uses Pydantic `response_schema` (`StructuredChatAIOutput`) to return concise replies, 1–3 actionable `RecommendationCard` objects, an explicit `uncertainty_note`, and suggested follow-ups.
   - System instructions enforce zero fabricated AQI numbers and non-diagnostic preventive guidance.
2. **AI Personalized Daily Routine Planner (`/api/v1/routine/plan`):**
   - Passes the 16-hour hourly AQI/PM2.5/wind forecast alongside the user's role, commute mode, duration, activity preference, household routine, and sensitive-member flag.
   - Returns structured Morning, Afternoon, and Evening plans (`StructuredRoutineAIOutput`) with specific time windows, environmental rationale, expected benefits, and limitations.
3. **Indoor Recommendations & Grounded Fallback:**
   - The Indoor Air Quality Intelligence module (`/api/v1/indoor/assess`) evaluates room, cooking, smoke, and ventilation inputs deterministically calibrated with outdoor AQI—and users can also ask the Gemini AI Companion follow-up questions about their indoor setup, DIY HEPA setups, or cooking exhaust habits.
   - Whenever `GEMINI_API_KEY` is unconfigured, times out (`GEMINI_TIMEOUT_SECONDS`), or fails schema validation, `RoutinePlannerService` and `ChatAssistantService` seamlessly fall back to deterministic AQI-adaptive rule engines and clearly tag `generation_mode: "rule_based_fallback"`.

---

## Architecture Overview

```
User Browser (React 18 + Vite + Tailwind + Recharts + EN/HI i18n)
   │
   ├─► GET  /api/v1/locations/search   ──► Open-Meteo Geocoding API (24h TTL cache)
   ├─► GET  /api/v1/air-quality        ──► Open-Meteo AQI + Weather (10m TTL cache)
   │                                       + Optional data.gov.in CPCB Ground Station
   │                                       ──► CPCB NAQI Sub-Index Classifier
   │                                       ──► Smart Threshold Alert Engine
   ├─► POST /api/v1/routine/plan       ──► Rate Limiter ─► Live Snapshot + Profile
   │                                       ──► Gemini Structured JSON (or Rule Fallback)
   ├─► POST /api/v1/assistant/chat     ──► Rate Limiter ─► Live Snapshot + Chat History
   │                                       ──► Gemini Structured JSON (or Rule Fallback)
   ├─► POST /api/v1/indoor/assess      ──► Deterministic Indoor Source & Ventilation Rules
   ├─► POST /api/v1/impact/calculate   ──► Transparent India Grid & Commute CO2e Engine
   └─► GET  /api/v1/community/overview ──► Clean-Air Challenges & Sample Benchmarks
```

For deeper architectural details, see [docs/ARCHITECTURE.md](docs/ARCHITECTURE.md) and [docs/API.md](docs/API.md).

### Project Structure

```
hawasaathi/
├── .env.example
├── Dockerfile
├── render.yaml
├── README.md
├── docs/
│   ├── ARCHITECTURE.md
│   ├── API.md
│   └── DEPLOYMENT.md
├── backend/
│   ├── requirements.txt
│   ├── pytest.ini
│   ├── app/
│   │   ├── main.py
│   │   ├── api/routes.py
│   │   ├── core/        # config, TTL cache, rate limiter, sanitization
│   │   ├── models/      # Pydantic request/response & Gemini schemas
│   │   └── services/    # NAQI classifier, Open-Meteo, Gemini, planners, calculator
│   └── tests/           # Unit & FastAPI integration tests
└── frontend/
    ├── package.json
    ├── vite.config.ts
    ├── vercel.json
    └── src/
        ├── i18n/        # English & Hindi translation bundle (translations.ts)
        ├── components/  # Layout, common badges, charts, alert panels, cards
        ├── hooks/       # LocalStorage & air quality state hooks
        ├── pages/       # 8 responsive pages
        ├── services/    # Typed REST client
        ├── types/       # TypeScript domain interfaces
        └── utils/       # AQI helpers & Vitest tests
```

---

## Setup Instructions (Local Development)

### 1. Environment Configuration
Copy `.env.example` to `.env` in the project root:
```bash
cp .env.example .env
```
Configure optional environment variables:
- `GEMINI_API_KEY`: Enables Google Gemini AI for Routine Planning and AI Companion chat (deterministic rule-based fallback runs automatically if omitted).
- `DATA_GOV_IN_API_KEY`: Optional official CPCB ground-station enrichment via `data.gov.in`.

### 2. Backend Setup (FastAPI)
```bash
cd backend
python -m pip install -r requirements.txt
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```
Interactive API documentation is served at `http://127.0.0.1:8000/docs`.

### 3. Frontend Setup (React + Vite)
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`. Vite proxies `/api/*` requests directly to `http://127.0.0.1:8000`.

### 4. Running Tests & Verification
**Backend (pytest):**
```bash
cd backend
python -m pytest -v
```

**Frontend (TypeScript build & Vitest):**
```bash
cd frontend
npm run build
npm test
```

---

## Deployment Instructions

HawaSaathi supports both **single-container unified deployment** (recommended) and **split frontend/backend deployment**. See [docs/DEPLOYMENT.md](docs/DEPLOYMENT.md) for complete steps.

### Option 1: Docker / Render Blueprint (Single Service)
The root `Dockerfile` builds `frontend/dist/` and serves it directly from FastAPI (`backend/app/main.py`) on `$PORT`, avoiding cross-origin issues:
```bash
docker build -t hawasaathi .
docker run -p 8000:8000 -e GEMINI_API_KEY=your_key_here hawasaathi
```
Or deploy via **Render Blueprint** using `render.yaml` and set `GEMINI_API_KEY` (and optionally `DATA_GOV_IN_API_KEY`) in the Render dashboard.

### Option 2: Split Deployment (Vercel Frontend + Render/Railway Backend)
1. **Backend:** Root `backend`, build `pip install -r requirements.txt`, start `uvicorn app.main:app --host 0.0.0.0 --port $PORT`, and set `CORS_ORIGINS` to your Vercel URL.
2. **Frontend:** Root `frontend`, build `npm run build`, output `dist`, and set `VITE_API_BASE_URL` to your backend URL (`frontend/vercel.json` handles SPA routing).

---

## Known Limitations & Transparency

- **Model-Based Estimates vs. Ground Monitors:** Without `DATA_GOV_IN_API_KEY`, pollutant estimates come from Open-Meteo's CAMS atmospheric model grid rather than street-level CPCB monitors; localized roadside hotspots can vary.
- **Hourly NAQI Proxy:** Official CPCB NAQI bulletins use 24-hour averages for PM2.5/PM10/NO2 and 8-hour averages for O3/CO. HawaSaathi applies CPCB breakpoints to live hourly estimates as a responsive indicator and labels this clearly in the UI.
- **No Indoor Sensor Hardware:** The Indoor Air Quality module evaluates qualitative household drivers and practices; it does not claim to measure indoor PM2.5 without a physical sensor.
- **Client-Local Persistence & In-App Alerts:** Family profiles, health sensitivities, language preference, community pledges, and alert preferences are stored locally in browser `localStorage`; alerts are evaluated in-app rather than via background push notifications.
- **Medical Disclaimer:** HawaSaathi provides informational environmental guidance only and is not a substitute for professional medical diagnosis or clinical care.
