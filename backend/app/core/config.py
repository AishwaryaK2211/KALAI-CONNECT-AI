"""Application configuration and external integration readiness checks."""

from functools import lru_cache
from pathlib import Path
from typing import List
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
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
    CORS_ORIGINS: str = "http://localhost:5173,http://127.0.0.1:5173,http://localhost:3000"

    # Gemini AI
    GOOGLE_GEMINI_API_KEY: str = ""
    GEMINI_MODEL: str = "gemini-2.5-flash"

    # Speech
    STT_PROVIDER: str = "browser_web_speech"
    TTS_PROVIDER: str = "browser_web_speech"
    GOOGLE_CLOUD_SPEECH_CREDENTIALS: str = ""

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


@lru_cache
def get_settings() -> Settings:
    return Settings()
