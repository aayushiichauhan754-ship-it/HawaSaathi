"""Module B: AI Personalized Daily Routine Planner with AQI-adaptive rule-based fallback."""

from typing import Optional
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
    """Generates adaptive Morning, Afternoon, and Evening action plans."""

    def __init__(
        self,
        gemini_service: Optional[GeminiService] = None,
        settings: Optional[Settings] = None,
    ) -> None:
        self.settings = settings or get_settings()
        self.gemini = gemini_service or GeminiService(self.settings)

    async def build_routine(
        self,
        snapshot: AirQualitySnapshot,
        preferences: RoutinePreferences,
    ) -> RoutinePlanResponse:
        """Generate an adaptive routine via Gemini AI, falling back to deterministic rules."""
        clean_household = sanitize_text(preferences.household_routine, 300)
        clean_prefs = preferences.model_copy(update={"household_routine": clean_household})

        ai_output = await self._try_gemini_routine(snapshot, clean_prefs)
        if ai_output is not None:
            return RoutinePlanResponse(
                city_name=snapshot.location.name,
                indian_aqi=snapshot.indian_aqi,
                aqi_category=snapshot.category.category,
                data_source_type=snapshot.provenance.source_type,
                generation_mode="gemini_ai",
                model_name=self.settings.gemini_model,
                summary=ai_output.summary,
                aqi_context_note=ai_output.aqi_context_note,
                recommendations=ai_output.recommendations,
                disclaimer=DISCLAIMER_TEXT,
            )

        fallback = self._build_rule_based_routine(snapshot, clean_prefs)
        return RoutinePlanResponse(
            city_name=snapshot.location.name,
            indian_aqi=snapshot.indian_aqi,
            aqi_category=snapshot.category.category,
            data_source_type=snapshot.provenance.source_type,
            generation_mode="rule_based_fallback",
            model_name=None,
            summary=fallback.summary,
            aqi_context_note=fallback.aqi_context_note,
            recommendations=fallback.recommendations,
            disclaimer=DISCLAIMER_TEXT,
        )

    async def _try_gemini_routine(
        self,
        snapshot: AirQualitySnapshot,
        prefs: RoutinePreferences,
    ) -> Optional[StructuredRoutineAIOutput]:
        if not self.gemini.is_available or snapshot.status == "unavailable":
            return None

        forecast_preview = [
            f"{pt.time.split('T')[-1][:5]}: AQI={pt.indian_aqi}, PM2.5={pt.pm2_5}, Wind={pt.wind_speed_kmh}km/h"
            for pt in snapshot.hourly_forecast[:16]
        ]

        prompt = f"""
Location: {snapshot.location.name} ({snapshot.location.state or snapshot.location.country})
Data Source: {snapshot.provenance.primary_provider} (source_type={snapshot.provenance.source_type})
Current Indian AQI: {snapshot.indian_aqi} ({snapshot.category.category})
Dominant Pollutant: {snapshot.category.dominant_pollutant}
Pollutants: PM2.5={snapshot.pollutants.pm2_5} ug/m3, PM10={snapshot.pollutants.pm10} ug/m3, NO2={snapshot.pollutants.no2} ug/m3, O3={snapshot.pollutants.o3} ug/m3, CO={snapshot.pollutants.co} mg/m3
Weather: Temp={snapshot.weather.temperature_c} C, Humidity={snapshot.weather.humidity_pct}%, Wind={snapshot.weather.wind_speed_kmh} km/h
Best Forecast Window: {snapshot.best_outdoor_window}
Peak Forecast Window: {snapshot.peak_pollution_window}
Hourly Forecast Snippet: {" | ".join(forecast_preview)}

User Profile:
- Role: {prefs.role}
- Commute Mode: {prefs.commute_mode}
- Daily Commute Duration: {prefs.commute_duration_minutes} minutes
- Activity Preference: {prefs.activity_preference}
- Household Routine: {prefs.household_routine}
- Sensitive Household Members Present: {prefs.sensitive_household_members}

Generate 3 to 4 practical recommendations spanning Morning, Afternoon, and Evening.
Each recommendation must clearly explain what_to_do, why_it_matters, expected_benefit, estimated_environmental_impact, and confidence_and_limitations.
"""
        return await self.gemini.generate_structured(
            system_instruction=ROUTINE_SYSTEM_PROMPT,
            prompt=prompt,
            response_schema=StructuredRoutineAIOutput,
        )

    def _build_rule_based_routine(
        self,
        snapshot: AirQualitySnapshot,
        prefs: RoutinePreferences,
    ) -> StructuredRoutineAIOutput:
        aqi = snapshot.indian_aqi
        city = snapshot.location.name
        best_win = snapshot.best_outdoor_window or "12:30 PM - 4:00 PM (typical afternoon dispersion)"
        peak_win = snapshot.peak_pollution_window or "Early morning (6-9 AM) & late evening (7-11 PM)"

        # Handle unavailable data honestly
        if aqi is None or snapshot.status == "unavailable":
            return StructuredRoutineAIOutput(
                summary=(
                    f"Live air-quality data for {city} is currently unavailable, so this baseline routine emphasizes "
                    "low-emission commuting and cautious indoor habits until live readings return."
                ),
                aqi_context_note="No live AQI values were retrieved; timing windows use general Indian urban dispersion patterns.",
                recommendations=[
                    RoutineRecommendationItem(
                        time_block="Morning",
                        recommended_window="Mid-morning after sunrise haze lifts",
                        what_to_do="Prefer indoor stretching or light household chores early morning, and run kitchen exhaust while cooking breakfast.",
                        why_it_matters="Cool morning air in Indian cities frequently traps overnight traffic and cooking emissions near ground level.",
                        expected_benefit="Reduces peak morning particulate exposure while supporting household air comfort.",
                        estimated_environmental_impact="No direct emission metric; prevents unnecessary indoor pollutant buildup.",
                        confidence_and_limitations="General pattern only (Low specificity because live city AQI is unavailable).",
                    ),
                    RoutineRecommendationItem(
                        time_block="Afternoon",
                        recommended_window="12:30 PM - 3:30 PM",
                        what_to_do="Choose metro, bus, or carpool where practical, and ventilate living rooms briefly if outdoor air appears clear.",
                        why_it_matters="Daytime solar warming typically increases boundary-layer mixing, diluting surface-level smog.",
                        expected_benefit="Combines cleaner ventilation timing with lower per-person transport emissions.",
                        estimated_environmental_impact="Shifting a 15 km solo car trip to metro saves ~2.4 kg CO2e per active commute day.",
                        confidence_and_limitations="Moderate confidence for commute emissions; outdoor timing unverified without live feed.",
                    ),
                    RoutineRecommendationItem(
                        time_block="Evening",
                        recommended_window="After 7:00 PM",
                        what_to_do="Use damp mopping instead of dry sweeping, avoid burning dry leaves/waste, and switch off idle appliances.",
                        why_it_matters="Evening cooling concentrates smoke from traffic and open burning near ground level.",
                        expected_benefit="Keeps indoor settled dust from resuspending and eliminates hyper-local evening smoke.",
                        estimated_environmental_impact="Diverting 2 kg of dry waste from burning avoids ~2.9 kg CO2e and local PM2.5.",
                        confidence_and_limitations="High confidence for household source control; outdoor conditions unmeasured.",
                    ),
                ],
            )

        is_high_pollution = aqi > 200 or (prefs.sensitive_household_members and aqi > 150)
        is_severe = aqi > 300

        # Estimate commute CO2e savings if switching from solo car/2W to metro
        commute_km_est = round(max(4.0, (prefs.commute_duration_minutes / 60.0) * 22.0), 1)
        factors = EMISSION_FACTORS["commute_kg_co2e_per_km"]
        solo_factor = factors["petrol_car_solo"] if prefs.commute_mode == "private_car" else factors["two_wheeler_petrol"]
        metro_saving = round(max(0.0, (solo_factor - factors["metro_rail"]) * commute_km_est), 2)

        # Morning block adapts to AQI + role + outdoor preference
        if is_severe:
            morning_action = (
                f"Move morning exercise indoors (yoga, stretching, or indoor stair walk) instead of outdoor jogging in {city}. "
                "Keep exterior doors/windows shut during early morning inversion hours and run your kitchen exhaust during breakfast prep."
            )
            morning_window = "6:00 AM - 10:30 AM (Stay Indoors)"
        elif is_high_pollution:
            morning_action = (
                f"Shift vigorous outdoor workouts indoors or delay gentle outdoor errands toward {best_win}. "
                "If commuting as an outdoor worker or two-wheeler rider, wear a snug N95/KN95 mask along arterial roads."
            )
            morning_window = f"7:00 AM - 10:00 AM (Low-exertion outdoor window: {best_win})"
        else:
            morning_action = (
                f"Outdoor morning walks or cycling are suitable today in {city} (Indian AQI {aqi}); "
                "prefer tree-lined neighborhood lanes away from heavy diesel junctions and ventilate rooms for 15-20 minutes."
            )
            morning_window = "6:30 AM - 9:30 AM"

        # Afternoon block adapts to commute mode & best window
        if prefs.commute_mode in ("private_car", "two_wheeler"):
            commute_action = (
                f"For your ~{prefs.commute_duration_minutes}-min commute, consider shifting at least 2-3 days this week to metro, city bus, or a 2-3 person carpool, "
                f"and open household windows briefly around {best_win} when dispersion peaks."
            )
            commute_impact = (
                f"Switching an estimated ~{commute_km_est} km trip to metro avoids ~{metro_saving} kg CO2e/day "
                "while cutting roadside NO2 and PM2.5."
            )
        elif prefs.commute_mode == "work_from_home":
            commute_action = (
                f"Use the cleaner afternoon window ({best_win}) for a 15-minute cross-ventilation flush of your workspace "
                "and handle outdoor errands during midday rather than dusk."
            )
            commute_impact = "Working from home already avoids ~2-4 kg CO2e/day in typical urban commute emissions."
        else:
            commute_action = (
                f"Continue using {prefs.commute_mode.replace('_', ' ')} for your ~{prefs.commute_duration_minutes}-min commute; "
                f"use {best_win} for brief household cross-ventilation and midday errands."
            )
            commute_impact = "Public transit and shared/active modes keep per-passenger emissions 65-100% lower than solo car travel."

        # Evening block adapts to forecast peak & household habits
        if is_high_pollution:
            evening_action = (
                f"Wrap up outdoor errands before {peak_win}. Close street-facing windows, damp-mop floors instead of dry sweeping, "
                "avoid agarbatti/mosquito coils in closed rooms, and run energy-efficient appliances off peak."
            )
        else:
            evening_action = (
                "Enjoy light evening outdoor time away from traffic bottlenecks, switch off idle geysers/standby electronics, "
                "and segregate dry organic waste for composting instead of burning."
            )

        recs = [
            RoutineRecommendationItem(
                time_block="Morning",
                recommended_window=morning_window,
                what_to_do=morning_action,
                why_it_matters=(
                    f"Current estimated Indian AQI in {city} is {aqi} ({snapshot.category.category}), "
                    f"driven primarily by {snapshot.category.dominant_pollutant or 'particulate matter'} with wind at "
                    f"{snapshot.weather.wind_speed_kmh or 'unknown'} km/h."
                ),
                expected_benefit="Reduces unnecessary inhalation of peak morning smog while aligning activity with calmer dispersion.",
                estimated_environmental_impact="Choosing indoor exercise or non-motorized errands avoids extra morning cold-start vehicle exhaust.",
                confidence_and_limitations=(
                    "Moderate-to-High confidence based on Open-Meteo atmospheric estimates; hyper-local street traffic spikes can exceed city-wide model values."
                ),
            ),
            RoutineRecommendationItem(
                time_block="Afternoon",
                recommended_window=best_win,
                what_to_do=commute_action,
                why_it_matters=(
                    "Afternoon solar heating typically lifts the atmospheric mixing layer, lowering ground-level particulate concentrations compared to dawn and night."
                ),
                expected_benefit="Balances essential mobility and fresh-air indoor exchange with lower pollution exposure.",
                estimated_environmental_impact=commute_impact,
                confidence_and_limitations=(
                    "Commute CO2e estimates assume standard Indian urban speed and emission factors; forecast hourly windows carry +/- 1-2 hour meteorological uncertainty."
                ),
            ),
            RoutineRecommendationItem(
                time_block="Evening",
                recommended_window=peak_win,
                what_to_do=evening_action,
                why_it_matters=(
                    "Post-sunset temperature drops trap evening traffic, cooking smoke, and open biomass burning close to breathing height."
                ),
                expected_benefit="Protects indoor sleep spaces from evening outdoor infiltration and unnecessary indoor smoke.",
                estimated_environmental_impact="Saving 2 kWh of evening household electricity + avoiding 1 kg waste burning saves ~2.8 kg CO2e/day.",
                confidence_and_limitations=(
                    "High confidence for household emission & dust reduction; does not represent measured indoor AQI without a physical indoor monitor."
                ),
            ),
        ]

        summary = (
            f"Tailored for a {prefs.role.replace('_', ' ')} in {city} under {snapshot.category.category} air quality "
            f"(est. Indian AQI {aqi}). "
            + (
                "Prioritize indoor workouts, masked transit, and afternoon-only ventilation today."
                if is_high_pollution
                else "Conditions allow moderate outdoor activity with smart midday ventilation and low-emission transit."
            )
        )
        aqi_note = (
            f"Source: {snapshot.provenance.primary_provider}. "
            f"Best forecast window: {best_win}; Peak window: {peak_win}."
        )

        return StructuredRoutineAIOutput(
            summary=summary,
            aqi_context_note=aqi_note,
            recommendations=recs,
        )

