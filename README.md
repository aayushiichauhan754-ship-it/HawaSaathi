# HawaSaathi — AI-Powered Urban Air Quality Companion

**Tagline:** *Breathe Smarter. Live Healthier. Build a Cleaner Tomorrow.*

HawaSaathi is a full-stack GenAI web application built to help Indian families and communities navigate severe winter smog and urban air pollution by translating real atmospheric data into personalized daily decisions, indoor air hygiene checklists, transparent emission impact comparisons, and grounded AI guidance.

---

## Implemented Features

1. **Smart Air Quality Dashboard**
   - Live pollutant & meteorological retrieval via **Open-Meteo Air Quality** (`pm2_5`, `pm10`, `no2`, `o3`, `co`, `us_aqi`, `european_aqi`) and **Open-Meteo Weather** (`temperature_2m`, `relative_humidity_2m`, `wind_speed_10m`).
   - Optional official **CPCB Ground Station** integration via `data.gov.in` when `DATA_GOV_IN_API_KEY` is configured.
   - Server-side **Indian CPCB NAQI** sub-index calculation & dominant-pollutant attribution across all 6 NAQI categories.
   - 24-hour forecast chart (Recharts), cleaner/peak window detection, Indian city search (Open-Meteo Geocoding + curated major Indian cities), browser GPS geolocation with manual fallback, and explicit **Model Estimate vs. Official CPCB vs. Demo Preview** provenance pills.
2. **AI Personalized Daily Routine Planner**
   - Uses Google **Gemini API** (`google-genai` with structured Pydantic `response_schema`) or an automatic **AQI-adaptive rule-based fallback** when Gemini is unconfigured or unavailable.
   - Generates Morning, Afternoon, and Evening plans tailored to user role, commute mode, commute duration, activity preference, household routine, and sensitive-member flag.
3. **Indoor Air Quality Intelligence**
   - Interactive room, cooking, ventilation, indoor smoke, and filtration profiler.
   - Generates an interactive persistent checklist with scientific explanations without falsely claiming to measure indoor AQI without a physical sensor.
4. **Sustainable Lifestyle & Emission Impact Calculator**
   - Compares solo petrol/diesel vehicles, two-wheelers, CNG autos, carpools, buses, metro rail, EVs, cycling/walking, household electricity savings, and waste composting vs. open burning.
   - Outputs daily, weekly, monthly, and annual CO2e comparisons with transparent emission factors, assumptions, and explicit city-AQI limitations.
5. **HawaSaathi AI Assistant**
   - Context-aware conversational assistant grounded in the user's selected city, latest air-quality snapshot, and lifestyle profile, returning structured recommendation cards and uncertainty notes.
6. **Community Action Center**
   - Interactive weekly clean-air & sustainability challenge tracker persisted locally, paired with explicitly labeled illustrative sample benchmarks (no fabricated aggregate user counts).
7. **Smart Threshold Alerts & Settings**
   - In-app threshold alerts for Severe/Very Poor/Poor AQI, elevated PM2.5, calm-wind inversions, and upcoming 24-hour forecast peaks.

---

## Project Structure

```
hawasaathi/
├── .env.example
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
    └── src/
        ├── components/  # Layout, common badges, charts, alert panels, cards
        ├── hooks/       # LocalStorage & air quality state hooks
        ├── pages/       # 8 responsive pages
        ├── services/    # Typed REST client
        ├── types/       # TypeScript domain interfaces
        └── utils/       # AQI helpers & Vitest tests
```

---

## Quick Start (Local Development)

### 1. Environment Configuration
Copy `.env.example` to `.env` in the project root:
```bash
cp .env.example .env
```
Add your optional server-side `GEMINI_API_KEY` (and optional `DATA_GOV_IN_API_KEY` for official CPCB station enrichment). Without `GEMINI_API_KEY`, HawaSaathi automatically uses its deterministic AQI-adaptive fallback engine.

### 2. Backend Setup (FastAPI)
```bash
cd backend
python -m pip install -r requirements.txt
uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```
API docs are available at `http://127.0.0.1:8000/docs`.

### 3. Frontend Setup (React + Vite)
```bash
cd frontend
npm install
npm run dev
```
Open `http://localhost:5173`. Vite proxies `/api/*` requests directly to `http://127.0.0.1:8000`.

---

## Running Tests

### Backend Tests (pytest)
```bash
cd backend
python -m pytest -v
```

### Frontend Build & Tests (TypeScript + Vite + Vitest)
```bash
cd frontend
npm run build
npm test
```

---

## Known Limitations

- **Model-Based Estimates vs. Ground Monitors:** Without `DATA_GOV_IN_API_KEY`, air quality values come from Open-Meteo's CAMS atmospheric model grid rather than street-level CPCB monitors; localized roadside hotspots can differ.
- **Hourly NAQI Proxy:** Official CPCB NAQI uses 24-hour averages for PM2.5/PM10/NO2 and 8-hour averages for O3/CO. HawaSaathi applies CPCB breakpoints to current hourly estimates as a real-time indicator and states this clearly in UI provenance notes.
- **No Indoor Sensor Hardware:** The Indoor Air Quality module evaluates qualitative drivers and practices; it cannot measure indoor PM2.5 without a physical indoor sensor.
- **Client-Local Persistence:** Community check-ins, indoor checklists, and preferences are stored in browser `localStorage` rather than a central multi-user database; aggregate community counters are intentionally omitted rather than fabricated.
- **In-App Alerts Only:** Smart alerts run during active API requests in-app; background push notifications are not implemented.

