"""Module E: HawaSaathi Conversational AI Assistant with grounded fallback."""

from typing import Optional
from app.core.config import Settings, get_settings
from app.core.security import sanitize_text
from app.models.air_quality import AirQualitySnapshot
from app.models.chat import (
    ChatRequest,
    ChatResponse,
    RecommendationCard,
    StructuredChatAIOutput,
)
from app.services.gemini_service import GeminiService


CHAT_SYSTEM_PROMPT = """You are HawaSaathi, a friendly, evidence-grounded AI air quality and sustainability companion for Indian households.
Strict Guidelines:
1. Stay focused on air quality, urban pollution, indoor air hygiene, winter smog physics, commuting, energy efficiency, and sustainable daily habits. If asked unrelated questions (e.g., coding, politics, medical diagnosis), politely steer back to air quality & sustainability.
2. NEVER fabricate AQI numbers, pollutant readings, or weather figures. Only cite the exact numbers provided in the Context block. If live data is unavailable, state that clearly.
3. NEVER give unsupported medical claims or diagnose/prescribe for illnesses. Offer practical exposure-reduction steps and recommend consulting a doctor for health symptoms.
4. Clearly communicate uncertainty (model-based estimates vs ground stations, forecast variance).
5. Return valid JSON matching the schema with a concise reply, 1-3 structured recommendation cards, an uncertainty_note, and 2-3 follow-up questions."""


class ChatAssistantService:
    """Handles contextual AI chat grounded in live city air quality and user lifestyle."""

    def __init__(
        self,
        gemini_service: Optional[GeminiService] = None,
        settings: Optional[Settings] = None,
    ) -> None:
        self.settings = settings or get_settings()
        self.gemini = gemini_service or GeminiService(self.settings)

    async def reply(
        self,
        req: ChatRequest,
        snapshot: AirQualitySnapshot,
    ) -> ChatResponse:
        """Generate a grounded conversational response via Gemini or deterministic fallback."""
        clean_msg = sanitize_text(req.message, 1200)
        ai_result = await self._try_gemini_chat(clean_msg, req, snapshot)

        if ai_result is not None:
            return ChatResponse(
                reply=ai_result.reply,
                cards=ai_result.cards,
                uncertainty_note=ai_result.uncertainty_note,
                suggested_follow_ups=ai_result.suggested_follow_ups,
                generation_mode="gemini_ai",
                model_name=self.settings.gemini_model,
                context_city=snapshot.location.name,
                context_indian_aqi=snapshot.indian_aqi,
                context_data_source=snapshot.provenance.source_type,
            )

        fallback = self._rule_based_chat(clean_msg, snapshot)
        return ChatResponse(
            reply=fallback.reply,
            cards=fallback.cards,
            uncertainty_note=fallback.uncertainty_note,
            suggested_follow_ups=fallback.suggested_follow_ups,
            generation_mode="rule_based_fallback",
            model_name=None,
            context_city=snapshot.location.name,
            context_indian_aqi=snapshot.indian_aqi,
            context_data_source=snapshot.provenance.source_type,
        )

    async def _try_gemini_chat(
        self,
        clean_msg: str,
        req: ChatRequest,
        snapshot: AirQualitySnapshot,
    ) -> Optional[StructuredChatAIOutput]:
        if not self.gemini.is_available:
            return None

        history_lines = [
            f"{turn.role.upper()}: {sanitize_text(turn.content, 400)}"
            for turn in req.history[-6:]
        ]
        prefs_text = (
            f"Role={req.preferences.role}, Commute={req.preferences.commute_mode} ({req.preferences.commute_duration_minutes}m), "
            f"Sensitive members={req.preferences.sensitive_household_members}"
            if req.preferences
            else "Not specified"
        )

        context_block = f"""
LIVE CONTEXT:
- City: {snapshot.location.name} ({snapshot.location.state or snapshot.location.country})
- Status: {snapshot.status} | Data Source: {snapshot.provenance.primary_provider} (type={snapshot.provenance.source_type})
- Indian AQI: {snapshot.indian_aqi} ({snapshot.category.category}), Dominant: {snapshot.category.dominant_pollutant}
- Pollutants: PM2.5={snapshot.pollutants.pm2_5} ug/m3, PM10={snapshot.pollutants.pm10} ug/m3, NO2={snapshot.pollutants.no2} ug/m3, O3={snapshot.pollutants.o3} ug/m3, CO={snapshot.pollutants.co} mg/m3
- Weather: Temp={snapshot.weather.temperature_c} C, Humidity={snapshot.weather.humidity_pct}%, Wind={snapshot.weather.wind_speed_kmh} km/h
- Best Forecast Window: {snapshot.best_outdoor_window}
- Peak Forecast Window: {snapshot.peak_pollution_window}
- User Preferences: {prefs_text}

RECENT HISTORY:
{chr(10).join(history_lines) if history_lines else "None"}

USER QUESTION:
{clean_msg}
"""
        return await self.gemini.generate_structured(
            system_instruction=CHAT_SYSTEM_PROMPT,
            prompt=context_block,
            response_schema=StructuredChatAIOutput,
        )

    def _rule_based_chat(
        self,
        message: str,
        snapshot: AirQualitySnapshot,
    ) -> StructuredChatAIOutput:
        """Deterministic, topic-aware fallback using real snapshot values."""
        q = message.lower()
        city = snapshot.location.name
        aqi = snapshot.indian_aqi
        cat = snapshot.category.category
        pm25 = snapshot.pollutants.pm2_5
        best_win = snapshot.best_outdoor_window or "midday (12 PM - 4 PM)"

        uncertainty = (
            "Generated by HawaSaathi's rule-based fallback engine (Gemini AI unavailable or unconfigured). "
            + snapshot.provenance.limitations_note
            + " This guidance is informational and not medical advice."
        )

        # 1. PM2.5 explanation
        if "pm2.5" in q or "pm 2.5" in q or "particulate" in q:
            pm_note = f" Currently in {city}, PM2.5 is estimated at {pm25} ug/m3." if pm25 is not None else ""
            return StructuredChatAIOutput(
                reply=(
                    "PM2.5 refers to airborne particulate matter 2.5 micrometers or smaller in diameter—roughly 30 times finer "
                    "than a human hair. Because these particles are so small, they stay suspended longer and can travel deep into airways."
                    + pm_note
                ),
                cards=[
                    RecommendationCard(
                        title="Practical Steps When PM2.5 Is Elevated",
                        action_steps=[
                            "Check India's 24-hr NAAQS reference benchmark (60 ug/m3) vs current city readings.",
                            "Wear a well-fitted N95/KN95 mask during roadside travel when levels exceed 90 ug/m3.",
                            "Damp-mop floors indoors and keep cooking exhaust fans running.",
                        ],
                        rationale="Reducing both outdoor roadside inhalation and indoor combustion aerosols cuts total daily PM2.5 exposure.",
                        confidence="High",
                    )
                ],
                uncertainty_note=uncertainty,
                suggested_follow_ups=[
                    f"Is it a good time to go outside in {city}?",
                    "How can I improve my indoor air quality?",
                    "Why is winter pollution worse?",
                ],
            )

        # 2. Why winter pollution is worse
        if "winter" in q and ("worse" in q or "why" in q or "smog" in q or "family" in q):
            return StructuredChatAIOutput(
                reply=(
                    "Winter air pollution intensifies across North and Central Indian cities due to thermal inversions, calm winds, "
                    "and higher humidity. Cold air sits near the ground beneath a warmer layer above, acting like a lid that traps "
                    "vehicle exhaust, road dust, construction particulates, and regional biomass/crop-residue smoke."
                ),
                cards=[
                    RecommendationCard(
                        title="Family Winter Smog Action Checklist",
                        action_steps=[
                            f"Schedule outdoor walks/errands during {best_win} instead of foggy dawn or late evening.",
                            "Keep kitchen exhaust running and avoid indoor agarbatti/mosquito coils in closed rooms.",
                            "Switch short solo vehicle trips to metro, bus, or carpool to reduce cold-start exhaust.",
                        ],
                        rationale="Aligning outdoor exposure with afternoon atmospheric mixing reduces inhalation of trapped morning/night smog.",
                        confidence="High",
                    )
                ],
                uncertainty_note=uncertainty,
                suggested_follow_ups=[
                    f"Is it a good time to go outside in {city}?",
                    "How can I reduce pollution from my daily commute?",
                    "What does PM2.5 mean?",
                ],
            )

        # 3. Indoor air quality
        if "indoor" in q or "home" in q or "room" in q or "purifier" in q or "ventilation" in q:
            return StructuredChatAIOutput(
                reply=(
                    f"Improving indoor air quality starts with reducing indoor smoke sources first, then timing window ventilation "
                    f"against {city}'s outdoor levels"
                    + (f" (currently estimated AQI {aqi}, {cat})." if aqi is not None else ".")
                ),
                cards=[
                    RecommendationCard(
                        title="High-Impact Indoor Air Upgrades",
                        action_steps=[
                            "Run kitchen chimney/exhaust during cooking and avoid smoking or mosquito coils indoors.",
                            "Damp-mop surfaces instead of dry brooming so settled dust isn't kicked back up.",
                            f"Ventilate briefly (15 min) during {best_win} when outdoor haze is lower; seal drafts during severe peaks.",
                        ],
                        rationale="Source control + timed cross-ventilation meaningfully lowers indoor particle spikes even without sensors.",
                        confidence="High",
                    )
                ],
                uncertainty_note=uncertainty,
                suggested_follow_ups=[
                    "What changes should my family make during winter smog?",
                    "What does PM2.5 mean?",
                ],
            )

        # 4. Commute & sustainable alternatives
        if "commute" in q or "car" in q or "metro" in q or "alternative" in q or "emission" in q or "reduce" in q:
            return StructuredChatAIOutput(
                reply=(
                    "Daily transport and household energy/waste choices are where families have the largest direct emission savings. "
                    "Shifting a 20 km round-trip solo petrol car commute to metro rail cuts commute CO2e by roughly 85% per passenger-km "
                    "while eliminating tailpipe NO2 and particulate emissions."
                ),
                cards=[
                    RecommendationCard(
                        title="Lower-Emission Daily Alternatives",
                        action_steps=[
                            "Shift 2-3 commute days per week to metro, city bus, or a 2-3 person office carpool.",
                            "Replace short (<2 km) vehicle errands with walking or cycling during cleaner midday hours.",
                            "Never burn dry leaves or household trash; compost or segregate for municipal collection.",
                        ],
                        rationale="Combines lower per-passenger CO2e with immediate reductions in local roadside exhaust and smoke.",
                        confidence="High",
                    )
                ],
                uncertainty_note=uncertainty,
                suggested_follow_ups=[
                    f"Is it a good time to go outside in {city}?",
                    "How can I improve my indoor air quality?",
                ],
            )

        # 5. Outside timing / current city conditions
        if "outside" in q or "walk" in q or "jog" in q or "run" in q or "aqi" in q or "today" in q or "now" in q:
            if aqi is None or snapshot.status == "unavailable":
                return StructuredChatAIOutput(
                    reply=(
                        f"Live air-quality data for {city} is currently unavailable, so I cannot confirm whether right now is "
                        "a clean window to go outside. Please retry live data fetch or inspect local CPCB advisories before strenuous outdoor exercise."
                    ),
                    cards=[
                        RecommendationCard(
                            title="Precautionary Outdoor Timing",
                            action_steps=[
                                "Prefer mid-afternoon (12:30 PM - 4:00 PM) over early morning or late night in winter months.",
                                "Avoid busy arterial roads when visibility is hazy.",
                            ],
                            rationale="Daytime thermal mixing typically improves dispersion compared to early-morning inversions.",
                            confidence="Limited",
                        )
                    ],
                    uncertainty_note=uncertainty,
                    suggested_follow_ups=[
                        "Why is winter pollution worse?",
                        "How can I improve my indoor air quality?",
                    ],
                )

            if aqi <= 100:
                verdict = f"Yes — {city}'s current estimated Indian AQI is {aqi} ({cat}), which is generally suitable for normal outdoor activities."
            elif aqi <= 200:
                verdict = (
                    f"{city}'s estimated Indian AQI is {aqi} ({cat}). Moderate outdoor activity is reasonable, "
                    f"though sensitive individuals may prefer lighter exertion or waiting for {best_win}."
                )
            else:
                verdict = (
                    f"Consider limiting prolonged outdoor exertion right now — {city}'s estimated Indian AQI is {aqi} ({cat}, "
                    f"PM2.5 ~{pm25} ug/m3). If you need to step out, aim for {best_win} and wear an N95/KN95 mask near traffic."
                )

            return StructuredChatAIOutput(
                reply=verdict,
                cards=[
                    RecommendationCard(
                        title=f"Today's Outdoor Guidance for {city}",
                        action_steps=[
                            f"Best forecast window: {best_win}.",
                            "Choose parks or low-traffic lanes over main highway junctions.",
                            "Shift intense cardio indoors whenever AQI rises above 200.",
                        ],
                        rationale=f"Grounded in current estimated Indian AQI ({aqi}) and 24-hour Open-Meteo pollutant forecast.",
                        confidence="Moderate",
                    )
                ],
                uncertainty_note=uncertainty,
                suggested_follow_ups=[
                    "How can I improve my indoor air quality?",
                    "How can I reduce pollution from my daily commute?",
                    "What changes should my family make during winter smog?",
                ],
            )

        # 6. General / off-topic polite guidance
        return StructuredChatAIOutput(
            reply=(
                f"I am HawaSaathi, focused on air quality, winter smog readiness, indoor air hygiene, and sustainable daily choices. "
                + (
                    f"For {city}, the latest estimated Indian AQI is {aqi} ({cat}). "
                    if aqi is not None
                    else f"Live data for {city} is currently unavailable. "
                )
                + "Ask me about outdoor timing, indoor air improvements, PM2.5, winter smog, or lower-emission commuting."
            ),
            cards=[
                RecommendationCard(
                    title="Topics I Can Help With",
                    action_steps=[
                        f"Check whether it's a good time to go outside in {city}.",
                        "Plan low-smoke cooking, ventilation, and dust control at home.",
                        "Compare CO2e savings across metro, carpool, and waste habits.",
                    ],
                    rationale="Focused environmental guidance keeps recommendations accurate and actionable.",
                    confidence="High",
                )
            ],
            uncertainty_note=uncertainty,
            suggested_follow_ups=[
                f"Is it a good time to go outside in {city}?",
                "How can I improve my indoor air quality?",
                "Why is winter pollution worse?",
            ],
        )

