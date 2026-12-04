"""Google Gemini multimodal + structured JSON client with transparent fallback status.

Never pretends a deterministic fallback is a live Gemini response.
"""

import json
from pathlib import Path
from typing import Any, Optional

from app.core.config import get_settings

settings = get_settings()


class GeminiClientAdapter:
    def __init__(self) -> None:
        self.api_key = settings.GOOGLE_GEMINI_API_KEY.strip()
        self.model = settings.GEMINI_MODEL
        self._client = None

    @property
    def is_configured(self) -> bool:
        return bool(self.api_key)

    def _get_client(self):
        if self._client is None and self.is_configured:
            from google import genai
            self._client = genai.Client(api_key=self.api_key)
        return self._client

    def generate_structured(
        self,
        *,
        system_instruction: str,
        user_prompt: str,
        image_path: Optional[str] = None,
    ) -> tuple[Optional[dict[str, Any]], dict]:
        """Call Gemini for structured JSON output; returns (parsed_json_or_none, telemetry)."""
        if not self.is_configured:
            return None, {
                "provider": "fallback_rule_engine",
                "gemini_configured": False,
                "reason": "GOOGLE_GEMINI_API_KEY not set in backend environment.",
            }

        try:
            from google.genai import types

            client = self._get_client()
            contents: list[Any] = [user_prompt]
            if image_path and Path(image_path).exists():
                raw = Path(image_path).read_bytes()
                suffix = Path(image_path).suffix.lower()
                mime = "image/png" if suffix == ".png" else ("image/webp" if suffix == ".webp" else "image/jpeg")
                contents.append(types.Part.from_bytes(data=raw, mime_type=mime))

            response = client.models.generate_content(
                model=self.model,
                contents=contents,
                config=types.GenerateContentConfig(
                    system_instruction=system_instruction,
                    response_mime_type="application/json",
                    temperature=0.25,
                ),
            )
            parsed = json.loads(response.text)
            return parsed, {
                "provider": "google_gemini",
                "model": self.model,
                "gemini_configured": True,
            }
        except Exception as exc:
            return None, {
                "provider": "fallback_rule_engine",
                "gemini_configured": True,
                "error": str(exc),
            }


gemini_adapter = GeminiClientAdapter()
