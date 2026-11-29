"""Gemini API integration wrapper using structured JSON schemas with safe fallbacks."""

import asyncio
import logging
from typing import Optional, Tuple, Type, TypeVar

from google.genai import errors as genai_errors
import httpx
from pydantic import BaseModel, ValidationError

from app.core.config import Settings, get_settings

logger = logging.getLogger(__name__)

GEMINI_TEMPERATURE = 0.3

_HANDLED_GEMINI_ERRORS: Tuple[Type[BaseException], ...] = (
    genai_errors.APIError,
    httpx.HTTPError,
    ValidationError,
    asyncio.TimeoutError,
    ValueError,
    TypeError,
    OSError,
    RuntimeError,
    ImportError,
)

SchemaT = TypeVar("SchemaT", bound=BaseModel)


class GeminiService:
    """Isolated client for Google Gemini structured JSON generation.

    Attributes:
        settings: Application configuration containing Gemini API key and model name.
    """

    def __init__(self, settings: Optional[Settings] = None) -> None:
        """Initialize the Gemini service wrapper.

        Args:
            settings: Optional custom ``Settings`` instance; defaults to global singleton.
        """
        self.settings = settings or get_settings()

    @property
    def is_available(self) -> bool:
        """Check whether a Gemini API key is configured.

        Returns:
            True when ``gemini_api_key`` is configured, otherwise False.
        """
        return self.settings.gemini_configured

    async def _run_with_timeout(
        self,
        system_instruction: str,
        prompt: str,
        response_schema: Type[SchemaT],
    ) -> Optional[str]:
        """Run synchronous Gemini SDK call in a worker thread under a strict timeout.

        Args:
            system_instruction: System prompt governing assistant behavior.
            prompt: Contextual user prompt.
            response_schema: Pydantic schema enforced on Gemini output.

        Returns:
            Raw JSON text string or ``None`` if empty.
        """
        return await asyncio.wait_for(
            asyncio.to_thread(self._call_sync, system_instruction, prompt, response_schema),
            timeout=self.settings.gemini_timeout_seconds,
        )

    async def generate_structured(
        self,
        system_instruction: str,
        prompt: str,
        response_schema: Type[SchemaT],
    ) -> Optional[SchemaT]:
        """Call Gemini with a strict Pydantic response schema and timeout guard.

        Args:
            system_instruction: System prompt governing assistant behavior.
            prompt: Contextual user prompt.
            response_schema: Pydantic model class enforced on Gemini output.

        Returns:
            Validated ``SchemaT`` instance, or ``None`` when unconfigured or on failure.
        """
        if not self.is_available:
            return None

        try:
            raw_text = await self._run_with_timeout(system_instruction, prompt, response_schema)
            return response_schema.model_validate_json(raw_text) if raw_text else None
        except _HANDLED_GEMINI_ERRORS as exc:
            logger.warning("Gemini structured generation failed; falling back: %s", type(exc).__name__)
            return None

    def _build_generation_config(
        self,
        types_module: object,
        system_instruction: str,
        response_schema: Type[SchemaT],
    ) -> object:
        """Build a strict JSON schema generation config for Gemini calls.

        Args:
            types_module: Imported ``google.genai.types`` module.
            system_instruction: System prompt governing assistant behavior.
            response_schema: Pydantic model class enforced as the JSON schema.

        Returns:
            Configured ``GenerateContentConfig`` instance.
        """
        return types_module.GenerateContentConfig(  # type: ignore[attr-defined]
            system_instruction=system_instruction,
            temperature=GEMINI_TEMPERATURE,
            response_mime_type="application/json",
            response_schema=response_schema,
        )

    def _call_sync(
        self,
        system_instruction: str,
        prompt: str,
        response_schema: Type[SchemaT],
    ) -> Optional[str]:
        """Execute the synchronous ``google-genai`` SDK request in a worker thread.

        Args:
            system_instruction: System prompt governing assistant behavior.
            prompt: Contextual user prompt.
            response_schema: Pydantic model class used as the response JSON schema.

        Returns:
            Raw JSON response text from Gemini, or ``None`` if absent.
        """
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=self.settings.gemini_api_key)
        config = self._build_generation_config(types, system_instruction, response_schema)
        response = client.models.generate_content(model=self.settings.gemini_model, contents=prompt, config=config)
        return getattr(response, "text", None)
