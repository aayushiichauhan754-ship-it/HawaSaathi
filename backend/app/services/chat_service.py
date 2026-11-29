"""Module E: HawaSaathi Conversational AI Assistant with grounded fallback."""

import logging
from typing import List, Literal, Optional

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

logger = logging.getLogger(__name__)

MAX_MESSAGE_LENGTH = 2000
MAX_HISTORY_TURNS = 6
MAX_HISTORY_TURN_LENGTH = 2000
AQI_SATISFACTORY_MAX = 100
AQI_MODERATE_MAX = 200
AQI_OUTDOOR_CARDIO_MAX = 200
PM25_NAAQS_24H = 60
PM25_MASK_THRESHOLD = 90

ConfidenceLevel = Literal["High", "Moderate", "Limited"]

CHAT_SYSTEM_PROMPT = """You are HawaSaathi, a friendly, evidence-grounded AI air quality and sustainability companion for Indian households.
Strict Guidelines:
1. Stay focused on air quality, urban pollution, indoor air hygiene, winter smog physics, commuting, energy efficiency, and sustainable daily habits. If asked unrelated questions (e.g., coding, politics, medical diagnosis), politely steer back to air quality & sustainability.
2. NEVER fabricate AQI numbers, pollutant readings, or weather figures. Only cite the exact numbers provided in the Context block. If live data is unavailable, state that clearly.
3. NEVER give unsupported medical claims or diagnose/prescribe for illnesses. Offer practical exposure-reduction steps and recommend consulting a doctor for health symptoms.
4. Clearly communicate uncertainty (model-based estimates vs ground stations, forecast variance).
5. Return valid JSON matching the schema with a concise reply, 1-3 structured recommendation cards, an uncertainty_note, and 2-3 follow-up questions."""


class ChatAssistantService:
    """Handles contextual AI chat grounded in live city air quality and user lifestyle.

    Attributes:
        settings: Application configuration.
        gemini: Structured Gemini generation client.
    """

    def __init__(
        self,
        gemini_service: Optional[GeminiService] = None,
        settings: Optional[Settings] = None,
    ) -> None:
        """Initialize the chat assistant service.

        Args:
            gemini_service: Optional custom ``GeminiService`` instance.
            settings: Optional custom ``Settings`` instance.
        """
        self.settings = settings or get_settings()
        self.gemini = gemini_service or GeminiService(self.settings)

    async def reply(self, req: ChatRequest, snapshot: AirQualitySnapshot) -> ChatResponse:
        """Generate a grounded conversational response via Gemini or fallback rules.

        Args:
            req: Validated conversational request payload.
            snapshot: Current air quality and weather snapshot for the target city.

        Returns:
            ``ChatResponse`` containing reply, recommendation cards, and provenance.
        """
        clean_msg = sanitize_text(req.message, MAX_MESSAGE_LENGTH, strip_html_tags=True)
        ai_result = await self._try_gemini_chat(clean_msg, req, snapshot)
        if ai_result is not None:
            return self._format_chat_response(ai_result, snapshot, "gemini_ai", self.settings.gemini_model)

        logger.info("Using rule-based fallback chat for city %s", snapshot.location.name)
        fallback = self._rule_based_chat(clean_msg, snapshot)
        return self._format_chat_response(fallback, snapshot, "rule_based_fallback", None)

    def _format_chat_response(
        self,
        output: StructuredChatAIOutput,
        snapshot: AirQualitySnapshot,
        generation_mode: Literal["gemini_ai", "rule_based_fallback"],
        model_name: Optional[str],
    ) -> ChatResponse:
        """Package a ``StructuredChatAIOutput`` into the public ``ChatResponse`` schema.

        Args:
            output: Structured conversational output.
            snapshot: Grounding air quality snapshot.
            generation_mode: Engine that produced the output.
            model_name: Model name if generated via Gemini, else ``None``.

        Returns:
            Complete ``ChatResponse`` object.
        """
        return ChatResponse(
            reply=output.reply,
            cards=output.cards,
            uncertainty_note=output.uncertainty_note,
            suggested_follow_ups=output.suggested_follow_ups,
            generation_mode=generation_mode,
            model_name=model_name,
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
        """Attempt structured Gemini generation if configured.

        Args:
            clean_msg: Sanitized user question.
            req: Original chat request containing preferences and history.
            snapshot: Grounding air quality snapshot.

        Returns:
            ``StructuredChatAIOutput`` if Gemini succeeds, otherwise ``None``.
        """
        if not self.gemini.is_available:
            return None
        context_block = self._build_chat_prompt(clean_msg, req, snapshot)
        return await self.gemini.generate_structured(
            system_instruction=CHAT_SYSTEM_PROMPT,
            prompt=context_block,
            response_schema=StructuredChatAIOutput,
        )

    def _format_chat_context(self, req: ChatRequest, snapshot: AirQualitySnapshot) -> str:
        """Format live environmental context and preferences block for Gemini prompts.

        Args:
            req: Original chat request containing user preferences.
            snapshot: Grounding air quality snapshot.

        Returns:
            Structured text summary of pollutants, weather, and preferences.
        """
        loc, p, w = snapshot.location, snapshot.pollutants, snapshot.weather
        prefs_text = (
            f"Role={req.preferences.role}, Commute={req.preferences.commute_mode} "
            f"({req.preferences.commute_duration_minutes}m), Sensitive={req.preferences.sensitive_household_members}"
            if req.preferences
            else "Not specified"
        )
        return (
            f"City: {loc.name} ({loc.state or loc.country}) | Status: {snapshot.status}\n"
            f"Source: {snapshot.provenance.primary_provider} ({snapshot.provenance.source_type})\n"
            f"Indian AQI: {snapshot.indian_aqi} ({snapshot.category.category}), Dominant: {snapshot.category.dominant_pollutant}\n"
            f"Pollutants: PM2.5={p.pm2_5}, PM10={p.pm10}, NO2={p.no2}, O3={p.o3}, CO={p.co}\n"
            f"Weather: Temp={w.temperature_c}C, Humidity={w.humidity_pct}%, Wind={w.wind_speed_kmh}km/h\n"
            f"Windows: Best={snapshot.best_outdoor_window}, Peak={snapshot.peak_pollution_window}\n"
            f"User Preferences: {prefs_text}"
        )

    def _build_chat_prompt(
        self,
        clean_msg: str,
        req: ChatRequest,
        snapshot: AirQualitySnapshot,
    ) -> str:
        """Assemble the grounded live context and history prompt for Gemini.

        Args:
            clean_msg: Sanitized user question.
            req: Original chat request with optional preferences and history.
            snapshot: Grounding air quality snapshot.

        Returns:
            Formatted prompt string for Gemini.
        """
        history_lines = [
            f"{turn.role.upper()}: {sanitize_text(turn.content, MAX_HISTORY_TURN_LENGTH, strip_html_tags=True)}"
            for turn in req.history[-MAX_HISTORY_TURNS:]
        ]
        context = self._format_chat_context(req, snapshot)
        history_text = "\n".join(history_lines) if history_lines else "None"
        return f"\nLIVE CONTEXT:\n{context}\n\nRECENT HISTORY:\n{history_text}\n\nUSER QUESTION:\n{clean_msg}\n"

    def _rule_based_chat(self, message: str, snapshot: AirQualitySnapshot) -> StructuredChatAIOutput:
        """Route user questions to deterministic, snapshot-grounded fallback handlers.

        Args:
            message: Sanitized user question text.
            snapshot: Grounding air quality snapshot.

        Returns:
            ``StructuredChatAIOutput`` tailored to the detected topic.
        """
        q = message.lower()
        uncertainty = self._build_uncertainty_note(snapshot)
        if "pm2.5" in q or "pm 2.5" in q or "particulate" in q:
            return self._reply_pm25(snapshot, uncertainty)
        if "winter" in q and any(tok in q for tok in ("worse", "why", "smog", "family")):
            return self._reply_winter_smog(snapshot, uncertainty)
        if any(tok in q for tok in ("indoor", "home", "room", "purifier", "ventilation")):
            return self._reply_indoor_air(snapshot, uncertainty)
        if any(tok in q for tok in ("commute", "car", "metro", "alternative", "emission", "reduce")):
            return self._reply_commute(snapshot, uncertainty)
        if any(tok in q for tok in ("outside", "walk", "jog", "run", "aqi", "today", "now")):
            return self._reply_outdoor_timing(snapshot, uncertainty)
        return self._reply_general_guidance(snapshot, uncertainty)

    def _build_uncertainty_note(self, snapshot: AirQualitySnapshot) -> str:
        """Compose a standardized uncertainty and non-medical scope disclosure.

        Args:
            snapshot: Grounding air quality snapshot.

        Returns:
            Disclosure string combining fallback notice and provenance caveats.
        """
        return (
            "Generated by HawaSaathi's rule-based fallback engine (Gemini AI unavailable or unconfigured). "
            + snapshot.provenance.limitations_note
            + " This guidance is informational and not medical advice."
        )

    def _make_card_output(
        self,
        reply: str,
        title: str,
        steps: List[str],
        rationale: str,
        confidence: ConfidenceLevel,
        uncertainty: str,
        follow_ups: List[str],
    ) -> StructuredChatAIOutput:
        """Construct a single-card ``StructuredChatAIOutput`` response.

        Args:
            reply: Conversational answer text.
            title: Title for the structured recommendation card.
            steps: Actionable steps displayed inside the card.
            rationale: Brief explanation supporting the steps.
            confidence: Qualitative confidence badge level.
            uncertainty: Data limitations and non-medical scope note.
            follow_ups: Suggested next questions for the user.

        Returns:
            Structured ``StructuredChatAIOutput`` instance.
        """
        card = RecommendationCard(title=title, action_steps=steps, rationale=rationale, confidence=confidence)
        return StructuredChatAIOutput(reply=reply, cards=[card], uncertainty_note=uncertainty, suggested_follow_ups=follow_ups)

    def _reply_pm25(self, snapshot: AirQualitySnapshot, uncertainty: str) -> StructuredChatAIOutput:
        """Return fallback guidance explaining PM2.5 particulates.

        Args:
            snapshot: Grounding air quality snapshot.
            uncertainty: Uncertainty disclosure string.

        Returns:
            ``StructuredChatAIOutput`` focused on PM2.5 exposure control.
        """
        city, pm25 = snapshot.location.name, snapshot.pollutants.pm2_5
        pm_note = f" Currently in {city}, PM2.5 is estimated at {pm25} ug/m3." if pm25 is not None else ""
        reply = (
            "PM2.5 refers to airborne particulate matter 2.5 micrometers or smaller in diameter—roughly 30 times finer "
            "than a human hair—so particles remain suspended longer and reach deep airways." + pm_note
        )
        steps = [
            f"Compare city readings against India's 24-hr NAAQS reference benchmark ({PM25_NAAQS_24H} ug/m3).",
            f"Wear a well-fitted N95/KN95 mask near traffic when levels exceed {PM25_MASK_THRESHOLD} ug/m3.",
            "Damp-mop floors indoors and run kitchen exhaust fans while cooking.",
        ]
        return self._make_card_output(
            reply,
            "Practical Steps When PM2.5 Is Elevated",
            steps,
            "Cutting both roadside inhalation and indoor combustion aerosols lowers total daily PM2.5 exposure.",
            "High",
            uncertainty,
            [f"Is it a good time to go outside in {city}?", "How can I improve my indoor air quality?", "Why is winter pollution worse?"],
        )

    def _reply_winter_smog(self, snapshot: AirQualitySnapshot, uncertainty: str) -> StructuredChatAIOutput:
        """Return fallback guidance explaining winter thermal inversions and smog.

        Args:
            snapshot: Grounding air quality snapshot.
            uncertainty: Uncertainty disclosure string.

        Returns:
            ``StructuredChatAIOutput`` focused on winter smog dynamics.
        """
        city = snapshot.location.name
        best_win = snapshot.best_outdoor_window or "midday (12 PM - 4 PM)"
        reply = (
            "Winter air pollution intensifies across North and Central Indian cities due to thermal inversions, calm winds, "
            "and higher humidity: cool air near the ground is capped by warmer air above, trapping exhaust, road dust, and biomass smoke."
        )
        steps = [
            f"Schedule outdoor walks and errands during {best_win} instead of foggy dawn or late evening.",
            "Run kitchen exhaust and avoid indoor agarbatti or mosquito coils in closed rooms.",
            "Shift short solo vehicle trips to metro, bus, or carpool to limit cold-start exhaust.",
        ]
        return self._make_card_output(
            reply,
            "Family Winter Smog Action Checklist",
            steps,
            "Aligning outdoor activity with afternoon atmospheric mixing reduces exposure to trapped morning/night smog.",
            "High",
            uncertainty,
            [f"Is it a good time to go outside in {city}?", "How can I reduce pollution from my daily commute?", "What does PM2.5 mean?"],
        )

    def _reply_indoor_air(self, snapshot: AirQualitySnapshot, uncertainty: str) -> StructuredChatAIOutput:
        """Return fallback guidance for indoor air hygiene and ventilation timing.

        Args:
            snapshot: Grounding air quality snapshot.
            uncertainty: Uncertainty disclosure string.

        Returns:
            ``StructuredChatAIOutput`` focused on indoor air quality.
        """
        city, aqi = snapshot.location.name, snapshot.indian_aqi
        best_win = snapshot.best_outdoor_window or "midday (12 PM - 4 PM)"
        aqi_suffix = f" (currently estimated AQI {aqi}, {snapshot.category.category})." if aqi is not None else "."
        reply = f"Improving indoor air starts with reducing indoor smoke sources first, then timing ventilation with {city}'s outdoor levels{aqi_suffix}"
        steps = [
            "Run kitchen exhaust during cooking and avoid smoking or burning coils indoors.",
            "Damp-mop surfaces instead of dry brooming so settled dust stays grounded.",
            f"Ventilate briefly (15 min) during {best_win} when haze dips; seal drafts during severe peaks.",
        ]
        return self._make_card_output(
            reply,
            "High-Impact Indoor Air Upgrades",
            steps,
            "Source control plus timed cross-ventilation meaningfully lowers indoor particle spikes even without sensors.",
            "High",
            uncertainty,
            ["What changes should my family make during winter smog?", "What does PM2.5 mean?"],
        )

    def _reply_commute(self, snapshot: AirQualitySnapshot, uncertainty: str) -> StructuredChatAIOutput:
        """Return fallback guidance for lower-emission commuting and waste habits.

        Args:
            snapshot: Grounding air quality snapshot.
            uncertainty: Uncertainty disclosure string.

        Returns:
            ``StructuredChatAIOutput`` focused on commute and emission reductions.
        """
        city = snapshot.location.name
        reply = (
            "Daily transport and household energy/waste habits offer households their biggest emission reductions. "
            "Shifting a 20 km round-trip solo petrol car commute to metro cuts CO2e by roughly 85% per passenger-km while eliminating tailpipe NO2."
        )
        steps = [
            "Shift 2-3 commute days per week to metro, city bus, or a 2-3 person carpool.",
            "Walk or cycle short (<2 km) errands during cleaner midday hours.",
            "Never burn dry leaves or household trash; compost or segregate for municipal collection.",
        ]
        return self._make_card_output(
            reply,
            "Lower-Emission Daily Alternatives",
            steps,
            "Combines lower per-passenger CO2e with direct reductions in local roadside exhaust and smoke.",
            "High",
            uncertainty,
            [f"Is it a good time to go outside in {city}?", "How can I improve my indoor air quality?"],
        )

    def _outdoor_verdict_text(self, snapshot: AirQualitySnapshot, best_win: str) -> str:
        """Format outdoor suitability narrative based on AQI severity bands.

        Args:
            snapshot: Validated live air quality snapshot.
            best_win: Forecasted cleanest outdoor window description.

        Returns:
            Concise outdoor guidance verdict string.
        """
        city, aqi, cat = snapshot.location.name, snapshot.indian_aqi, snapshot.category.category
        if aqi is not None and aqi <= AQI_SATISFACTORY_MAX:
            return f"Yes — {city}'s estimated Indian AQI is {aqi} ({cat}), suitable for normal outdoor activities."
        if aqi is not None and aqi <= AQI_MODERATE_MAX:
            return f"{city}'s estimated Indian AQI is {aqi} ({cat}). Moderate activity is fine; sensitive groups may prefer {best_win}."
        return (
            f"Limit prolonged outdoor exertion — {city}'s estimated Indian AQI is {aqi} ({cat}, PM2.5 ~{snapshot.pollutants.pm2_5} ug/m3). "
            f"Aim for {best_win} and wear an N95/KN95 mask near traffic."
        )

    def _reply_outdoor_timing(self, snapshot: AirQualitySnapshot, uncertainty: str) -> StructuredChatAIOutput:
        """Return fallback guidance on whether current conditions suit outdoor activity.

        Args:
            snapshot: Grounding air quality snapshot.
            uncertainty: Uncertainty disclosure string.

        Returns:
            ``StructuredChatAIOutput`` grounded in live or unavailable AQI state.
        """
        city, aqi = snapshot.location.name, snapshot.indian_aqi
        if aqi is None or snapshot.status == "unavailable":
            return self._reply_outdoor_unavailable(city, uncertainty)
        best_win = snapshot.best_outdoor_window or "midday (12 PM - 4 PM)"
        steps = [
            f"Best forecast window: {best_win}.",
            "Choose parks or low-traffic lanes over main highway junctions.",
            f"Shift intense cardio indoors whenever AQI rises above {AQI_OUTDOOR_CARDIO_MAX}.",
        ]
        return self._make_card_output(
            self._outdoor_verdict_text(snapshot, best_win),
            f"Today's Outdoor Guidance for {city}",
            steps,
            f"Grounded in estimated Indian AQI ({aqi}) and 24-hour Open-Meteo pollutant forecast.",
            "Moderate",
            uncertainty,
            ["How can I improve my indoor air quality?", "How can I reduce pollution from my daily commute?", "What changes should my family make during winter smog?"],
        )

    def _reply_outdoor_unavailable(self, city: str, uncertainty: str) -> StructuredChatAIOutput:
        """Return precautionary outdoor guidance when live AQI data is unavailable.

        Args:
            city: Target city display name.
            uncertainty: Uncertainty disclosure string.

        Returns:
            ``StructuredChatAIOutput`` with precautionary timing tips.
        """
        reply = (
            f"Live air-quality data for {city} is currently unavailable, so I cannot confirm whether right now is "
            "a clean window outdoors. Please retry live fetch or check local CPCB advisories before strenuous exercise."
        )
        steps = [
            "Prefer mid-afternoon (12:30 PM - 4:00 PM) over early morning or late night in winter.",
            "Avoid busy arterial roads when visibility is hazy.",
        ]
        return self._make_card_output(
            reply,
            "Precautionary Outdoor Timing",
            steps,
            "Daytime thermal mixing typically improves dispersion compared to early-morning inversions.",
            "Limited",
            uncertainty,
            ["Why is winter pollution worse?", "How can I improve my indoor air quality?"],
        )

    def _reply_general_guidance(self, snapshot: AirQualitySnapshot, uncertainty: str) -> StructuredChatAIOutput:
        """Return polite scope-steering guidance for general or off-topic queries.

        Args:
            snapshot: Grounding air quality snapshot.
            uncertainty: Uncertainty disclosure string.

        Returns:
            ``StructuredChatAIOutput`` introducing supported environmental topics.
        """
        city, aqi = snapshot.location.name, snapshot.indian_aqi
        status_note = (
            f"For {city}, latest estimated Indian AQI is {aqi} ({snapshot.category.category}). "
            if aqi is not None
            else f"Live data for {city} is currently unavailable. "
        )
        reply = (
            "I am HawaSaathi, focused on air quality, winter smog readiness, indoor hygiene, and sustainable choices. "
            f"{status_note}Ask me about outdoor timing, indoor air, PM2.5, winter smog, or lower-emission commuting."
        )
        steps = [
            f"Check whether it's a good time to go outside in {city}.",
            "Plan low-smoke cooking, ventilation, and dust control at home.",
            "Compare CO2e savings across metro, carpool, and waste habits.",
        ]
        follow_ups = [f"Is it a good time to go outside in {city}?", "How can I improve my indoor air quality?", "Why is winter pollution worse?"]
        return self._make_card_output(reply, "Topics I Can Help With", steps, "Focused environmental guidance keeps recommendations accurate and actionable.", "High", uncertainty, follow_ups)
