"""Configurable LLM provider abstraction with Pydantic validation and safe fallback."""

import json
import logging
import re
from typing import Optional, Type, TypeVar

import httpx
from pydantic import BaseModel, ValidationError

from app.core.config import get_settings

logger = logging.getLogger("nexus.ai")
T = TypeVar("T", bound=BaseModel)


class AIProviderClient:
    """Executes structured JSON completions against configured LLM providers.

    Falls back gracefully (returning None) when AI is unconfigured, user selects
    deterministic mode, or an upstream call/validation fails.
    """

    def __init__(self) -> None:
        self.settings = get_settings()

    def is_enabled_for_user(self, user_preferred_provider: str = "system") -> bool:
        if user_preferred_provider == "deterministic":
            return False
        return self.settings.ai_configured

    def resolve_provider(self, user_preferred_provider: str = "system") -> str:
        if user_preferred_provider == "deterministic":
            return "none"
        if user_preferred_provider in {"openai", "gemini", "openai_compatible"}:
            return user_preferred_provider
        return self.settings.AI_PROVIDER.lower()

    def generate_structured(
        self,
        system_prompt: str,
        user_prompt: str,
        schema_cls: Type[T],
        user_preferred_provider: str = "system",
        user_preferred_model: Optional[str] = None,
    ) -> Optional[T]:
        """Request structured JSON output and validate against schema_cls.

        Returns validated Pydantic model or None if fallback should be used.
        """
        if not self.is_enabled_for_user(user_preferred_provider):
            return None

        provider = self.resolve_provider(user_preferred_provider)
        model = user_preferred_model or self.settings.AI_MODEL
        api_key = self.settings.AI_API_KEY.strip()
        if not api_key or provider == "none":
            return None

        try:
            raw_json_text: Optional[str] = None
            if provider in {"openai", "openai_compatible"}:
                raw_json_text = self._call_openai_compatible(
                    system_prompt=system_prompt,
                    user_prompt=user_prompt,
                    api_key=api_key,
                    model=model,
                    base_url=self.settings.AI_BASE_URL or "https://api.openai.com/v1",
                )
            elif provider == "gemini":
                raw_json_text = self._call_gemini(
                    system_prompt=system_prompt,
                    user_prompt=user_prompt,
                    api_key=api_key,
                    model=model or "gemini-2.0-flash",
                )

            if not raw_json_text:
                return None

            cleaned = self._extract_json_block(raw_json_text)
            data = json.loads(cleaned)
            return schema_cls.model_validate(data)
        except (httpx.HTTPError, json.JSONDecodeError, ValidationError, ValueError) as exc:
            # Never log api_key or raw PII; log only exception type.
            logger.warning("AI structured generation fallback triggered (%s).", type(exc).__name__)
            return None

    def _call_openai_compatible(
        self,
        system_prompt: str,
        user_prompt: str,
        api_key: str,
        model: str,
        base_url: str,
    ) -> Optional[str]:
        url = base_url.rstrip("/") + "/chat/completions"
        headers = {
            "Authorization": f"Bearer {api_key}",
            "Content-Type": "application/json",
        }
        payload = {
            "model": model,
            "temperature": 0.2,
            "response_format": {"type": "json_object"},
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": user_prompt},
            ],
        }
        with httpx.Client(timeout=self.settings.AI_TIMEOUT_SECONDS) as client:
            resp = client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            body = resp.json()
        return body["choices"][0]["message"]["content"]

    def _call_gemini(
        self,
        system_prompt: str,
        user_prompt: str,
        api_key: str,
        model: str,
    ) -> Optional[str]:
        url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent"
        headers = {
            "Content-Type": "application/json",
            "x-goog-api-key": api_key,
        }
        payload = {
            "system_instruction": {"parts": [{"text": system_prompt}]},
            "contents": [{"parts": [{"text": user_prompt}]}],
            "generationConfig": {
                "temperature": 0.2,
                "responseMimeType": "application/json",
            },
        }
        with httpx.Client(timeout=self.settings.AI_TIMEOUT_SECONDS) as client:
            resp = client.post(url, headers=headers, json=payload)
            resp.raise_for_status()
            body = resp.json()
        return body["candidates"][0]["content"]["parts"][0]["text"]

    @staticmethod
    def _extract_json_block(text: str) -> str:
        stripped = text.strip()
        fence = re.search(r"```(?:json)?\s*(\{.*\})\s*```", stripped, re.DOTALL)
        if fence:
            return fence.group(1)
        return stripped


ai_client = AIProviderClient()
