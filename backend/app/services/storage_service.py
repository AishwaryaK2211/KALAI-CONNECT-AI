"""Secure file upload storage adapter (Local + S3 configuration interface)."""

import uuid
from pathlib import Path
from fastapi import HTTPException, UploadFile, status

from app.core.config import get_settings

settings = get_settings()

ALLOWED_IMAGE_TYPES = {"image/jpeg", "image/png", "image/webp"}
ALLOWED_DOC_TYPES = {
    "image/jpeg", "image/png", "image/webp", "application/pdf",
    "video/mp4", "video/webm", "video/quicktime",  # phone (.mp4/.mov) and in-browser (.webm) recordings
    "audio/webm", "audio/ogg", "audio/mpeg", "audio/wav", "audio/x-wav", "audio/mp4",
}
ALLOWED_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".pdf", ".mp4", ".mov", ".webm", ".ogg", ".mp3", ".wav", ".m4a"}


async def save_upload_file(file: UploadFile, subfolder: str = "general", images_only: bool = False) -> dict:
    ext = Path(file.filename or "upload.bin").suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file extension '{ext}'.",
        )
    allowed_mimes = ALLOWED_IMAGE_TYPES if images_only else ALLOWED_DOC_TYPES
    base_type = (file.content_type or "").split(";")[0].strip().lower()
    if base_type and base_type not in allowed_mimes:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Unsupported file content-type '{file.content_type}'.",
        )

    content = await file.read()
    # Making-process videos for craft stories may be larger; every other folder keeps the standard limit.
    limit_mb = 50 if subfolder == "stories" and ext in (".mp4", ".mov", ".webm") else settings.MAX_UPLOAD_SIZE_MB
    max_bytes = limit_mb * 1024 * 1024
    if len(content) > max_bytes:
        raise HTTPException(
            status_code=status.HTTP_413_REQUEST_ENTITY_TOO_LARGE,
            detail=f"File exceeds {limit_mb} MB limit.",
        )

    safe_sub = "".join(c for c in subfolder if c.isalnum() or c in ("-", "_")) or "general"
    target_dir = settings.upload_path / safe_sub
    target_dir.mkdir(parents=True, exist_ok=True)
    filename = f"{uuid.uuid4().hex}{ext}"
    dest = target_dir / filename
    dest.write_bytes(content)

    return {
        "url": f"/uploads/{safe_sub}/{filename}",
        "filename": filename,
        "size_bytes": len(content),
        "content_type": file.content_type,
        "storage_provider": settings.STORAGE_PROVIDER,
    }
