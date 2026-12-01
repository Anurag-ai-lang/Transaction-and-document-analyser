"""File upload endpoints."""

import uuid
from datetime import datetime, timezone
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile

from app.config import get_settings
from app.schemas import UploadResponse
from app.store import UPLOADS

router = APIRouter()

IMAGE_TYPES = {
    ".jpg": "image/jpeg",
    ".jpeg": "image/jpeg",
    ".png": "image/png",
    ".webp": "image/webp",
    ".tiff": "image/tiff",
    ".tif": "image/tiff",
    ".bmp": "image/bmp",
}
VIDEO_TYPES = {
    ".mp4": "video/mp4",
    ".avi": "video/avi",
    ".webm": "video/webm",
    ".mov": "video/quicktime",
    ".mkv": "video/x-matroska",
    ".3gp": "video/3gpp",
}
DOCUMENT_TYPES = {".pdf": "application/pdf"}


def _mime_for(filename: str) -> str:
    ext = Path(filename).suffix.lower()
    return (
        IMAGE_TYPES.get(ext)
        or VIDEO_TYPES.get(ext)
        or DOCUMENT_TYPES.get(ext)
        or "application/octet-stream"
    )


async def _store(file: UploadFile, upload_type: str) -> UploadResponse:
    if not file.filename:
        raise HTTPException(status_code=400, detail="No filename provided")

    settings = get_settings()
    contents = await file.read()
    size = len(contents)

    max_bytes = settings.MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if size > max_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"File size exceeds {settings.MAX_UPLOAD_SIZE_MB}MB limit",
        )

    mime_type = _mime_for(file.filename)
    if mime_type == "application/octet-stream":
        raise HTTPException(
            status_code=415,
            detail=f"Unsupported file type: {Path(file.filename).suffix or 'unknown'}",
        )

    upload_id = str(uuid.uuid4())
    stamp = datetime.now(timezone.utc)
    record = {
        "id": upload_id,
        "filename": f"{upload_id}{Path(file.filename).suffix}",
        "original_filename": file.filename,
        "file_size": size,
        "mime_type": mime_type,
        "upload_type": upload_type,
        "status": "pending",
        "created_at": stamp,
        "updated_at": stamp,
    }
    UPLOADS[upload_id] = record
    return UploadResponse(**record)


@router.post("/api/v1/upload/document", response_model=UploadResponse)
async def upload_document(file: UploadFile = File(...)) -> UploadResponse:
    """Upload a document image or PDF."""
    return await _store(file, "document")


@router.post("/api/v1/upload/video", response_model=UploadResponse)
async def upload_video(file: UploadFile = File(...)) -> UploadResponse:
    """Upload a video KYC recording."""
    return await _store(file, "video")
