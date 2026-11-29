"""Module B: AI Personalized Daily Routine Planner with AQI-adaptive rule-based fallback."""

import logging
from typing import Dict, List, Literal, Optional, Tuple

from app.core.config import EMISSION_FACTORS, Settings, get_settings
from app.core.security import sanitize_text
from app.models.air_quality import AirQualitySnapshot
from app.models.routine import (
    RoutinePlanResponse,
    RoutinePreferences,
    RoutineRecommendationItem,
    StructuredRoutineAIOutput,
)
from app.services.gemini_service import GeminiService

logger = logging.getLogger(__name__)

MAX_HOUSEHOLD_ROUTINE_LENGTH = 300
FORECAST_PREVIEW_HOURS = 16
TIME_HHMM_LENGTH = 5
AQI_POOR_THRESHOLD = 200
AQI_SENSITIVE_THRESHOLD = 150
AQI_VERY_POOR_THRESHOLD = 300
MIN_ESTIMATED_COMMUTE_KM = 4.0
MINUTES_PER_HOUR = 60.0
AVG_URBAN_SPEED_KMH = 22.0
KM_PRECISION = 1
CO2E_PRECISION = 2

ROUTINE_SYSTEM_PROMPT = """You are HawaSaathi, an environmental intelligence planner helping Indian families navigate air pollution.
Rules:
1. Ground every recommendation strictly in the provided location, AQI, pollutant concentrations, weather, and 24-hour forecast.
2. NEVER invent AQI readings, sensor measurements, or weather values. If data is unavailable, say so honestly.
3. NEVER make unsupported medical claims, diagnose conditions, or prescribe treatments. Keep advice practical, preventive, and environmental.
4. Provide practical Indian urban context (morning/evening winter smog inversions, traffic corridors, LPG cooking ventilation, metro/bus/carpool options).
5. Return structured JSON matching the schema with Morning, Afternoon, and Evening recommendations."""

DISCLAIMER_TEXT = (
    "HawaSaathi provides informational environmental and daily-routine guidance based on available air-quality estimates. "
    "It is not medical advice; consult a qualified healthcare professional for personal health or respiratory concerns."
)


class RoutinePlannerService:
    """Generates adaptive Morning, Afternoon, and Evening action plans.

    Attributes:
        settings: Application configuration.
        gemini: Structured Gemini generation client.
    """

    def __init__(
        self,
        gemini_service: Optional[GeminiService] = None,
        settings: Optional[Settings] = None,
    ) -> None:
        """Initialize the routine planner service.

        Args:
            gemini_service: Optional custom ``GeminiService`` instance.
            settings: Optional custom ``Settings`` instance.
        """
        self.settings = settings or get_settings()
        self.gemini = gemini_service or GeminiService(self.settings)

    async def build_routine(
        self,
        snapshot: AirQualitySnapshot,
        preferences: RoutinePreferences,
    ) -> RoutinePlanResponse:
        """Generate an adaptive routine via Gemini AI, falling back to rules.

        Args:
            snapshot: Grounded air quality and forecast snapshot.
            preferences: User lifestyle and commute preferences.

        Returns:
            Complete ``RoutinePlanResponse`` with Morning/Afternoon/Evening plans.
        """
        clean_household = sanitize_text(preferences.household_routine, MAX_HOUSEHOLD_ROUTINE_LENGTH)
        clean_prefs = preferences.model_copy(update={"household_routine": clean_household})

        ai_output = await self._try_gemini_routine(snapshot, clean_prefs)
        if ai_output is not None:
            return self._format_routine_response(ai_output, snapshot, "gemini_ai", self.settings.gemini_model)

        logger.info("Using rule-based routine fallback for city %s", snapshot.location.name)
        fallback = self._build_rule_based_routine(snapshot, clean_prefs)
        return self._format_routine_response(fallback, snapshot, "rule_based_fallback", None)

    def _format_routine_response(
        self,
        output: StructuredRoutineAIOutput,
        snapshot: AirQualitySnapshot,
        generation_mode: Literal["gemini_ai", "rule_based_fallback"],
        model_name: Optional[str],
    ) -> RoutinePlanResponse:
        """Package structured routine output into ``RoutinePlanResponse``.

        Args:
            output: Structured routine output from Gemini or rules.
            snapshot: Grounding air quality snapshot.
            generation_mode: Engine used to produce the plan.
            model_name: Gemini model identifier when applicable.

        Returns:
            Populated ``RoutinePlanResponse``.
        """
        return RoutinePlanResponse(
            city_name=snapshot.location.name,
            indian_aqi=snapshot.indian_aqi,
            aqi_category=snapshot.category.category,
            data_source_type=snapshot.provenance.source_type,
            generation_mode=generation_mode,
            model_name=model_name,
            summary=output.summary,
            aqi_context_note=output.aqi_context_note,
            recommendations=output.recommendations,
            disclaimer=DISCLAIMER_TEXT,
        )

    async def _try_gemini_routine(
        self,
        snapshot: AirQualitySnapshot,
        prefs: RoutinePreferences,
    ) -> Optional[StructuredRoutineAIOutput]:
        """Attempt structured routine generation via Gemini when live data is ready.

        Args:
            snapshot: Grounding air quality snapshot.
            prefs: Sanitized user preferences.

        Returns:
            ``StructuredRoutineAIOutput`` on success, or ``None``.
        """
        if not self.gemini.is_available or snapshot.status == "unavailable":
            return None
        prompt = self._build_routine_prompt(snapshot, prefs)
        return await self.gemini.generate_structured(
            system_instruction=ROUTINE_SYSTEM_PROMPT,
            prompt=prompt,
            response_schema=StructuredRoutineAIOutput,
        )

    def _build_forecast_snippet(self, snapshot: AirQualitySnapshot) -> str:
        """Format compact hourly forecast lines for Gemini prompt grounding.

        Args:
            snapshot: Grounding air quality snapshot.

        Returns:
            Pipe-delimited summary string of forecast hours.
        """
        points = [
            f"{pt.time.split('T')[-1][:TIME_HHMM_LENGTH]}: AQI={pt.indian_aqi}, "
            f"PM2.5={pt.pm2_5}, Wind={pt.wind_speed_kmh}km/h"
            for pt in snapshot.hourly_forecast[:FORECAST_PREVIEW_HOURS]
        ]
        return " | ".join(points)

    def _build_routine_prompt(self, snapshot: AirQualitySnapshot, prefs: RoutinePreferences) -> str:
        """Construct the grounded prompt for Gemini routine generation.

        Args:
            snapshot: Grounding air quality snapshot.
            prefs: Sanitized user preferences.

        Returns:
            Prompt string containing live metrics, forecast preview, and user profile.
        """
        loc = snapshot.location
        p = snapshot.pollutants
        w = snapshot.weather
        return (
            f"\nLocation: {loc.name} ({loc.state or loc.country})\n"
            f"Source: {snapshot.provenance.primary_provider} ({snapshot.provenance.source_type})\n"
            f"Current Indian AQI: {snapshot.indian_aqi} ({snapshot.category.category}), Dominant={snapshot.category.dominant_pollutant}\n"
            f"Pollutants: PM2.5={p.pm2_5}, PM10={p.pm10}, NO2={p.no2}, O3={p.o3}, CO={p.co}\n"
            f"Weather: Temp={w.temperature_c}C, Humidity={w.humidity_pct}%, Wind={w.wind_speed_kmh}km/h\n"
            f"Best Window: {snapshot.best_outdoor_window} | Peak Window: {snapshot.peak_pollution_window}\n"
            f"Forecast: {self._build_forecast_snippet(snapshot)}\n"
            f"Profile: Role={prefs.role}, Commute={prefs.commute_mode} ({prefs.commute_duration_minutes}m), "
            f"Activity={prefs.activity_preference}, Routine={prefs.household_routine}, "
            f"SensitiveMembers={prefs.sensitive_household_members}\n"
            "Generate 3 to 4 Morning/Afternoon/Evening JSON recommendations."
        )

    def _build_rule_based_routine(self, snapshot: AirQualitySnapshot, prefs: RoutinePreferences) -> StructuredRoutineAIOutput:
        """Build a deterministic, AQI-adaptive routine when Gemini is unavailable.

        Args:
            snapshot: Grounding air quality snapshot.
            prefs: Sanitized user preferences.

        Returns:
            ``StructuredRoutineAIOutput`` covering Morning, Afternoon, and Evening.
        """
        aqi, city = snapshot.indian_aqi, snapshot.location.name
        if aqi is None or snapshot.status == "unavailable":
            return self._build_unavailable_routine(city)
        best_win = snapshot.best_outdoor_window or "12:30 PM - 4:00 PM (typical afternoon dispersion)"
        peak_win = snapshot.peak_pollution_window or "Early morning (6-9 AM) & late evening (7-11 PM)"
        is_high = aqi > AQI_POOR_THRESHOLD or (prefs.sensitive_household_members and aqi > AQI_SENSITIVE_THRESHOLD)
        recs = [
            self._build_morning_item(snapshot, aqi, best_win, is_high),
            self._build_afternoon_item(prefs, best_win),
            self._build_evening_item(peak_win, is_high),
        ]
        advice = "Prioritize indoor workouts, masked transit, and afternoon-only ventilation today." if is_high else "Conditions allow moderate outdoor activity with smart midday ventilation and low-emission transit."
        summary = f"Tailored for a {prefs.role.replace('_', ' ')} in {city} under {snapshot.category.category} air quality (est. AQI {aqi}). {advice}"
        return StructuredRoutineAIOutput(summary=summary, aqi_context_note=f"Source: {snapshot.provenance.primary_provider}. Best forecast window: {best_win}; Peak window: {peak_win}.", recommendations=recs)

    def _build_morning_item(self, snapshot: AirQualitySnapshot, aqi: int, best_win: str, is_high: bool) -> RoutineRecommendationItem:
        """Build the Morning block recommendation item.

        Args:
            snapshot: Grounding air quality snapshot.
            aqi: Current Indian NAQI score.
            best_win: Forecasted cleanest outdoor window.
            is_high: Whether pollution exceeds standard or sensitive thresholds.

        Returns:
            ``RoutineRecommendationItem`` for the Morning period.
        """
        city = snapshot.location.name
        window, action = self._build_morning_guidance(city, aqi, best_win, is_high, aqi > AQI_VERY_POOR_THRESHOLD)
        dominant = snapshot.category.dominant_pollutant or "particulate matter"
        wind = snapshot.weather.wind_speed_kmh or "unknown"
        return RoutineRecommendationItem(
            time_block="Morning",
            recommended_window=window,
            what_to_do=action,
            why_it_matters=f"Current estimated AQI in {city} is {aqi} ({snapshot.category.category}), led by {dominant} with wind {wind} km/h.",
            expected_benefit="Reduces inhalation of peak morning smog while aligning activity with calmer dispersion.",
            estimated_environmental_impact="Choosing indoor exercise or non-motorized errands avoids extra cold-start vehicle exhaust.",
            confidence_and_limitations="Moderate-to-High confidence on atmospheric estimates; street traffic spikes can exceed city-wide model values.",
        )

    def _build_afternoon_item(self, prefs: RoutinePreferences, best_win: str) -> RoutineRecommendationItem:
        """Build the Afternoon block recommendation item.

        Args:
            prefs: User commute and lifestyle preferences.
            best_win: Forecasted cleanest outdoor window.

        Returns:
            ``RoutineRecommendationItem`` for the Afternoon period.
        """
        action, impact = self._build_afternoon_guidance(prefs, best_win)
        return RoutineRecommendationItem(
            time_block="Afternoon",
            recommended_window=best_win,
            what_to_do=action,
            why_it_matters="Afternoon solar heating lifts the mixing layer, lowering ground-level particulate concentrations vs dawn/night.",
            expected_benefit="Balances essential mobility and fresh-air exchange with lower pollution exposure.",
            estimated_environmental_impact=impact,
            confidence_and_limitations="Commute CO2e assumes standard urban speeds; forecast windows carry +/- 1-2 hour uncertainty.",
        )

    def _build_evening_item(self, peak_win: str, is_high: bool) -> RoutineRecommendationItem:
        """Build the Evening block recommendation item.

        Args:
            peak_win: Forecasted peak pollution window.
            is_high: Whether pollution exceeds standard or sensitive thresholds.

        Returns:
            ``RoutineRecommendationItem`` for the Evening period.
        """
        return RoutineRecommendationItem(
            time_block="Evening",
            recommended_window=peak_win,
            what_to_do=self._build_evening_guidance(peak_win, is_high),
            why_it_matters="Post-sunset cooling traps evening traffic, cooking smoke, and open biomass burning near ground level.",
            expected_benefit="Protects indoor sleep spaces from evening outdoor infiltration and unnecessary indoor smoke.",
            estimated_environmental_impact="Saving 2 kWh evening electricity + avoiding 1 kg waste burning saves ~2.8 kg CO2e/day.",
            confidence_and_limitations="High confidence for household source control; does not represent measured indoor AQI without a physical monitor.",
        )

    def _estimate_metro_saving(self, prefs: RoutinePreferences) -> Tuple[float, float]:
        """Estimate daily commute distance and CO2e saved by shifting to metro rail.

        Args:
            prefs: User commute mode and duration preferences.

        Returns:
            Tuple of ``(estimated_commute_km, metro_co2e_saving_kg)``.
        """
        commute_km = round(
            max(
                MIN_ESTIMATED_COMMUTE_KM,
                (prefs.commute_duration_minutes / MINUTES_PER_HOUR) * AVG_URBAN_SPEED_KMH,
            ),
            KM_PRECISION,
        )
        factors: Dict[str, float] = EMISSION_FACTORS["commute_kg_co2e_per_km"]
        solo_key = "petrol_car_solo" if prefs.commute_mode == "private_car" else "two_wheeler_petrol"
        saving = round(max(0.0, (factors[solo_key] - factors["metro_rail"]) * commute_km), CO2E_PRECISION)
        return commute_km, saving

    def _build_morning_guidance(self, city: str, aqi: int, best_win: str, is_high_pollution: bool, is_severe: bool) -> Tuple[str, str]:
        """Generate Morning recommended window and action guidance.

        Args:
            city: Target city display name.
            aqi: Current Indian NAQI score.
            best_win: Forecasted cleanest outdoor window.
            is_high_pollution: Whether AQI exceeds standard or sensitive thresholds.
            is_severe: Whether AQI exceeds the Very Poor threshold.

        Returns:
            Tuple of ``(recommended_window, action_text)``.
        """
        if is_severe:
            return "6:00 AM - 10:30 AM (Stay Indoors)", f"Move morning exercise indoors instead of jogging in {city}. Keep doors/windows shut during inversion hours and run kitchen exhaust."
        if is_high_pollution:
            return f"7:00 AM - 10:00 AM (Low-exertion outdoor window: {best_win})", f"Shift vigorous workouts indoors or delay errands toward {best_win}. Wear a snug N95/KN95 mask near arterial roads."
        return "6:30 AM - 9:30 AM", f"Outdoor morning walks or cycling suit {city} today (AQI {aqi}); choose tree-lined lanes away from diesel junctions."

    def _build_afternoon_guidance(self, prefs: RoutinePreferences, best_win: str) -> Tuple[str, str]:
        """Generate Afternoon commute and ventilation action plus CO2e impact text.

        Args:
            prefs: User commute preferences.
            best_win: Forecasted cleanest outdoor window.

        Returns:
            Tuple of ``(action_text, environmental_impact_text)``.
        """
        if prefs.commute_mode in ("private_car", "two_wheeler"):
            commute_km, metro_saving = self._estimate_metro_saving(prefs)
            return (
                f"Shift 2-3 days of your ~{prefs.commute_duration_minutes}-min commute to metro, bus, or carpool; ventilate rooms around {best_win}.",
                f"Switching an ~{commute_km} km trip to metro avoids ~{metro_saving} kg CO2e/day and cuts roadside PM2.5.",
            )
        if prefs.commute_mode == "work_from_home":
            return (
                f"Use the cleaner afternoon window ({best_win}) for a 15-minute cross-ventilation flush and midday errands.",
                "Working from home already avoids ~2-4 kg CO2e/day in typical urban commute emissions.",
            )
        mode_label = prefs.commute_mode.replace("_", " ")
        return (
            f"Continue using {mode_label} for your ~{prefs.commute_duration_minutes}-min commute; use {best_win} for brief ventilation.",
            "Public transit and shared/active modes keep per-passenger emissions 65-100% lower than solo car travel.",
        )

    def _build_evening_guidance(self, peak_win: str, is_high_pollution: bool) -> str:
        """Generate Evening action guidance adapted to pollution severity.

        Args:
            peak_win: Forecasted peak pollution window.
            is_high_pollution: Whether AQI exceeds standard or sensitive thresholds.

        Returns:
            Evening action guidance string.
        """
        if is_high_pollution:
            return (
                f"Wrap up errands before {peak_win}. Close street-facing windows, damp-mop floors, "
                "and avoid agarbatti/mosquito coils indoors."
            )
        return (
            "Enjoy light evening outdoor time away from traffic bottlenecks, switch off idle appliances, "
            "and compost dry organic waste instead of burning."
        )

    def _build_unavailable_routine(self, city: str) -> StructuredRoutineAIOutput:
        """Build a precautionary baseline routine when live air quality is unavailable.

        Args:
            city: Target city display name.

        Returns:
            ``StructuredRoutineAIOutput`` relying on general urban dispersion patterns.
        """
        items = [
            self._unavailable_morning_item(),
            self._unavailable_afternoon_item(),
            self._unavailable_evening_item(),
        ]
        return StructuredRoutineAIOutput(
            summary=f"Live air-quality data for {city} is unavailable, so this baseline emphasizes low-emission commuting and indoor care.",
            aqi_context_note="No live AQI values were retrieved; timing windows use general Indian urban dispersion patterns.",
            recommendations=items,
        )

    def _unavailable_morning_item(self) -> RoutineRecommendationItem:
        """Create precautionary Morning guidance when live AQI is missing.

        Returns:
            Generic Morning ``RoutineRecommendationItem``.
        """
        return RoutineRecommendationItem(
            time_block="Morning",
            recommended_window="Mid-morning after sunrise haze lifts",
            what_to_do="Prefer indoor stretching early morning and run kitchen exhaust while cooking breakfast.",
            why_it_matters="Cool morning air frequently traps overnight traffic and cooking emissions near ground level.",
            expected_benefit="Reduces peak morning particulate exposure while supporting household air comfort.",
            estimated_environmental_impact="Prevents unnecessary indoor pollutant buildup.",
            confidence_and_limitations="General pattern only (Low specificity because live city AQI is unavailable).",
        )

    def _unavailable_afternoon_item(self) -> RoutineRecommendationItem:
        """Create precautionary Afternoon guidance when live AQI is missing.

        Returns:
            Generic Afternoon ``RoutineRecommendationItem``.
        """
        return RoutineRecommendationItem(
            time_block="Afternoon",
            recommended_window="12:30 PM - 3:30 PM",
            what_to_do="Choose metro, bus, or carpool where practical, and ventilate living rooms briefly if air appears clear.",
            why_it_matters="Daytime solar warming increases boundary-layer mixing, diluting surface-level smog.",
            expected_benefit="Combines cleaner ventilation timing with lower per-person transport emissions.",
            estimated_environmental_impact="Shifting a 15 km solo car trip to metro saves ~2.4 kg CO2e per active commute day.",
            confidence_and_limitations="Moderate confidence for commute emissions; outdoor timing unverified without live feed.",
        )

    def _unavailable_evening_item(self) -> RoutineRecommendationItem:
        """Create precautionary Evening guidance when live AQI is missing.

        Returns:
            Generic Evening ``RoutineRecommendationItem``.
        """
        return RoutineRecommendationItem(
            time_block="Evening",
            recommended_window="After 7:00 PM",
            what_to_do="Damp-mop instead of dry sweeping, avoid burning dry leaves/waste, and switch off idle appliances.",
            why_it_matters="Evening cooling concentrates smoke from traffic and open burning near ground level.",
            expected_benefit="Prevents indoor dust resuspension and eliminates hyper-local evening smoke.",
            estimated_environmental_impact="Diverting 2 kg dry waste from burning avoids ~2.9 kg CO2e and local PM2.5.",
            confidence_and_limitations="High confidence for household source control; outdoor conditions unmeasured.",
        )
