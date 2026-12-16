"""Centralised Google Gemini multimodal & structured JSON service layer.

Provides:
- Environment-based API key & model configuration (never logs secrets)
- Retries with backoff for transient failures
- Token & timeout guards
- Pydantic schema validation on structured outputs
- Multimodal image and audio part handling
- Honest fallback telemetry when credentials are missing or API calls fail
"""

import json
import logging
import os
import time
from pathlib import Path
from typing import Any, Optional, Type, TypeVar

from pydantic import BaseModel, ValidationError

from app.core.config import get_settings

logger = logging.getLogger("kalai.gemini")
T = TypeVar("T", bound=BaseModel)


def _reason_for(code: int) -> str:
    if code == 429:
        return "Gemini quota exhausted for this API key (enable billing or wait for the quota to reset)."
    if code in (401, 403):
        return "Gemini API key rejected — check GOOGLE_GEMINI_API_KEY."
    if code == 404:
        return "Configured GEMINI_MODEL is not available to this key."
    return "Gemini rejected the request input."


class GeminiClientAdapter:
    def __init__(self) -> None:
        self._client = None
        self._cached_key = ""

    def _get_api_key(self) -> str:
        # Check live env first so runtime/test overrides work seamlessly, then Pydantic settings
        env_key = os.getenv("GOOGLE_GEMINI_API_KEY", "").strip()
        if env_key:
            return env_key
        return get_settings().GOOGLE_GEMINI_API_KEY.strip()

    @property
    def is_configured(self) -> bool:
        return bool(self._get_api_key())

    @property
    def model(self) -> str:
        return os.getenv("GEMINI_MODEL", get_settings().GEMINI_MODEL)

    def _get_client(self):
        key = self._get_api_key()
        if not key:
            return None
        if self._client is None or self._cached_key != key:
            from google import genai
            from google.genai import types as _t
            timeout_ms = int(get_settings().GEMINI_TIMEOUT_SECONDS) * 1000
            self._client = genai.Client(api_key=key, http_options=_t.HttpOptions(timeout=timeout_ms))
            self._cached_key = key
        return self._client

    def generate_structured(
        self,
        *,
        system_instruction: str,
        user_prompt: str,
        image_path: Optional[str] = None,
        audio_bytes: Optional[bytes] = None,
        audio_mime: str = "audio/webm",
        max_output_tokens: Optional[int] = None,
        temperature: float = 0.2,
    ) -> tuple[Optional[dict[str, Any]], dict]:
        """Call Gemini for structured JSON output with retries and safe telemetry."""
        settings = get_settings()
        if not self.is_configured:
            return None, {
                "provider": "fallback_rule_engine",
                "gemini_configured": False,
                "attempts": 0,
                "reason": "GOOGLE_GEMINI_API_KEY not set in backend environment.",
            }

        max_retries = max(0, int(settings.GEMINI_MAX_RETRIES))
        token_limit = max_output_tokens or settings.GEMINI_MAX_OUTPUT_TOKENS
        # Guard input length against runaway prompts
        safe_prompt = user_prompt[:14000]
        last_error = ""

        for attempt in range(1, max_retries + 2):
            t0 = time.perf_counter()
            try:
                from google.genai import types

                client = self._get_client()
                contents: list[Any] = [safe_prompt]

                if image_path and Path(image_path).exists():
                    raw_img = Path(image_path).read_bytes()
                    suffix = Path(image_path).suffix.lower()
                    mime = (
                        "image/png"
                        if suffix == ".png"
                        else ("image/webp" if suffix == ".webp" else "image/jpeg")
                    )
                    contents.append(types.Part.from_bytes(data=raw_img, mime_type=mime))

                if audio_bytes:
                    contents.append(types.Part.from_bytes(data=audio_bytes, mime_type=audio_mime))

                response = client.models.generate_content(
                    model=self.model,
                    contents=contents,
                    config=types.GenerateContentConfig(
                        system_instruction=system_instruction,
                        response_mime_type="application/json",
                        temperature=temperature,
                        max_output_tokens=token_limit,
                    ),
                )
                raw_text = (response.text or "").strip()
                # Strip markdown code fences if a model emits them unexpectedly
                if raw_text.startswith("```"):
                    raw_text = raw_text.strip("`")
                    if raw_text.lower().startswith("json"):
                        raw_text = raw_text[4:].strip()

                parsed = json.loads(raw_text)
                latency_ms = round((time.perf_counter() - t0) * 1000, 1)
                return parsed, {
                    "provider": "google_gemini",
                    "model": self.model,
                    "gemini_configured": True,
                    "attempts": attempt,
                    "latency_ms": latency_ms,
                }
            except Exception as exc:
                last_error = f"{type(exc).__name__}: {str(exc)[:180]}"
                code = getattr(exc, "code", None)
                logger.warning("Gemini attempt %s failed: %s", attempt, last_error)
                # 4xx errors (bad input, invalid key, exhausted quota) cannot succeed on retry and only
                # burn quota. Only transient 5xx / network errors are retried.
                if isinstance(code, int) and 400 <= code < 500:
                    return None, {
                        "provider": "fallback_rule_engine",
                        "gemini_configured": True,
                        "attempts": attempt,
                        "error": last_error,
                        "failure_reason": _reason_for(code),
                    }
                if attempt <= max_retries:
                    time.sleep(min(4.0, 1.0 * attempt))

        return None, {
            "provider": "fallback_rule_engine",
            "gemini_configured": True,
            "attempts": max_retries + 1,
            "error": last_error,
            "failure_reason": "Gemini is temporarily unavailable (overloaded or network error).",
        }

    def generate_validated(
        self,
        *,
        schema: Type[T],
        system_instruction: str,
        user_prompt: str,
        image_path: Optional[str] = None,
        audio_bytes: Optional[bytes] = None,
        audio_mime: str = "audio/webm",
    ) -> tuple[Optional[T], dict]:
        """Generate structured JSON and validate directly against a Pydantic schema."""
        raw, telemetry = self.generate_structured(
            system_instruction=system_instruction,
            user_prompt=user_prompt,
            image_path=image_path,
            audio_bytes=audio_bytes,
            audio_mime=audio_mime,
        )
        if raw is None:
            return None, telemetry
        try:
            validated = schema.model_validate(raw)
            return validated, telemetry
        except ValidationError as exc:
            telemetry["validation_error"] = str(exc)[:240]
            telemetry["provider"] = "fallback_rule_engine"
            telemetry["failure_reason"] = "Gemini replied, but not in the expected format; rule-based result used."
            logger.warning("Gemini schema validation failed for %s: %s", schema.__name__, str(exc)[:200])
            return None, telemetry


gemini_adapter = GeminiClientAdapter()
