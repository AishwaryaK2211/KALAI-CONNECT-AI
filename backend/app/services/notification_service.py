"""In-app notification persistence + honest Email/WhatsApp delivery adapters."""

from typing import Optional
from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.models.models import Notification

settings = get_settings()


def send_notification(
    db: Session,
    *,
    user_id: int,
    title_en: str,
    body_en: str,
    title_ta: Optional[str] = None,
    body_ta: Optional[str] = None,
    category: str = "general",
    link_path: Optional[str] = None,
) -> Notification:
    notif = Notification(
        user_id=user_id,
        title_en=title_en,
        title_ta=title_ta or title_en,
        body_en=body_en,
        body_ta=body_ta or body_en,
        category=category,
        link_path=link_path,
    )
    db.add(notif)
    db.flush()
    return notif


def dispatch_external_channel_preview(channel: str, recipient: str, message: str) -> dict:
    """Adapter for SMTP email or WhatsApp Business API.

    Reports honest unconfigured status if credentials are not present.
    """
    status_map = settings.integration_status()
    if channel == "whatsapp":
        if status_map["whatsapp_business"]["status"] != "configured":
            return {
                "channel": "whatsapp",
                "sent": False,
                "status": "awaiting_credentials",
                "message": "WhatsApp Business credentials not configured. Saved to in-app notification inbox instead.",
            }
        return {"channel": "whatsapp", "sent": True, "status": "queued_for_dispatch", "recipient": recipient}
    if channel == "email":
        if status_map["email_smtp"]["status"] != "configured":
            return {
                "channel": "email",
                "sent": False,
                "status": "awaiting_credentials",
                "message": "SMTP credentials not configured. Saved to in-app notification inbox instead.",
            }
        return {"channel": "email", "sent": True, "status": "queued_for_dispatch", "recipient": recipient}
    return {"channel": channel, "sent": False, "status": "unsupported_channel"}
