"""Gemini API integration wrapper using structured JSON schemas with safe fallbacks."""

import asyncio
from typing import Optional, Type, TypeVar
from pydantic import BaseModel

from app.core.config import Settings, get_settings

SchemaT = TypeVar("SchemaT", bound=BaseModel)


class GeminiService:
    """Isolated client for Google Gemini structured generation."""

    def __init__(self, settings: Optional[Settings] = None) -> None:
        self.settings = settings or get_settings()

    @property
    def is_available(self) -> bool:
        """Return True when Gemini API key is configured."""
        return self.settings.gemini_configured

    async def generate_structured(
        self,
        system_instruction: str,
        prompt: str,
        response_schema: Type[SchemaT],
    ) -> Optional[SchemaT]:
        """Call Gemini with Pydantic response_schema; return None on unconfigured/failure."""
        if not self.is_available:
            return None

        try:
            raw_text = await asyncio.wait_for(
                asyncio.to_thread(
                    self._call_sync,
                    system_instruction,
                    prompt,
                    response_schema,
                ),
                timeout=self.settings.gemini_timeout_seconds,
            )
            if not raw_text:
                return None
            return response_schema.model_validate_json(raw_text)
        except Exception:
            return None

    def _call_sync(
        self,
        system_instruction: str,
        prompt: str,
        response_schema: Type[SchemaT],
    ) -> Optional[str]:
        from google import genai
        from google.genai import types

        client = genai.Client(api_key=self.settings.gemini_api_key)
        response = client.models.generate_content(
            model=self.settings.gemini_model,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=system_instruction,
                temperature=0.3,
                response_mime_type="application/json",
                response_schema=response_schema,
            ),
        )
        return getattr(response, "text", None)

