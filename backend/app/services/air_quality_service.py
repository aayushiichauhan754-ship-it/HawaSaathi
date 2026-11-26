"""Air quality, weather, geocoding, and optional CPCB data integration service."""

from datetime import datetime, timezone
from typing import Any, Dict, List, Optional, Tuple
import httpx

from app.core.cache import TTLCache
from app.core.config import Settings, get_settings
from app.core.security import safe_error_detail, sanitize_text
from app.models.air_quality import (
    AirQualitySnapshot,
    CpcbStationSnapshot,
    DataProvenance,
    HourlyForecastPoint,
    LocationResult,
    PollutantReadings,
    WeatherReadings,
)
from app.services.alert_service import generate_smart_alerts
from app.services.aqi_classifier import classify_indian_aqi, compute_indian_aqi


CURATED_INDIAN_CITIES: List[LocationResult] = [
    LocationResult(name="Delhi", state="Delhi", latitude=28.6139, longitude=77.2090, population=16787941),
    LocationResult(name="Gurugram", state="Haryana", latitude=28.4595, longitude=77.0266, population=1153000),
    LocationResult(name="Noida", state="Uttar Pradesh", latitude=28.5355, longitude=77.3910, population=642381),
    LocationResult(name="Mumbai", state="Maharashtra", latitude=19.0760, longitude=72.8777, population=12442373),
    LocationResult(name="Bengaluru", state="Karnataka", latitude=12.9716, longitude=77.5946, population=8443675),
    LocationResult(name="Kolkata", state="West Bengal", latitude=22.5726, longitude=88.3639, population=4496694),
    LocationResult(name="Chennai", state="Tamil Nadu", latitude=13.0827, longitude=80.2707, population=4646732),
    LocationResult(name="Hyderabad", state="Telangana", latitude=17.3850, longitude=78.4867, population=6809970),
    LocationResult(name="Pune", state="Maharashtra", latitude=18.5204, longitude=73.8567, population=3124458),
    LocationResult(name="Jaipur", state="Rajasthan", latitude=26.9124, longitude=75.7873, population=3046163),
    LocationResult(name="Lucknow", state="Uttar Pradesh", latitude=26.8467, longitude=80.9462, population=2817105),
    LocationResult(name="Patna", state="Bihar", latitude=25.5941, longitude=85.1376, population=1684222),
    LocationResult(name="Kanpur", state="Uttar Pradesh", latitude=26.4499, longitude=80.3319, population=2765348),
    LocationResult(name="Ahmedabad", state="Gujarat", latitude=23.0225, longitude=72.5714, population=5577940),
    LocationResult(name="Varanasi", state="Uttar Pradesh", latitude=25.3176, longitude=82.9739, population=1198491),
    LocationResult(name="Chandigarh", state="Chandigarh", latitude=30.7333, longitude=76.7794, population=1055450),
]


class AirQualityService:
    """Coordinates Open-Meteo Air Quality, Weather, Geocoding, and optional CPCB data."""

    def __init__(self, settings: Optional[Settings] = None) -> None:
        self.settings = settings or get_settings()
        self._aq_cache: TTLCache[AirQualitySnapshot] = TTLCache(
            ttl_seconds=self.settings.air_quality_cache_ttl_seconds
        )
        self._geo_cache: TTLCache[List[LocationResult]] = TTLCache(
            ttl_seconds=self.settings.geocoding_cache_ttl_seconds
        )

    async def search_locations(self, query: str, limit: int = 8) -> List[LocationResult]:
        """Search Indian cities via Open-Meteo Geocoding API with curated fallback."""
        clean_query = sanitize_text(query, max_length=80)
        if len(clean_query) < 2:
            return CURATED_INDIAN_CITIES[:limit]

        cache_key = f"geo:{clean_query.lower()}:{limit}"
        cached = self._geo_cache.get(cache_key)
        if cached is not None:
            return cached

        results: List[LocationResult] = []
        try:
            async with httpx.AsyncClient(timeout=self.settings.http_timeout_seconds) as client:
                resp = await client.get(
                    self.settings.open_meteo_geocoding_url,
                    params={
                        "name": clean_query,
                        "count": max(limit * 2, 10),
                        "language": "en",
                        "format": "json",
                    },
                )
                resp.raise_for_status()
                payload = resp.json()

            raw_items = payload.get("results") or []
            # Prioritize Indian results first, then global matches
            india_items = [item for item in raw_items if item.get("country_code") == "IN"]
            other_items = [item for item in raw_items if item.get("country_code") != "IN"]
            ordered = (india_items + other_items)[:limit]

            for item in ordered:
                results.append(
                    LocationResult(
                        name=str(item.get("name", clean_query)),
                        state=item.get("admin1"),
                        country=str(item.get("country", "India")),
                        country_code=item.get("country_code"),
                        latitude=float(item["latitude"]),
                        longitude=float(item["longitude"]),
                        timezone=item.get("timezone", "Asia/Kolkata"),
                        population=item.get("population"),
                    )
                )
        except Exception:
            # Offline/timeout fallback: match curated Indian cities only (no fake coordinates)
            q_lower = clean_query.lower()
            results = [
                city
                for city in CURATED_INDIAN_CITIES
                if q_lower in city.name.lower() or (city.state and q_lower in city.state.lower())
            ][:limit]

        if results:
            self._geo_cache.set(cache_key, results)
        return results

    async def get_air_quality(
        self,
        latitude: float,
        longitude: float,
        city_name: Optional[str] = None,
        state: Optional[str] = None,
        force_refresh: bool = False,
        use_demo_if_unavailable: bool = False,
    ) -> AirQualitySnapshot:
        """Fetch live Open-Meteo AQI & weather, optionally enrich with CPCB, and compute alerts."""
        resolved_location = self._resolve_location(latitude, longitude, city_name, state)
        cache_key = f"aq:{round(latitude, 2)}:{round(longitude, 2)}"

        if not force_refresh:
            cached = self._aq_cache.get(cache_key)
            if cached is not None:
                # Preserve user's explicit city label if provided
                return cached.model_copy(update={"location": resolved_location})

        try:
            aq_json, weather_json = await self._fetch_open_meteo(latitude, longitude)
            cpcb_snapshot = await self._try_fetch_cpcb(resolved_location.name)
            snapshot = self._build_snapshot(resolved_location, aq_json, weather_json, cpcb_snapshot)
            self._aq_cache.set(cache_key, snapshot)
            return snapshot
        except Exception as exc:
            if use_demo_if_unavailable:
                return self.build_demo_snapshot(resolved_location, reason=safe_error_detail(exc))
            return self.build_unavailable_snapshot(resolved_location, reason=safe_error_detail(exc))

    async def _fetch_open_meteo(
        self, latitude: float, longitude: float
    ) -> Tuple[Dict[str, Any], Dict[str, Any]]:
        """Query Open-Meteo Air Quality and Weather APIs concurrently."""
        aq_params = {
            "latitude": latitude,
            "longitude": longitude,
            "current": "pm2_5,pm10,carbon_monoxide,nitrogen_dioxide,ozone,european_aqi,us_aqi",
            "hourly": "pm2_5,pm10,carbon_monoxide,nitrogen_dioxide,ozone,european_aqi,us_aqi",
            "forecast_days": 2,
            "timezone": "auto",
        }
        weather_params = {
            "latitude": latitude,
            "longitude": longitude,
            "current": "temperature_2m,relative_humidity_2m,wind_speed_10m",
            "hourly": "temperature_2m,relative_humidity_2m,wind_speed_10m",
            "forecast_days": 2,
            "timezone": "auto",
        }

        async with httpx.AsyncClient(timeout=self.settings.http_timeout_seconds) as client:
            aq_resp = await client.get(self.settings.open_meteo_aqi_url, params=aq_params)
            aq_resp.raise_for_status()
            weather_resp = await client.get(self.settings.open_meteo_weather_url, params=weather_params)
            weather_resp.raise_for_status()
            return aq_resp.json(), weather_resp.json()

    async def _try_fetch_cpcb(self, city_name: str) -> Optional[CpcbStationSnapshot]:
        """Attempt optional CPCB ground station lookup via data.gov.in if configured."""
        if not self.settings.cpcb_configured:
            return None
        try:
            async with httpx.AsyncClient(timeout=6.0) as client:
                resp = await client.get(
                    self.settings.data_gov_in_cpcb_url,
                    params={
                        "api-key": self.settings.data_gov_in_api_key,
                        "format": "json",
                        "filters[city]": city_name,
                        "limit": 5,
                    },
                )
                resp.raise_for_status()
                data = resp.json()
            records = data.get("records") or []
            if not records:
                return None
            # Prefer PM2.5 record if present
            chosen = next(
                (r for r in records if str(r.get("pollutant_id", "")).upper() in ("PM2.5", "PM25")),
                records[0],
            )
            avg_val = chosen.get("pollutant_avg")
            parsed_avg = float(avg_val) if avg_val not in (None, "NA", "") else None
            return CpcbStationSnapshot(
                station_name=str(chosen.get("station", "CPCB Station")),
                city=str(chosen.get("city", city_name)),
                state=chosen.get("state"),
                last_update=chosen.get("last_update"),
                pollutant_id=chosen.get("pollutant_id"),
                pollutant_avg=parsed_avg,
            )
        except Exception:
            return None

    def _build_snapshot(
        self,
        location: LocationResult,
        aq_json: Dict[str, Any],
        weather_json: Dict[str, Any],
        cpcb_station: Optional[CpcbStationSnapshot],
    ) -> AirQualitySnapshot:
        """Parse Open-Meteo responses into validated AirQualitySnapshot."""
        curr_aq = aq_json.get("current") or {}
        curr_wx = weather_json.get("current") or {}

        co_ug = _safe_float(curr_aq.get("carbon_monoxide"))
        pollutants = PollutantReadings(
            pm2_5=_safe_float(curr_aq.get("pm2_5")),
            pm10=_safe_float(curr_aq.get("pm10")),
            no2=_safe_float(curr_aq.get("nitrogen_dioxide")),
            o3=_safe_float(curr_aq.get("ozone")),
            co=round(co_ug / 1000.0, 3) if co_ug is not None else None,
        )
        weather = WeatherReadings(
            temperature_c=_safe_float(curr_wx.get("temperature_2m")),
            humidity_pct=_safe_float(curr_wx.get("relative_humidity_2m")),
            wind_speed_kmh=_safe_float(curr_wx.get("wind_speed_10m")),
        )

        indian_aqi, dominant = compute_indian_aqi(pollutants)
        category = classify_indian_aqi(indian_aqi, dominant_pollutant=dominant)

        hourly_points = self._parse_hourly_forecast(aq_json, weather_json, curr_aq.get("time"))
        alerts = generate_smart_alerts(indian_aqi, pollutants, weather, hourly_points)
        best_window, peak_window = _summarize_windows(hourly_points)

        source_type = "hybrid" if cpcb_station else "model_estimate"
        provider_label = (
            "Open-Meteo Air Quality & Weather + CPCB Station (data.gov.in)"
            if cpcb_station
            else "Open-Meteo Air Quality (CAMS Atmospheric Model) & Open-Meteo Weather"
        )
        last_updated = str(curr_aq.get("time") or datetime.now(timezone.utc).isoformat())

        return AirQualitySnapshot(
            status="ok",
            location=location,
            indian_aqi=indian_aqi,
            us_aqi=_safe_int(curr_aq.get("us_aqi")),
            european_aqi=_safe_int(curr_aq.get("european_aqi")),
            category=category,
            pollutants=pollutants,
            weather=weather,
            hourly_forecast=hourly_points,
            alerts=alerts,
            cpcb_station=cpcb_station,
            provenance=DataProvenance(
                source_type=source_type,
                primary_provider=provider_label,
                is_official_observation=cpcb_station is not None,
                is_model_estimate=True,
                is_demo_data=False,
                freshness_label=f"Updated for {last_updated} (cached up to {self.settings.air_quality_cache_ttl_seconds // 60} min)",
                last_updated_iso=last_updated,
                limitations_note=(
                    "Open-Meteo values are atmospheric model estimates (not a neighborhood ground sensor). "
                    "Indian NAQI is computed from current hourly pollutant estimates using CPCB breakpoints as a real-time proxy."
                ),
            ),
            best_outdoor_window=best_window,
            peak_pollution_window=peak_window,
        )

    def _parse_hourly_forecast(
        self,
        aq_json: Dict[str, Any],
        weather_json: Dict[str, Any],
        current_time_str: Optional[str],
    ) -> List[HourlyForecastPoint]:
        """Slice next 24 hours of aligned AQI and weather forecasts."""
        aq_hourly = aq_json.get("hourly") or {}
        wx_hourly = weather_json.get("hourly") or {}

        times: List[str] = aq_hourly.get("time") or []
        if not times:
            return []

        start_idx = 0
        if current_time_str:
            hour_prefix = str(current_time_str)[:13]
            for idx, ts in enumerate(times):
                if str(ts).startswith(hour_prefix):
                    start_idx = idx
                    break

        wx_by_time: Dict[str, int] = {
            str(t): idx for idx, t in enumerate(wx_hourly.get("time") or [])
        }

        points: List[HourlyForecastPoint] = []
        end_idx = min(len(times), start_idx + 24)
        for i in range(start_idx, end_idx):
            ts = str(times[i])
            pm25 = _list_float(aq_hourly.get("pm2_5"), i)
            pm10 = _list_float(aq_hourly.get("pm10"), i)
            no2 = _list_float(aq_hourly.get("nitrogen_dioxide"), i)
            o3 = _list_float(aq_hourly.get("ozone"), i)
            co_ug = _list_float(aq_hourly.get("carbon_monoxide"), i)
            co_mg = round(co_ug / 1000.0, 3) if co_ug is not None else None

            pt_aqi, _ = compute_indian_aqi(
                PollutantReadings(pm2_5=pm25, pm10=pm10, no2=no2, o3=o3, co=co_mg)
            )

            wx_idx = wx_by_time.get(ts)
            temp_c = _list_float(wx_hourly.get("temperature_2m"), wx_idx) if wx_idx is not None else None
            hum_pct = _list_float(wx_hourly.get("relative_humidity_2m"), wx_idx) if wx_idx is not None else None
            wind_kmh = _list_float(wx_hourly.get("wind_speed_10m"), wx_idx) if wx_idx is not None else None

            points.append(
                HourlyForecastPoint(
                    time=ts,
                    indian_aqi=pt_aqi,
                    us_aqi=_list_int(aq_hourly.get("us_aqi"), i),
                    pm2_5=pm25,
                    pm10=pm10,
                    no2=no2,
                    o3=o3,
                    co_mg_m3=co_mg,
                    temperature_c=temp_c,
                    humidity_pct=hum_pct,
                    wind_speed_kmh=wind_kmh,
                )
            )
        return points

    def build_unavailable_snapshot(
        self, location: LocationResult, reason: str
    ) -> AirQualitySnapshot:
        """Return an honest unavailable state without inventing live numbers."""
        return AirQualitySnapshot(
            status="unavailable",
            error_message=(
                f"Live air-quality provider is currently unreachable ({reason}). "
                "Please check connectivity and retry, or enable Sample Winter Smog Preview to test planning tools."
            ),
            location=location,
            indian_aqi=None,
            us_aqi=None,
            european_aqi=None,
            category=classify_indian_aqi(None),
            pollutants=PollutantReadings(),
            weather=WeatherReadings(),
            hourly_forecast=[],
            alerts=[],
            cpcb_station=None,
            provenance=DataProvenance(
                source_type="unavailable",
                primary_provider="Open-Meteo Air Quality & Weather (Unavailable)",
                is_official_observation=False,
                is_model_estimate=False,
                is_demo_data=False,
                freshness_label="Data provider unavailable",
                last_updated_iso=None,
                limitations_note="No live pollutant or weather values were retrieved; HawaSaathi never fabricates live AQI readings.",
            ),
        )

    def build_demo_snapshot(
        self, location: LocationResult, reason: str = "Explicit user-selected offline preview"
    ) -> AirQualitySnapshot:
        """Explicitly labeled sample winter smog scenario when live providers cannot be reached."""
        pollutants = PollutantReadings(pm2_5=168.0, pm10=242.0, no2=64.0, o3=42.0, co=1.65)
        weather = WeatherReadings(temperature_c=16.5, humidity_pct=74.0, wind_speed_kmh=4.8)
        indian_aqi, dominant = compute_indian_aqi(pollutants)
        category = classify_indian_aqi(indian_aqi, dominant_pollutant=dominant)

        hourly: List[HourlyForecastPoint] = []
        # Deterministic diurnal winter smog curve (higher morning/late night, lower afternoon)
        diurnal_pm25 = [
            168, 175, 182, 170, 155, 138, 122, 108,
            96, 92, 95, 105, 118, 132, 148, 162,
            178, 190, 195, 188, 180, 172, 166, 160,
        ]
        now_utc = datetime.now(timezone.utc)
        for offset, pm25_val in enumerate(diurnal_pm25):
            hour_num = (now_utc.hour + offset) % 24
            ts = f"{now_utc.strftime('%Y-%m-%d')}T{hour_num:02d}:00"
            pm10_val = round(pm25_val * 1.42, 1)
            pt_aqi, _ = compute_indian_aqi(
                PollutantReadings(pm2_5=float(pm25_val), pm10=pm10_val, no2=58.0, o3=44.0, co=1.5)
            )
            hourly.append(
                HourlyForecastPoint(
                    time=ts,
                    indian_aqi=pt_aqi,
                    us_aqi=min(350, int(pm25_val * 1.3)),
                    pm2_5=float(pm25_val),
                    pm10=pm10_val,
                    no2=58.0,
                    o3=44.0,
                    co_mg_m3=1.5,
                    temperature_c=round(16.0 + (4.0 if 11 <= hour_num <= 16 else 0.0), 1),
                    humidity_pct=70.0,
                    wind_speed_kmh=7.5 if 12 <= hour_num <= 16 else 4.5,
                )
            )

        alerts = generate_smart_alerts(indian_aqi, pollutants, weather, hourly)
        best_window, peak_window = _summarize_windows(hourly)

        return AirQualitySnapshot(
            status="ok",
            error_message=None,
            location=location,
            indian_aqi=indian_aqi,
            us_aqi=218,
            european_aqi=95,
            category=category,
            pollutants=pollutants,
            weather=weather,
            hourly_forecast=hourly,
            alerts=alerts,
            cpcb_station=None,
            provenance=DataProvenance(
                source_type="demo_snapshot",
                primary_provider="DEMO SAMPLE DATA — Typical North Indian Winter Smog Profile (Not Live)",
                is_official_observation=False,
                is_model_estimate=False,
                is_demo_data=True,
                freshness_label=f"Sample scenario ({reason})",
                last_updated_iso=now_utc.isoformat(),
                limitations_note="DEMO MODE ACTIVE: These values are an illustrative winter smog dataset for offline evaluation, not live observations.",
            ),
            best_outdoor_window=best_window,
            peak_pollution_window=peak_window,
        )

    def _resolve_location(
        self,
        latitude: float,
        longitude: float,
        city_name: Optional[str],
        state: Optional[str],
    ) -> LocationResult:
        if city_name:
            return LocationResult(
                name=sanitize_text(city_name, 80),
                state=sanitize_text(state, 80) if state else None,
                latitude=latitude,
                longitude=longitude,
            )
        # Match nearest curated city within ~0.35 degrees if unnamed
        nearest = min(
            CURATED_INDIAN_CITIES,
            key=lambda c: abs(c.latitude - latitude) + abs(c.longitude - longitude),
        )
        if abs(nearest.latitude - latitude) + abs(nearest.longitude - longitude) < 0.35:
            return nearest.model_copy(update={"latitude": latitude, "longitude": longitude})
        return LocationResult(
            name=f"Selected Location ({latitude:.2f}, {longitude:.2f})",
            latitude=latitude,
            longitude=longitude,
        )


def _safe_float(val: Any) -> Optional[float]:
    if val is None:
        return None
    try:
        return round(float(val), 2)
    except (TypeError, ValueError):
        return None


def _safe_int(val: Any) -> Optional[int]:
    if val is None:
        return None
    try:
        return int(round(float(val)))
    except (TypeError, ValueError):
        return None


def _list_float(seq: Any, idx: int) -> Optional[float]:
    if not isinstance(seq, list) or idx < 0 or idx >= len(seq):
        return None
    return _safe_float(seq[idx])


def _list_int(seq: Any, idx: int) -> Optional[int]:
    if not isinstance(seq, list) or idx < 0 or idx >= len(seq):
        return None
    return _safe_int(seq[idx])


def _summarize_windows(hourly: List[HourlyForecastPoint]) -> Tuple[Optional[str], Optional[str]]:
    valid = [pt for pt in hourly if pt.indian_aqi is not None]
    if not valid:
        return None, None
    best = min(valid, key=lambda p: p.indian_aqi or 999)
    peak = max(valid, key=lambda p: p.indian_aqi or 0)
    best_hr = best.time.split("T")[-1][:5]
    peak_hr = peak.time.split("T")[-1][:5]
    return (
        f"Around {best_hr} (est. AQI {best.indian_aqi})",
        f"Around {peak_hr} (est. AQI {peak.indian_aqi})",
    )

