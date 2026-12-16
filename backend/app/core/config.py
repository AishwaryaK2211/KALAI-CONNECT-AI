"""Application configuration and external integration readiness checks."""

import logging

from functools import lru_cache
from pathlib import Path
from typing import List
from pydantic import field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        # Absolute path so keys load no matter which folder uvicorn is started from.
        env_file=str(Path(__file__).resolve().parents[2] / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "KALAI CONNECT AI"
    APP_ENV: str = "development"
    DEBUG: bool = True
    SECRET_KEY: str = "kalai-connect-dev-secret-change-in-production-64chars-min"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 120
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    DATABASE_URL: str = "sqlite:///./kalai_connect.db"

    @field_validator("DATABASE_URL")
    @classmethod
    def _normalise_database_url(cls, v: str) -> str:
        """Accept provider URLs as given (e.g. Supabase's postgresql://...). Uses the psycopg2 driver and requires SSL
        for any non-local Postgres host."""
        v = (v or "").strip()
        if v.startswith("postgres://"):
            v = "postgresql://" + v[len("postgres://"):]
        if v.startswith("postgresql://"):
            v = "postgresql+psycopg2://" + v[len("postgresql://"):]
        if v.startswith("postgresql") and "sslmode=" not in v:
            host = v.split("@")[-1].split("/")[0].split(":")[0].lower()
            if host not in ("localhost", "127.0.0.1", "postgres", "db"):
                v += ("&" if "?" in v else "?") + "sslmode=require"
        return v
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000"

    # Gemini AI & Agent Orchestration
    GOOGLE_GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-3.5-flash-lite"
    GEMINI_MAX_OUTPUT_TOKENS: int = 2048
    GEMINI_TIMEOUT_SECONDS: int = 25
    GEMINI_MAX_RETRIES: int = 2
    AGENT_MAX_STEPS: int = 8
    AGENT_WORKFLOW_TIMEOUT_SECONDS: int = 45

    # Speech
    STT_PROVIDER: str = "browser_web_speech"
    TTS_PROVIDER: str = "browser_web_speech"
    GOOGLE_CLOUD_SPEECH_CREDENTIALS: str = ""
    GROQ_API_KEY: str = ""
    GROQ_STT_MODEL: str = "whisper-large-v3-turbo"
    GROQ_STT_ENDPOINT: str = "https://api.groq.com/openai/v1/audio/transcriptions"
    TTS_ENABLED: bool = False  # ElevenLabs is optional; browser speech synthesis is used whenever this is off
    TTS_API_KEY: str = ""  # ElevenLabs
    TTS_VOICE_ID: str = ""  # optional; first account voice is used when empty
    TTS_MODEL: str = "eleven_multilingual_v2"

    # Maps (LocationIQ public key) & Supabase (optional storage)
    MAPS_PUBLIC_KEY: str = ""
    SUPABASE_URL: str = ""
    SUPABASE_PUBLISHABLE_KEY: str = ""

    # Storage
    STORAGE_PROVIDER: str = "local"
    LOCAL_UPLOAD_DIR: str = "./uploads"
    MAX_UPLOAD_SIZE_MB: int = 15
    S3_BUCKET_NAME: str = ""
    S3_REGION: str = ""
    AWS_ACCESS_KEY_ID: str = ""
    AWS_SECRET_ACCESS_KEY: str = ""

    # Notifications
    SMTP_HOST: str = ""
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM_EMAIL: str = ""
    WHATSAPP_API_URL: str = ""
    WHATSAPP_ACCESS_TOKEN: str = ""
    WHATSAPP_PHONE_NUMBER_ID: str = ""

    # Payment
    PAYMENT_PROVIDER: str = "disabled"
    RAZORPAY_KEY_ID: str = ""
    RAZORPAY_KEY_SECRET: str = ""

    # Admin bootstrap (used only in seed / explicit CLI)
    ADMIN_BOOTSTRAP_EMAIL: str = "officer@kalaiconnect.in"
    ADMIN_BOOTSTRAP_PASSWORD: str = "KalaiAdmin!2026#Secure"
    # Demo data: fictional accounts/products for demos. In production either set SEED_DEMO_DATA=false or give the
    # demo accounts a private DEMO_ACCOUNT_PASSWORD (the default below is published in the README).
    SEED_DEMO_DATA: bool = True
    DEMO_ACCOUNT_PASSWORD: str = "KalaiDemo2026!"
    PUBLIC_BASE_URL: str = "http://localhost:5173"

    @property
    def cors_origins_list(self) -> List[str]:
        return [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]

    @property
    def upload_path(self) -> Path:
        p = Path(self.LOCAL_UPLOAD_DIR)
        p.mkdir(parents=True, exist_ok=True)
        return p

    def integration_status(self) -> dict:
        """Report honest runtime readiness of every external integration."""
        gemini_ready = bool(self.GOOGLE_GEMINI_API_KEY.strip())
        s3_ready = (
            self.STORAGE_PROVIDER == "s3"
            and bool(self.S3_BUCKET_NAME and self.AWS_ACCESS_KEY_ID and self.AWS_SECRET_ACCESS_KEY)
        )
        smtp_ready = bool(self.SMTP_HOST and self.SMTP_USER and self.SMTP_PASSWORD)
        whatsapp_ready = bool(self.WHATSAPP_API_URL and self.WHATSAPP_ACCESS_TOKEN)
        payment_ready = (
            self.PAYMENT_PROVIDER != "disabled"
            and bool(self.RAZORPAY_KEY_ID and self.RAZORPAY_KEY_SECRET)
        )
        return {
            "database": {
                "engine": "postgresql" if "postgresql" in self.DATABASE_URL else "sqlite_dev_fallback",
                "status": "configured",
            },
            "gemini_ai": {
                "provider": "google-genai",
                "model": self.GEMINI_MODEL,
                "status": "configured" if gemini_ready else "awaiting_credentials",
                "fallback_active": not gemini_ready,
                "note": "Live Gemini API active." if gemini_ready else "GOOGLE_GEMINI_API_KEY not set; deterministic & bilingual rule-based fallback active.",
            },
            "speech": {
                "stt_provider": self.STT_PROVIDER,
                "tts_provider": self.TTS_PROVIDER,
                "status": "browser_ready" if self.STT_PROVIDER == "browser_web_speech" else (
                    "configured" if self.GOOGLE_CLOUD_SPEECH_CREDENTIALS else "awaiting_credentials"
                ),
            },
            "groq_stt": {
                "model": self.GROQ_STT_MODEL,
                "status": "configured" if self.GROQ_API_KEY else "awaiting_credentials",
            },
            "elevenlabs_tts": {
                "status": ("enabled" if self.TTS_API_KEY else "awaiting_credentials") if self.TTS_ENABLED else "disabled_optional",
                "note": "Optional. Browser speech synthesis is used when disabled or unavailable.",
            },
            "maps_locationiq": {"status": "configured" if self.MAPS_PUBLIC_KEY else "awaiting_credentials"},
            "supabase": {
                "status": "configured" if (self.SUPABASE_URL and self.SUPABASE_PUBLISHABLE_KEY) else "awaiting_SUPABASE_URL",
                "note": "Optional. Local uploads storage is used until SUPABASE_URL is set.",
            },
            "storage": {
                "provider": "s3" if s3_ready else "local",
                "status": "configured",
            },
            "email_smtp": {
                "status": "configured" if smtp_ready else "awaiting_credentials",
            },
            "whatsapp_business": {
                "status": "configured" if whatsapp_ready else "awaiting_credentials",
            },
            "payment_gateway": {
                "provider": self.PAYMENT_PROVIDER,
                "status": "configured" if payment_ready else "awaiting_credentials",
            },
        }


# Values that are published in this repository (.env.example / defaults). They are fine for local
# development, but a deployment using them would let anyone forge login tokens or sign in as admin.
PUBLISHED_DEFAULT_SECRETS = {
    "SECRET_KEY": "kalai-connect-dev-secret-change-in-production-64chars-min",
    "ADMIN_BOOTSTRAP_PASSWORD": "KalaiAdmin!2026#Secure",
}


def insecure_default_secrets(s: "Settings") -> list[str]:
    return [k for k, v in PUBLISHED_DEFAULT_SECRETS.items() if getattr(s, k, None) == v]


def validate_production_settings(s: "Settings") -> None:
    """Refuse unsafe production configuration (raises RuntimeError); logs a warning for weak dev defaults."""
    weak = insecure_default_secrets(s)
    if s.APP_ENV.lower() == "production":
        base = s.PUBLIC_BASE_URL.lower()
        if not base.startswith("https://") or any(h in base for h in ("localhost", "127.0.0.1", "0.0.0.0")):
            raise RuntimeError(
                "PUBLIC_BASE_URL must be the public https:// address of the web app in production "
                f"(it is encoded in every QR code); got {s.PUBLIC_BASE_URL!r}."
            )
        if s.SEED_DEMO_DATA and s.DEMO_ACCOUNT_PASSWORD == "KalaiDemo2026!":
            raise RuntimeError(
                "Demo accounts would use the published password in production. Set SEED_DEMO_DATA=false, "
                "or set a private DEMO_ACCOUNT_PASSWORD in backend/.env."
            )
        if weak:
            raise RuntimeError(
                f"Refusing to start in production with published default values for: {', '.join(weak)}. "
                "Set unique values in backend/.env."
            )
    elif weak:
        logging.getLogger("kalai.config").warning(
            "Using published default values for %s (acceptable for local development only).", ", ".join(weak)
        )


@lru_cache
def get_settings() -> Settings:
    s = Settings()
    validate_production_settings(s)
    return s
