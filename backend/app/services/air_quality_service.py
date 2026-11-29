"""Air quality, weather, geocoding, and optional CPCB data integration service."""

from datetime import datetime, timezone
import logging
from typing import Any, Dict, List, Optional, Tuple

import httpx

from app.core.cache import TTLCache
from app.core.config import Settings, get_settings
from app.core.security import safe_error_detail, sanitize_text
from app.models.air_quality import (
    AirQualitySnapshot,
    CpcbStationSnapshot,
    DataProvenance,
    DataSourceType,
    HourlyForecastPoint,
    LocationResult,
    PollutantReadings,
    WeatherReadings,
)
from app.services.alert_service import generate_smart_alerts
from app.services.aqi_classifier import classify_indian_aqi, compute_indian_aqi

logger = logging.getLogger(__name__)

MIN_SEARCH_QUERY_LENGTH = 2
MAX_SEARCH_QUERY_LENGTH = 100
MAX_STATE_LENGTH = 100
DEFAULT_SEARCH_LIMIT = 8
GEOCODING_MIN_COUNT = 10
GEOCODING_COUNT_MULTIPLIER = 2
COORD_CACHE_PRECISION = 2

FORECAST_DAYS = 2
FORECAST_HOURS_COUNT = 24
CPCB_TIMEOUT_SECONDS = 6.0
CPCB_RECORD_LIMIT = 5

CO_UG_TO_MG_DIVISOR = 1000.0
CO_DECIMAL_PRECISION = 3
FLOAT_DECIMAL_PRECISION = 2
SECONDS_PER_MINUTE = 60

HOUR_PREFIX_LENGTH = 13
TIME_HHMM_LENGTH = 5
FALLBACK_MIN_AQI = 999
FALLBACK_MAX_AQI = 0
NEAREST_CITY_MAX_COORD_DELTA = 0.35

HOURS_PER_DAY = 24
DEMO_PM25 = 168.0
DEMO_PM10 = 242.0
DEMO_NO2 = 64.0
DEMO_O3 = 42.0
DEMO_CO_MG = 1.65
DEMO_TEMP_C = 16.5
DEMO_HUMIDITY_PCT = 74.0
DEMO_WIND_KMH = 4.8
DEMO_US_AQI = 218
DEMO_EUROPEAN_AQI = 95
DEMO_PM10_TO_PM25_RATIO = 1.42
DEMO_HOURLY_NO2 = 58.0
DEMO_HOURLY_O3 = 44.0
DEMO_HOURLY_CO_MG = 1.5
DEMO_US_AQI_MAX = 350
DEMO_US_AQI_PM25_FACTOR = 1.3
DEMO_BASE_TEMP_C = 16.0
DEMO_AFTERNOON_TEMP_BOOST_C = 4.0
DEMO_AFTERNOON_TEMP_START_HOUR = 11
DEMO_AFTERNOON_TEMP_END_HOUR = 16
DEMO_AFTERNOON_WIND_START_HOUR = 12
DEMO_AFTERNOON_WIND_END_HOUR = 16
DEMO_AFTERNOON_WIND_KMH = 7.5
DEMO_OFFPEAK_WIND_KMH = 4.5
DEMO_HUMIDITY_HOURLY_PCT = 70.0
DEMO_TEMP_PRECISION = 1
DEMO_PM10_PRECISION = 1

AQ_FIELDS = "pm2_5,pm10,carbon_monoxide,nitrogen_dioxide,ozone,european_aqi,us_aqi"
WX_FIELDS = "temperature_2m,relative_humidity_2m,wind_speed_10m"

LIVE_HYBRID_PROVIDER_LABEL = "Open-Meteo Air Quality & Weather + CPCB Station (data.gov.in)"
LIVE_MODEL_PROVIDER_LABEL = "Open-Meteo Air Quality (CAMS Atmospheric Model) & Open-Meteo Weather"
LIVE_LIMITATIONS_NOTE = (
    "Open-Meteo values are atmospheric model estimates (not a neighborhood ground sensor). "
    "Indian NAQI is computed from current hourly pollutant estimates using CPCB breakpoints as a real-time proxy."
)
UNAVAILABLE_LIMITATIONS_NOTE = (
    "No live pollutant or weather values were retrieved; HawaSaathi never fabricates live AQI readings."
)
DEMO_LIMITATIONS_NOTE = (
    "DEMO MODE ACTIVE: These values are an illustrative winter smog dataset "
    "for offline evaluation, not live observations."
)
DEMO_PRIMARY_PROVIDER_LABEL = "DEMO SAMPLE DATA — Typical North Indian Winter Smog Profile (Not Live)"

DEMO_DIURNAL_PM25: Tuple[int, ...] = (
    168, 175, 182, 170, 155, 138, 122, 108,
    96, 92, 95, 105, 118, 132, 148, 162,
    178, 190, 195, 188, 180, 172, 166, 160,
)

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
    """Coordinates Open-Meteo Air Quality, Weather, Geocoding, and optional CPCB data.

    Attributes:
        settings: Application configuration containing upstream URLs and timeouts.
    """

    def __init__(self, settings: Optional[Settings] = None) -> None:
        """Initialize the air quality service and in-memory TTL caches.

        Args:
            settings: Optional custom ``Settings`` instance; defaults to global singleton.
        """
        self.settings = settings or get_settings()
        self._aq_cache: TTLCache[AirQualitySnapshot] = TTLCache(
            ttl_seconds=self.settings.air_quality_cache_ttl_seconds,
        )
        self._geo_cache: TTLCache[List[LocationResult]] = TTLCache(
            ttl_seconds=self.settings.geocoding_cache_ttl_seconds,
        )

    async def search_locations(
        self,
        query: str,
        limit: int = DEFAULT_SEARCH_LIMIT,
    ) -> List[LocationResult]:
        """Search Indian cities via Open-Meteo Geocoding API with curated fallback.

        Args:
            query: City or region search text.
            limit: Maximum number of matching locations to return.

        Returns:
            Ordered list of ``LocationResult`` entries prioritizing Indian matches.
        """
        clean_query = sanitize_text(query, max_length=MAX_SEARCH_QUERY_LENGTH, strip_html_tags=True)
        if len(clean_query) < MIN_SEARCH_QUERY_LENGTH:
            return CURATED_INDIAN_CITIES[:limit]
        cache_key = f"geo:{clean_query.lower()}:{limit}"
        cached = self._geo_cache.get(cache_key)
        if cached is not None:
            return cached
        results = await self._resolve_geocoding_or_fallback(clean_query, limit)
        if results:
            self._geo_cache.set(cache_key, results)
        return results

    async def _resolve_geocoding_or_fallback(
        self,
        clean_query: str,
        limit: int,
    ) -> List[LocationResult]:
        """Fetch remote geocoding results or degrade cleanly to offline curated matches.

        Args:
            clean_query: Sanitized search query string.
            limit: Maximum results to return.

        Returns:
            Matching ``LocationResult`` list.
        """
        try:
            return await self._fetch_geocoding_results(clean_query, limit)
        except (httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
            logger.warning("Geocoding API failed for '%s': %s", clean_query, type(exc).__name__)
            return self._fallback_curated_search(clean_query, limit)

    async def _fetch_geocoding_results(
        self,
        clean_query: str,
        limit: int,
    ) -> List[LocationResult]:
        """Query Open-Meteo geocoding API and prioritize Indian results.

        Args:
            clean_query: Sanitized search query string.
            limit: Maximum results to return.

        Returns:
            Parsed list of ``LocationResult`` models.

        Raises:
            httpx.HTTPError: If the upstream HTTP request fails.
            ValueError: If response JSON decoding or coordinate conversion fails.
            KeyError: If required coordinate keys are missing.
        """
        params = _build_geocoding_params(clean_query, limit)
        async with httpx.AsyncClient(timeout=self.settings.http_timeout_seconds) as client:
            resp = await client.get(self.settings.open_meteo_geocoding_url, params=params)
            resp.raise_for_status()
            payload = resp.json()
        return _parse_geocoding_items(payload.get("results") or [], clean_query, limit)

    def _fallback_curated_search(
        self,
        clean_query: str,
        limit: int,
    ) -> List[LocationResult]:
        """Match query text against the curated offline Indian city list.

        Args:
            clean_query: Sanitized search query string.
            limit: Maximum number of matches to return.

        Returns:
            Matching curated ``LocationResult`` entries.
        """
        q_lower = clean_query.lower()
        return [
            city
            for city in CURATED_INDIAN_CITIES
            if q_lower in city.name.lower() or (city.state and q_lower in city.state.lower())
        ][:limit]

    async def get_air_quality(
        self,
        latitude: float,
        longitude: float,
        city_name: Optional[str] = None,
        state: Optional[str] = None,
        force_refresh: bool = False,
        use_demo_if_unavailable: bool = False,
    ) -> AirQualitySnapshot:
        """Fetch live Open-Meteo AQI & weather, optionally enrich with CPCB, and compute alerts.

        Args:
            latitude: Target latitude in decimal degrees.
            longitude: Target longitude in decimal degrees.
            city_name: Optional explicit city display name.
            state: Optional explicit state display name.
            force_refresh: Whether to bypass the in-memory snapshot cache.
            use_demo_if_unavailable: Whether to return an explicit demo snapshot on failure.

        Returns:
            Complete ``AirQualitySnapshot`` with provenance and smart alerts.
        """
        location = self._resolve_location(latitude, longitude, city_name, state)
        cache_key = _build_aq_cache_key(latitude, longitude)
        if not force_refresh:
            cached = self._aq_cache.get(cache_key)
            if cached is not None:
                return cached.model_copy(update={"location": location})
        return await self._fetch_and_cache_snapshot(location, cache_key, use_demo_if_unavailable)

    async def _fetch_and_cache_snapshot(
        self,
        location: LocationResult,
        cache_key: str,
        use_demo_if_unavailable: bool,
    ) -> AirQualitySnapshot:
        """Fetch live air quality payloads, cache valid snapshots, or build fallbacks.

        Args:
            location: Resolved target location metadata.
            cache_key: Cache key for storing successful snapshots.
            use_demo_if_unavailable: Whether to build demo preview data on failure.

        Returns:
            Live, demo, or unavailable ``AirQualitySnapshot``.
        """
        try:
            aq_json, weather_json = await self._fetch_open_meteo(location.latitude, location.longitude)
            cpcb_station = await self._try_fetch_cpcb(location.name)
            snapshot = self._build_snapshot(location, aq_json, weather_json, cpcb_station)
            self._aq_cache.set(cache_key, snapshot)
            return snapshot
        except (httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
            detail = safe_error_detail(exc)
            logger.warning("Air quality fetch failed for %s: %s", location.name, detail)
            if use_demo_if_unavailable:
                return self.build_demo_snapshot(location, reason=detail)
            return self.build_unavailable_snapshot(location, reason=detail)

    async def _fetch_open_meteo(
        self,
        latitude: float,
        longitude: float,
    ) -> Tuple[Dict[str, Any], Dict[str, Any]]:
        """Query Open-Meteo Air Quality and Weather APIs.

        Args:
            latitude: Target latitude in decimal degrees.
            longitude: Target longitude in decimal degrees.

        Returns:
            Tuple of ``(air_quality_json, weather_json)`` response dictionaries.

        Raises:
            httpx.HTTPError: If either upstream request fails or returns non-2xx.
            ValueError: If response body cannot be parsed as JSON.
        """
        aq_params = _build_open_meteo_params(latitude, longitude, AQ_FIELDS)
        wx_params = _build_open_meteo_params(latitude, longitude, WX_FIELDS)
        async with httpx.AsyncClient(timeout=self.settings.http_timeout_seconds) as client:
            aq_resp = await client.get(self.settings.open_meteo_aqi_url, params=aq_params)
            aq_resp.raise_for_status()
            wx_resp = await client.get(self.settings.open_meteo_weather_url, params=wx_params)
            wx_resp.raise_for_status()
            return aq_resp.json(), wx_resp.json()

    async def _try_fetch_cpcb(self, city_name: str) -> Optional[CpcbStationSnapshot]:
        """Attempt optional CPCB ground station lookup via data.gov.in if configured.

        Args:
            city_name: City name filter passed to the CPCB API.

        Returns:
            ``CpcbStationSnapshot`` if configured and records exist, otherwise ``None``.
        """
        if not self.settings.cpcb_configured:
            return None
        try:
            async with httpx.AsyncClient(timeout=CPCB_TIMEOUT_SECONDS) as client:
                resp = await client.get(
                    self.settings.data_gov_in_cpcb_url,
                    params=self._build_cpcb_params(city_name),
                )
                resp.raise_for_status()
                data = resp.json()
            return self._parse_cpcb_record(data.get("records") or [], city_name)
        except (httpx.HTTPError, ValueError, KeyError, TypeError) as exc:
            logger.warning("Optional CPCB lookup failed for %s: %s", city_name, type(exc).__name__)
            return None

    def _build_cpcb_params(self, city_name: str) -> Dict[str, Any]:
        """Build query parameters for the optional CPCB data.gov.in lookup.

        Args:
            city_name: City filter string.

        Returns:
            Dictionary of HTTP query parameters.
        """
        return {
            "api-key": self.settings.data_gov_in_api_key,
            "format": "json",
            "filters[city]": city_name,
            "limit": CPCB_RECORD_LIMIT,
        }

    def _parse_cpcb_record(
        self,
        records: List[Dict[str, Any]],
        city_name: str,
    ) -> Optional[CpcbStationSnapshot]:
        """Select and parse the preferred CPCB ground monitoring record.

        Args:
            records: Raw list of CPCB station records.
            city_name: Fallback city name if missing from the record.

        Returns:
            Parsed ``CpcbStationSnapshot`` or ``None`` if no records are present.
        """
        if not records:
            return None
        chosen = next(
            (r for r in records if str(r.get("pollutant_id", "")).upper() in ("PM2.5", "PM25")),
            records[0],
        )
        avg_val = chosen.get("pollutant_avg")
        parsed_avg = _safe_float(avg_val) if avg_val not in (None, "NA", "") else None
        return CpcbStationSnapshot(
            station_name=str(chosen.get("station", "CPCB Station")),
            city=str(chosen.get("city", city_name)),
            state=chosen.get("state"),
            last_update=chosen.get("last_update"),
            pollutant_id=chosen.get("pollutant_id"),
            pollutant_avg=parsed_avg,
        )

    def _build_snapshot(
        self,
        location: LocationResult,
        aq_json: Dict[str, Any],
        weather_json: Dict[str, Any],
        cpcb_station: Optional[CpcbStationSnapshot],
    ) -> AirQualitySnapshot:
        """Parse Open-Meteo responses into a validated ``AirQualitySnapshot``.

        Args:
            location: Resolved location metadata.
            aq_json: Raw Open-Meteo air-quality JSON payload.
            weather_json: Raw Open-Meteo weather JSON payload.
            cpcb_station: Optional official CPCB station reading.

        Returns:
            Populated ``AirQualitySnapshot`` with category, forecast, and alerts.
        """
        curr_aq = aq_json.get("current") or {}
        pollutants = self._extract_pollutants(curr_aq)
        weather = self._extract_weather(weather_json.get("current") or {})
        indian_aqi, dominant = compute_indian_aqi(pollutants)
        hourly = self._parse_hourly_forecast(aq_json, weather_json, curr_aq.get("time"))
        return self._assemble_live_snapshot(
            location, curr_aq, pollutants, weather, indian_aqi, dominant, hourly, cpcb_station
        )

    def _assemble_live_snapshot(
        self,
        location: LocationResult,
        curr_aq: Dict[str, Any],
        pollutants: PollutantReadings,
        weather: WeatherReadings,
        indian_aqi: Optional[int],
        dominant: Optional[str],
        hourly: List[HourlyForecastPoint],
        cpcb_station: Optional[CpcbStationSnapshot],
    ) -> AirQualitySnapshot:
        """Construct the final validated live ``AirQualitySnapshot`` object.

        Args:
            location: Resolved location metadata.
            curr_aq: Current Open-Meteo AQI dictionary.
            pollutants: Extracted pollutant concentrations.
            weather: Extracted weather observations.
            indian_aqi: Computed Indian NAQI integer or ``None``.
            dominant: Dominant pollutant code.
            hourly: Parsed 24-hour forecast points.
            cpcb_station: Optional CPCB ground station reading.

        Returns:
            Populated live ``AirQualitySnapshot``.
        """
        best_window, peak_window = _summarize_windows(hourly)
        last_updated = str(curr_aq.get("time") or datetime.now(timezone.utc).isoformat())
        kwargs: Dict[str, Any] = {
            "status": "ok", "location": location, "indian_aqi": indian_aqi,
            "us_aqi": _safe_int(curr_aq.get("us_aqi")), "european_aqi": _safe_int(curr_aq.get("european_aqi")),
            "category": classify_indian_aqi(indian_aqi, dominant_pollutant=dominant),
            "pollutants": pollutants, "weather": weather, "hourly_forecast": hourly,
            "alerts": generate_smart_alerts(indian_aqi, pollutants, weather, hourly),
            "cpcb_station": cpcb_station, "provenance": self._build_provenance(cpcb_station, last_updated),
            "best_outdoor_window": best_window, "peak_pollution_window": peak_window,
        }
        return AirQualitySnapshot(**kwargs)

    def _extract_pollutants(self, curr_aq: Dict[str, Any]) -> PollutantReadings:
        """Extract current pollutant readings with CO converted from ug/m3 to mg/m3.

        Args:
            curr_aq: Current air-quality block from Open-Meteo.

        Returns:
            Validated ``PollutantReadings`` model.
        """
        return PollutantReadings(
            pm2_5=_safe_float(curr_aq.get("pm2_5")),
            pm10=_safe_float(curr_aq.get("pm10")),
            no2=_safe_float(curr_aq.get("nitrogen_dioxide")),
            o3=_safe_float(curr_aq.get("ozone")),
            co=_convert_co_ug_to_mg(_safe_float(curr_aq.get("carbon_monoxide"))),
        )

    def _extract_weather(self, curr_wx: Dict[str, Any]) -> WeatherReadings:
        """Extract current surface meteorological measurements.

        Args:
            curr_wx: Current weather block from Open-Meteo.

        Returns:
            Validated ``WeatherReadings`` model.
        """
        return WeatherReadings(
            temperature_c=_safe_float(curr_wx.get("temperature_2m")),
            humidity_pct=_safe_float(curr_wx.get("relative_humidity_2m")),
            wind_speed_kmh=_safe_float(curr_wx.get("wind_speed_10m")),
        )

    def _build_provenance(
        self,
        cpcb_station: Optional[CpcbStationSnapshot],
        last_updated: str,
    ) -> DataProvenance:
        """Construct transparent provenance metadata for live snapshots.

        Args:
            cpcb_station: Optional CPCB ground station reading.
            last_updated: Timestamp string for the current observation.

        Returns:
            ``DataProvenance`` detailing provider, freshness, and limitations.
        """
        source_type: DataSourceType = "hybrid" if cpcb_station else "model_estimate"
        provider_label = LIVE_HYBRID_PROVIDER_LABEL if cpcb_station else LIVE_MODEL_PROVIDER_LABEL
        cache_minutes = self.settings.air_quality_cache_ttl_seconds // SECONDS_PER_MINUTE
        return DataProvenance(
            source_type=source_type,
            primary_provider=provider_label,
            is_official_observation=cpcb_station is not None,
            is_model_estimate=True,
            is_demo_data=False,
            freshness_label=f"Updated for {last_updated} (cached up to {cache_minutes} min)",
            last_updated_iso=last_updated,
            limitations_note=LIVE_LIMITATIONS_NOTE,
        )

    def _parse_hourly_forecast(
        self,
        aq_json: Dict[str, Any],
        weather_json: Dict[str, Any],
        current_time_str: Optional[str],
    ) -> List[HourlyForecastPoint]:
        """Slice the next 24 hours of aligned AQI and weather forecasts.

        Args:
            aq_json: Raw Open-Meteo air-quality JSON payload.
            weather_json: Raw Open-Meteo weather JSON payload.
            current_time_str: Current observation timestamp string for alignment.

        Returns:
            List of up to 24 ``HourlyForecastPoint`` entries.
        """
        aq_hourly = aq_json.get("hourly") or {}
        wx_hourly = weather_json.get("hourly") or {}
        times: List[str] = aq_hourly.get("time") or []
        if not times:
            return []
        start_idx = self._find_forecast_start_index(times, current_time_str)
        wx_by_time = {str(ts): idx for idx, ts in enumerate(wx_hourly.get("time") or [])}
        end_idx = min(len(times), start_idx + FORECAST_HOURS_COUNT)
        return [
            self._build_hourly_point(str(times[idx]), idx, aq_hourly, wx_hourly, wx_by_time)
            for idx in range(start_idx, end_idx)
        ]

    def _find_forecast_start_index(
        self,
        times: List[str],
        current_time_str: Optional[str],
    ) -> int:
        """Locate the starting forecast index matching the current hour prefix.

        Args:
            times: Ordered list of hourly ISO timestamps.
            current_time_str: Current observation timestamp string.

        Returns:
            Zero-based index in ``times`` where the 24-hour slice begins.
        """
        if not current_time_str:
            return 0
        hour_prefix = str(current_time_str)[:HOUR_PREFIX_LENGTH]
        for idx, ts in enumerate(times):
            if str(ts).startswith(hour_prefix):
                return idx
        return 0

    def _build_hourly_point(self, timestamp: str, aq_idx: int, aq_hourly: Dict[str, Any], wx_hourly: Dict[str, Any], wx_by_time: Dict[str, int]) -> HourlyForecastPoint:
        """Build a single aligned hourly forecast entry.

        Args:
            timestamp: Hourly ISO timestamp string.
            aq_idx: Index within the air-quality hourly arrays.
            aq_hourly: Hourly air-quality dictionary.
            wx_hourly: Hourly weather dictionary.
            wx_by_time: Mapping from timestamp string to weather array index.

        Returns:
            Populated ``HourlyForecastPoint``.
        """
        pm25 = _list_float(aq_hourly.get("pm2_5"), aq_idx)
        pm10 = _list_float(aq_hourly.get("pm10"), aq_idx)
        no2 = _list_float(aq_hourly.get("nitrogen_dioxide"), aq_idx)
        o3 = _list_float(aq_hourly.get("ozone"), aq_idx)
        co_mg = _convert_co_ug_to_mg(_list_float(aq_hourly.get("carbon_monoxide"), aq_idx))
        pt_aqi, _ = compute_indian_aqi(PollutantReadings(pm2_5=pm25, pm10=pm10, no2=no2, o3=o3, co=co_mg))
        temp_c, humidity_pct, wind_kmh = _extract_hourly_weather(wx_hourly, wx_by_time.get(timestamp))
        return HourlyForecastPoint(
            time=timestamp, indian_aqi=pt_aqi, us_aqi=_list_int(aq_hourly.get("us_aqi"), aq_idx),
            pm2_5=pm25, pm10=pm10, no2=no2, o3=o3, co_mg_m3=co_mg,
            temperature_c=temp_c, humidity_pct=humidity_pct, wind_speed_kmh=wind_kmh,
        )

    def build_unavailable_snapshot(
        self,
        location: LocationResult,
        reason: str,
    ) -> AirQualitySnapshot:
        """Return an honest unavailable state without inventing live numbers.

        Args:
            location: Target location metadata.
            reason: Sanitized reason why live data could not be retrieved.

        Returns:
            ``AirQualitySnapshot`` marked with ``status="unavailable"``.
        """
        return AirQualitySnapshot(
            status="unavailable",
            error_message=(
                f"Live air-quality provider is currently unreachable ({reason}). "
                "Please check connectivity and retry, or enable Sample Winter Smog Preview to test planning tools."
            ),
            location=location,
            category=classify_indian_aqi(None),
            pollutants=PollutantReadings(),
            weather=WeatherReadings(),
            provenance=_build_unavailable_provenance(),
        )

    def build_demo_snapshot(self, location: LocationResult, reason: str = "Explicit user-selected offline preview") -> AirQualitySnapshot:
        """Build an explicitly labeled sample winter smog scenario for offline previews.

        Args:
            location: Target location metadata.
            reason: Context note explaining why demo mode was activated.

        Returns:
            ``AirQualitySnapshot`` with ``is_demo_data=True``.
        """
        pollutants, weather = _build_demo_pollutants(), _build_demo_weather()
        indian_aqi, dominant = compute_indian_aqi(pollutants)
        now_utc = datetime.now(timezone.utc)
        hourly = self._build_demo_hourly_forecast(now_utc)
        best_window, peak_window = _summarize_windows(hourly)
        return AirQualitySnapshot(
            status="ok", location=location, indian_aqi=indian_aqi,
            us_aqi=DEMO_US_AQI, european_aqi=DEMO_EUROPEAN_AQI,
            category=classify_indian_aqi(indian_aqi, dominant_pollutant=dominant),
            pollutants=pollutants, weather=weather, hourly_forecast=hourly,
            alerts=generate_smart_alerts(indian_aqi, pollutants, weather, hourly),
            provenance=_build_demo_provenance(reason, now_utc.isoformat()),
            best_outdoor_window=best_window, peak_pollution_window=peak_window,
        )

    def _build_demo_hourly_forecast(self, now_utc: datetime) -> List[HourlyForecastPoint]:
        """Generate a deterministic 24-hour diurnal winter smog curve for demo mode.

        Args:
            now_utc: Reference UTC datetime for generating hourly timestamps.

        Returns:
            List of 24 synthetic ``HourlyForecastPoint`` entries.
        """
        date_prefix = now_utc.strftime("%Y-%m-%d")
        return [
            _build_demo_hourly_point(date_prefix, now_utc.hour, offset, pm25_val)
            for offset, pm25_val in enumerate(DEMO_DIURNAL_PM25)
        ]

    def _resolve_location(
        self,
        latitude: float,
        longitude: float,
        city_name: Optional[str],
        state: Optional[str],
    ) -> LocationResult:
        """Resolve explicit or nearest curated location metadata from coordinates.

        Args:
            latitude: Latitude in decimal degrees.
            longitude: Longitude in decimal degrees.
            city_name: Optional user-provided city name.
            state: Optional user-provided state name.

        Returns:
            Resolved ``LocationResult`` object.
        """
        if city_name:
            cleaned_state = sanitize_text(state, MAX_STATE_LENGTH, strip_html_tags=True) if state else None
            return LocationResult(
                name=sanitize_text(city_name, MAX_SEARCH_QUERY_LENGTH, strip_html_tags=True),
                state=cleaned_state,
                latitude=latitude,
                longitude=longitude,
            )
        return _resolve_nearest_curated_city(latitude, longitude)


def _build_aq_cache_key(latitude: float, longitude: float) -> str:
    """Format a rounded coordinate cache key for air quality snapshots.

    Args:
        latitude: Latitude in decimal degrees.
        longitude: Longitude in decimal degrees.

    Returns:
        Cache key string with coordinates rounded to ``COORD_CACHE_PRECISION``.
    """
    return f"aq:{round(latitude, COORD_CACHE_PRECISION)}:{round(longitude, COORD_CACHE_PRECISION)}"


def _build_geocoding_params(clean_query: str, limit: int) -> Dict[str, Any]:
    """Construct Open-Meteo geocoding query parameters.

    Args:
        clean_query: Sanitized search text.
        limit: Desired client result limit.

    Returns:
        Dictionary of HTTP query parameters.
    """
    return {
        "name": clean_query,
        "count": max(limit * GEOCODING_COUNT_MULTIPLIER, GEOCODING_MIN_COUNT),
        "language": "en",
        "format": "json",
    }


def _parse_geocoding_items(
    raw_items: List[Dict[str, Any]],
    clean_query: str,
    limit: int,
) -> List[LocationResult]:
    """Parse raw geocoding items and prioritize Indian matches ahead of global matches.

    Args:
        raw_items: Raw JSON items from Open-Meteo geocoding.
        clean_query: Fallback name when an entry omits ``name``.
        limit: Maximum number of results to return.

    Returns:
        Truncated list of ``LocationResult`` entries.
    """
    india_items = [item for item in raw_items if item.get("country_code") == "IN"]
    other_items = [item for item in raw_items if item.get("country_code") != "IN"]
    return [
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
        for item in (india_items + other_items)[:limit]
    ]


def _build_open_meteo_params(latitude: float, longitude: float, fields: str) -> Dict[str, Any]:
    """Construct Open-Meteo current and hourly forecast query parameters.

    Args:
        latitude: Target latitude in decimal degrees.
        longitude: Target longitude in decimal degrees.
        fields: Comma-separated Open-Meteo variable list.

    Returns:
        Dictionary of HTTP query parameters.
    """
    return {
        "latitude": latitude,
        "longitude": longitude,
        "current": fields,
        "hourly": fields,
        "forecast_days": FORECAST_DAYS,
        "timezone": "auto",
    }


def _convert_co_ug_to_mg(co_ug: Optional[float]) -> Optional[float]:
    """Convert carbon monoxide concentration from ug/m3 to mg/m3.

    Args:
        co_ug: CO concentration in micrograms per cubic meter, or ``None``.

    Returns:
        Rounded CO concentration in mg/m3, or ``None``.
    """
    if co_ug is None:
        return None
    return round(co_ug / CO_UG_TO_MG_DIVISOR, CO_DECIMAL_PRECISION)


def _extract_hourly_weather(
    wx_hourly: Dict[str, Any],
    wx_idx: Optional[int],
) -> Tuple[Optional[float], Optional[float], Optional[float]]:
    """Extract hourly weather metrics when a matching weather index is present.

    Args:
        wx_hourly: Hourly Open-Meteo weather payload dictionary.
        wx_idx: Aligned index into the hourly weather lists, or ``None``.

    Returns:
        Tuple of ``(temperature_c, humidity_pct, wind_speed_kmh)``.
    """
    if wx_idx is None:
        return None, None, None
    return (
        _list_float(wx_hourly.get("temperature_2m"), wx_idx),
        _list_float(wx_hourly.get("relative_humidity_2m"), wx_idx),
        _list_float(wx_hourly.get("wind_speed_10m"), wx_idx),
    )


def _build_unavailable_provenance() -> DataProvenance:
    """Create provenance metadata for unavailable live data states.

    Returns:
        ``DataProvenance`` labeled as ``source_type="unavailable"``.
    """
    return DataProvenance(
        source_type="unavailable",
        primary_provider="Open-Meteo Air Quality & Weather (Unavailable)",
        is_official_observation=False,
        is_model_estimate=False,
        is_demo_data=False,
        freshness_label="Data provider unavailable",
        last_updated_iso=None,
        limitations_note=UNAVAILABLE_LIMITATIONS_NOTE,
    )


def _build_demo_pollutants() -> PollutantReadings:
    """Build representative pollutant readings for offline winter smog demo mode.

    Returns:
        Sample ``PollutantReadings`` instance.
    """
    return PollutantReadings(
        pm2_5=DEMO_PM25,
        pm10=DEMO_PM10,
        no2=DEMO_NO2,
        o3=DEMO_O3,
        co=DEMO_CO_MG,
    )


def _build_demo_weather() -> WeatherReadings:
    """Build representative meteorological readings for offline winter smog demo mode.

    Returns:
        Sample ``WeatherReadings`` instance.
    """
    return WeatherReadings(
        temperature_c=DEMO_TEMP_C,
        humidity_pct=DEMO_HUMIDITY_PCT,
        wind_speed_kmh=DEMO_WIND_KMH,
    )


def _build_demo_provenance(reason: str, last_updated_iso: str) -> DataProvenance:
    """Create explicit demo-mode provenance metadata.

    Args:
        reason: Reason demo mode was triggered.
        last_updated_iso: ISO UTC timestamp for the demo snapshot.

    Returns:
        ``DataProvenance`` marked with ``is_demo_data=True``.
    """
    return DataProvenance(
        source_type="demo_snapshot",
        primary_provider=DEMO_PRIMARY_PROVIDER_LABEL,
        is_official_observation=False,
        is_model_estimate=False,
        is_demo_data=True,
        freshness_label=f"Sample scenario ({reason})",
        last_updated_iso=last_updated_iso,
        limitations_note=DEMO_LIMITATIONS_NOTE,
    )


def _build_demo_hourly_point(date_prefix: str, start_hour: int, offset: int, pm25_val: int) -> HourlyForecastPoint:
    """Construct one synthetic hourly forecast point on the demo diurnal curve.

    Args:
        date_prefix: Reference UTC ``YYYY-MM-DD`` prefix.
        start_hour: Starting UTC hour in ``0..23``.
        offset: Hour offset ``0..23``.
        pm25_val: Illustrative PM2.5 value for this offset.

    Returns:
        Populated ``HourlyForecastPoint``.
    """
    hour_num = (start_hour + offset) % HOURS_PER_DAY
    pm10_val = round(pm25_val * DEMO_PM10_TO_PM25_RATIO, DEMO_PM10_PRECISION)
    pt_aqi, _ = compute_indian_aqi(PollutantReadings(pm2_5=float(pm25_val), pm10=pm10_val, no2=DEMO_HOURLY_NO2, o3=DEMO_HOURLY_O3, co=DEMO_HOURLY_CO_MG))
    temp_boost = DEMO_AFTERNOON_TEMP_BOOST_C if DEMO_AFTERNOON_TEMP_START_HOUR <= hour_num <= DEMO_AFTERNOON_TEMP_END_HOUR else 0.0
    wind_speed = DEMO_AFTERNOON_WIND_KMH if DEMO_AFTERNOON_WIND_START_HOUR <= hour_num <= DEMO_AFTERNOON_WIND_END_HOUR else DEMO_OFFPEAK_WIND_KMH
    return HourlyForecastPoint(
        time=f"{date_prefix}T{hour_num:02d}:00", indian_aqi=pt_aqi,
        us_aqi=min(DEMO_US_AQI_MAX, int(pm25_val * DEMO_US_AQI_PM25_FACTOR)),
        pm2_5=float(pm25_val), pm10=pm10_val, no2=DEMO_HOURLY_NO2, o3=DEMO_HOURLY_O3,
        co_mg_m3=DEMO_HOURLY_CO_MG, temperature_c=round(DEMO_BASE_TEMP_C + temp_boost, DEMO_TEMP_PRECISION),
        humidity_pct=DEMO_HUMIDITY_HOURLY_PCT, wind_speed_kmh=wind_speed,
    )


def _resolve_nearest_curated_city(latitude: float, longitude: float) -> LocationResult:
    """Match coordinates to the closest curated Indian city when close enough.

    Args:
        latitude: Target latitude in decimal degrees.
        longitude: Target longitude in decimal degrees.

    Returns:
        Matching curated ``LocationResult`` or a coordinate-based placeholder.
    """
    nearest = min(
        CURATED_INDIAN_CITIES,
        key=lambda city: abs(city.latitude - latitude) + abs(city.longitude - longitude),
    )
    coord_delta = abs(nearest.latitude - latitude) + abs(nearest.longitude - longitude)
    if coord_delta < NEAREST_CITY_MAX_COORD_DELTA:
        return nearest.model_copy(update={"latitude": latitude, "longitude": longitude})
    return LocationResult(
        name=f"Selected Location ({latitude:.2f}, {longitude:.2f})",
        latitude=latitude,
        longitude=longitude,
    )


def _safe_float(val: Any) -> Optional[float]:
    """Convert an arbitrary value to a rounded float, returning ``None`` on error.

    Args:
        val: Raw value from an upstream JSON payload.

    Returns:
        Float rounded to ``FLOAT_DECIMAL_PRECISION`` decimals, or ``None``.
    """
    if val is None:
        return None
    try:
        return round(float(val), FLOAT_DECIMAL_PRECISION)
    except (TypeError, ValueError):
        return None


def _safe_int(val: Any) -> Optional[int]:
    """Convert an arbitrary value to a rounded int, returning ``None`` on error.

    Args:
        val: Raw value from an upstream JSON payload.

    Returns:
        Rounded integer, or ``None``.
    """
    if val is None:
        return None
    try:
        return int(round(float(val)))
    except (TypeError, ValueError):
        return None


def _list_float(seq: Any, idx: int) -> Optional[float]:
    """Safely extract and parse a float at ``idx`` from a list-like object.

    Args:
        seq: Candidate sequence from upstream JSON.
        idx: Target zero-based element index.

    Returns:
        Parsed float or ``None`` if out of bounds or invalid.
    """
    if not isinstance(seq, list) or idx < 0 or idx >= len(seq):
        return None
    return _safe_float(seq[idx])


def _list_int(seq: Any, idx: int) -> Optional[int]:
    """Safely extract and parse an int at ``idx`` from a list-like object.

    Args:
        seq: Candidate sequence from upstream JSON.
        idx: Target zero-based element index.

    Returns:
        Parsed integer or ``None`` if out of bounds or invalid.
    """
    if not isinstance(seq, list) or idx < 0 or idx >= len(seq):
        return None
    return _safe_int(seq[idx])


def _summarize_windows(
    hourly: List[HourlyForecastPoint],
) -> Tuple[Optional[str], Optional[str]]:
    """Identify the forecasted best outdoor window and peak pollution window.

    Args:
        hourly: Sequence of hourly forecast points.

    Returns:
        Tuple of ``(best_window_label, peak_window_label)``, or ``(None, None)``.
    """
    valid = [pt for pt in hourly if pt.indian_aqi is not None]
    if not valid:
        return None, None
    best = min(valid, key=lambda pt: pt.indian_aqi or FALLBACK_MIN_AQI)
    peak = max(valid, key=lambda pt: pt.indian_aqi or FALLBACK_MAX_AQI)
    best_hr = best.time.split("T")[-1][:TIME_HHMM_LENGTH]
    peak_hr = peak.time.split("T")[-1][:TIME_HHMM_LENGTH]
    return (
        f"Around {best_hr} (est. AQI {best.indian_aqi})",
        f"Around {peak_hr} (est. AQI {peak.indian_aqi})",
    )
