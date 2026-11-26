# HawaSaathi REST API Reference

Base prefix: `/api/v1` (Interactive OpenAPI docs available at `/docs`).

## Endpoints

### 1. `GET /api/v1/health`
Returns backend status and boolean configuration flags (`gemini_configured`, `cpcb_configured`) without exposing secret values.

### 2. `GET /api/v1/locations/popular`
Returns curated major Indian cities with verified coordinates.

### 3. `GET /api/v1/locations/search?q=<city>&limit=8`
Queries Open-Meteo Geocoding API prioritizing `IN` results, with offline fallback to curated Indian cities.

### 4. `GET /api/v1/air-quality`
Query parameters:
- `latitude` (float, -90..90, required)
- `longitude` (float, -180..180, required)
- `city_name` (optional string)
- `state` (optional string)
- `refresh` (bool, bypasses 10-min cache)
- `use_demo_if_unavailable` (bool, default `false`)

Returns `AirQualitySnapshot` containing `indian_aqi`, `us_aqi`, `european_aqi`, `category`, `pollutants`, `weather`, `hourly_forecast` (24 points), `alerts`, optional `cpcb_station`, and explicit `provenance`.

### 5. `POST /api/v1/routine/plan` (Rate-limited)
Accepts `RoutinePlanRequest` (`latitude`, `longitude`, `city_name`, `preferences`, `use_demo_if_unavailable`).
Returns `RoutinePlanResponse` with Morning, Afternoon, and Evening structured items (`what_to_do`, `why_it_matters`, `expected_benefit`, `estimated_environmental_impact`, `confidence_and_limitations`) and `generation_mode` (`gemini_ai` or `rule_based_fallback`).

### 6. `POST /api/v1/indoor/assess`
Accepts `IndoorAssessmentRequest` (`room_type`, `cooking_practice`, `ventilation`, `indoor_smoke_source`, `filtration`, `room_size_sqft`, `outdoor_indian_aqi`).
Returns `IndoorAssessmentResponse` with `risk_tier`, `ventilation_timing_advice`, `identified_sources`, `checklist`, and `measurement_disclaimer`.

### 7. `POST /api/v1/impact/calculate`
Accepts `ImpactCalculatorRequest` (`round_trip_commute_km`, `current_commute`, `alternative_commute`, `daily_electricity_kwh_saved`, `weekly_organic_waste_kg_diverted_from_burning`, `active_days_per_week`).
Returns `ImpactCalculatorResponse` with `daily`, `weekly`, `monthly`, `annual_projected_saved_kg_co2e`, `breakdown`, `assumptions`, `emission_factors_used`, and `city_aqi_disclaimer`.

### 8. `POST /api/v1/assistant/chat` (Rate-limited)
Accepts `ChatRequest` (`message`, `latitude`, `longitude`, `city_name`, `preferences`, `history`, `use_demo_if_unavailable`).
Returns `ChatResponse` with `reply`, structured `cards`, `uncertainty_note`, `suggested_follow_ups`, and `generation_mode`.

### 9. `GET /api/v1/community/overview` & `POST /api/v1/community/log`
Returns sustainability challenges, clearly labeled illustrative sample benchmarks, and validates local goal check-ins.

