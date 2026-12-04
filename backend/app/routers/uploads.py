"""Secure file upload routes."""

from fastapi import APIRouter, Depends, File, Form, UploadFile
from app.core.security import get_current_user
from app.models.models import User
from app.services.storage_service import save_upload_file

router = APIRouter(prefix="/api/uploads", tags=["Uploads"])


@router.post("")
async def upload_file(
    file: UploadFile = File(...),
    subfolder: str = Form("general"),
    images_only: bool = Form(False),
    current_user: User = Depends(get_current_user),
):
    return await save_upload_file(file, subfolder=subfolder, images_only=images_only)
