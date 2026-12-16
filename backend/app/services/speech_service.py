"""Dedicated Speech-to-Text (STT) & Regional Language Audio Adapter.

Supports:
1. Audio upload transcription via Gemini Multimodal Audio (when GOOGLE_GEMINI_API_KEY is configured)
2. Configurable Google Cloud Speech adapter status check
3. Browser Web Speech API fallback passthrough (returns honest status when server STT unavailable)
"""

from typing import Optional

import httpx
from pydantic import BaseModel

from app.core.config import get_settings
from app.services.gemini_service import gemini_adapter


class _SpeechTranscriptSchema(BaseModel):
    transcript: str
    detected_language: str
    confidence_note: str


def transcribe_audio_bytes(
    *,
    audio_bytes: Optional[bytes],
    mime_type: str = "audio/webm",
    language_hint: str = "ta",
    fallback_transcript: str = "",
) -> dict:
    """Transcribe regional-language audio bytes using configured STT adapter."""
    settings = get_settings()

    if not audio_bytes:
        if fallback_transcript.strip():
            return {
                "transcript": fallback_transcript.strip(),
                "detected_language": language_hint,
                "provider": "client_web_speech_or_text",
                "status": "ok",
            }
        return {
            "transcript": "",
            "detected_language": language_hint,
            "provider": settings.STT_PROVIDER,
            "status": "missing_audio",
            "note": "No audio payload or text transcript provided.",
        }

    # 1) Groq Whisper (primary server-side STT)
    if settings.GROQ_API_KEY:
        groq = transcribe_with_groq(audio_bytes, mime_type=mime_type, language=language_hint)
        if groq.get("status") == "ok":
            return groq

    # 2) Gemini Multimodal Audio transcription if API key is configured
    if gemini_adapter.is_configured:
        validated, telemetry = gemini_adapter.generate_validated(
            schema=_SpeechTranscriptSchema,
            system_instruction=(
                "You are an Indian regional speech transcription engine for KALAI. "
                "Transcribe the audio faithfully in its original spoken language (Tamil, Hindi, Telugu, "
                "Kannada, Malayalam, Bengali, Marathi, Gujarati, Punjabi, Odia, Assamese, or English). "
                "Do NOT invent words not spoken. Return JSON with keys: transcript, detected_language (ISO code), confidence_note."
            ),
            user_prompt=f"Transcribe this craftsperson audio accurately. Expected language hint: {language_hint}.",
            audio_bytes=audio_bytes,
            audio_mime=mime_type,
        )
        if validated:
            return {
                "transcript": validated.transcript,
                "detected_language": validated.detected_language,
                "confidence_note": validated.confidence_note,
                "provider": "google_gemini_audio",
                "status": "ok",
                "telemetry": telemetry,
            }

    if settings.STT_PROVIDER == "google_cloud_speech" and not settings.GOOGLE_CLOUD_SPEECH_CREDENTIALS:
        return {
            "transcript": fallback_transcript.strip(),
            "detected_language": language_hint,
            "provider": "google_cloud_speech",
            "status": "pending_credentials",
            "note": "GOOGLE_CLOUD_SPEECH_CREDENTIALS not configured.",
        }

    return {
        "transcript": fallback_transcript.strip(),
        "detected_language": language_hint,
        "provider": "fallback_unconfigured",
        "status": "pending_credentials" if not fallback_transcript.strip() else "ok_with_text_fallback",
        "note": "Server-side audio STT awaits valid Gemini/Cloud Speech credentials; supply browser transcript or configure API key.",
    }


# Whisper accepts ISO-639-1 codes; these are the platform languages it supports.
GROQ_LANGS = {"ta", "en", "hi", "te", "kn", "ml", "bn", "mr", "gu", "pa", "ur", "as"}
_EXT = {"audio/webm": "webm", "audio/ogg": "ogg", "audio/mpeg": "mp3", "audio/mp3": "mp3", "audio/wav": "wav",
        "audio/x-wav": "wav", "audio/mp4": "m4a", "audio/m4a": "m4a", "video/mp4": "mp4", "audio/flac": "flac"}


def transcribe_with_groq(audio_bytes: bytes, *, mime_type: str = "audio/webm", language: str = "ta") -> dict:
    """Groq Whisper transcription. Returns status ok | error with an honest reason."""
    settings = get_settings()
    if not settings.GROQ_API_KEY:
        return {"status": "error", "provider": "groq_whisper", "note": "GROQ_API_KEY not configured."}
    base_mime = (mime_type or "audio/webm").split(";")[0].strip().lower()
    data = {"model": settings.GROQ_STT_MODEL, "response_format": "json", "temperature": "0"}
    lang = (language or "").lower()[:2]
    if lang in GROQ_LANGS:
        data["language"] = lang
    try:
        resp = httpx.post(
            settings.GROQ_STT_ENDPOINT,
            headers={"Authorization": f"Bearer {settings.GROQ_API_KEY}", "User-Agent": "kalai-connect/1.0"},
            data=data,
            files={"file": (f"audio.{_EXT.get(base_mime, 'webm')}", audio_bytes, base_mime)},
            timeout=60.0,
        )
    except httpx.HTTPError as exc:
        return {"status": "error", "provider": "groq_whisper", "note": f"Network error: {type(exc).__name__}"}
    if resp.status_code != 200:
        msg = ""
        try:
            msg = resp.json().get("error", {}).get("message", "")[:200]
        except Exception:
            msg = resp.text[:200]
        return {"status": "error", "provider": "groq_whisper", "http_status": resp.status_code, "note": msg}
    text = (resp.json().get("text") or "").strip()
    return {
        "transcript": text,
        "detected_language": data.get("language", "auto"),
        "provider": "groq_whisper",
        "model": settings.GROQ_STT_MODEL,
        "status": "ok" if text else "empty_transcript",
    }


_voice_cache: dict[str, str] = {}


def _default_voice_id(client: httpx.Client, key: str) -> Optional[str]:
    settings = get_settings()
    if settings.TTS_VOICE_ID:
        return settings.TTS_VOICE_ID
    if key in _voice_cache:
        return _voice_cache[key]
    r = client.get("https://api.elevenlabs.io/v1/voices", headers={"xi-api-key": key}, timeout=20.0)
    if r.status_code != 200:
        return None
    voices = r.json().get("voices") or []
    if not voices:
        return None
    # Prefer a premade (non-cloned) voice: no voice cloning without consent.
    premade = [v for v in voices if v.get("category") == "premade"] or voices
    _voice_cache[key] = premade[0]["voice_id"]
    return _voice_cache[key]


def synthesize_speech(text: str) -> tuple[Optional[bytes], dict]:
    """ElevenLabs multilingual TTS. Returns (mp3 bytes | None, telemetry)."""
    settings = get_settings()
    text = (text or "").strip()[:2500]
    if not text:
        return None, {"status": "error", "note": "No text to narrate."}
    if not settings.TTS_ENABLED:
        return None, {"status": "disabled", "note": "Server voice (ElevenLabs) is turned off; using browser speech."}
    if not settings.TTS_API_KEY:
        return None, {"status": "unconfigured", "note": "TTS_API_KEY not set; use browser speech synthesis."}
    try:
        with httpx.Client() as client:
            voice = _default_voice_id(client, settings.TTS_API_KEY)
            if not voice:
                return None, {"status": "error", "note": "No ElevenLabs voice available for this key."}
            r = client.post(
                f"https://api.elevenlabs.io/v1/text-to-speech/{voice}",
                headers={"xi-api-key": settings.TTS_API_KEY, "Accept": "audio/mpeg"},
                json={"text": text, "model_id": settings.TTS_MODEL},
                timeout=60.0,
            )
    except httpx.HTTPError as exc:
        return None, {"status": "error", "note": f"Network error: {type(exc).__name__}"}
    if r.status_code != 200:
        return None, {"status": "error", "http_status": r.status_code, "note": r.text[:200]}
    return r.content, {"status": "ok", "provider": "elevenlabs", "voice_id": voice, "chars": len(text)}
