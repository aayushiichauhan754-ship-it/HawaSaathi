# HawaSaathi System Architecture

## Architectural Principles

1. **Strict Separation of Factual Data & AI Reasoning:** Environmental observations/forecasts are fetched, validated, and classified in deterministic Python services (`air_quality_service.py`, `aqi_classifier.py`, `alert_service.py`) before being passed as read-only context to Gemini.
2. **Server-Side Secret Isolation:** `GEMINI_API_KEY` and `DATA_GOV_IN_API_KEY` reside strictly in backend environment variables (`Settings` in `backend/app/core/config.py`) and are never bundled into frontend assets.
3. **Graceful Degradation:**
   - If Gemini is unconfigured, times out (`GEMINI_TIMEOUT_SECONDS`), or fails schema validation, `RoutinePlannerService` and `ChatAssistantService` automatically switch to deterministic rule-based engines and tag `generation_mode: "rule_based_fallback"`.
   - If Open-Meteo is unreachable, `AirQualityService` returns `status: "unavailable"` without inventing numbers. Users may explicitly opt into `use_demo_if_unavailable` for offline UI evaluation, which is visibly labeled `Sample Winter Smog Data (Demo Mode — Not Live)`.
4. **Performance & Caching:**
   - In-memory TTL cache (`TTLCache`): 10 minutes for air-quality/weather snapshots, 24 hours for geocoding searches.
   - Frontend lazy-loads secondary pages (`RoutinePlannerPage`, `IndoorAssistantPage`, `ImpactCalculatorPage`, `AssistantChatPage`, `CommunityPage`, `SettingsPage`) using `React.lazy`.
5. **Security & Abuse Controls:**
   - Pydantic request validation on all endpoints.
   - Sliding-window per-client rate limiting (`AI_RATE_LIMIT_PER_MINUTE`) on `/api/v1/routine/plan` and `/api/v1/assistant/chat`.
   - Control-character sanitization and error-message secret redaction (`core/security.py`).
   - React JSX auto-escaping (no `dangerouslySetInnerHTML`).

## High-Level Data Flow

```
User Browser (React + Vite)
   │
   ├─► GET /api/v1/locations/search ──► Open-Meteo Geocoding API (24h cache)
   │
   ├─► GET /api/v1/air-quality ───────► Open-Meteo AQI + Weather APIs (10m cache)
   │                                    + Optional data.gov.in CPCB Station
   │                                    ──► CPCB NAQI Sub-Index Classifier
   │                                    ──► Threshold Smart Alert Generator
   │
   ├─► POST /api/v1/routine/plan ─────► Rate Limiter ─► Live Snapshot + Preferences
   │                                    ──► Gemini Structured JSON (or Rule Fallback)
   │
   ├─► POST /api/v1/assistant/chat ───► Rate Limiter ─► Live Snapshot + History
   │                                    ──► Gemini Structured JSON (or Rule Fallback)
   │
   ├─► POST /api/v1/indoor/assess ────► Deterministic Indoor Source & Ventilation Rules
   └─► POST /api/v1/impact/calculate ─► Configurable CO2e Emission Factor Engine
```

