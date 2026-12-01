"""Transaction analysis endpoint."""

import tempfile
import uuid
from pathlib import Path

from fastapi import APIRouter, File, HTTPException, UploadFile

from app.config import get_settings
from app.schemas import (
    MerchantIdAnalysisRequest,
    MerchantIdAnalysisResponse,
    TransactionAnalysisResponse,
)
from app.services.merchant_id_analyzer import analyze_merchant_id
from app.services.transaction_analyzer import TransactionAnalyzer

router = APIRouter()

ALLOWED_EXTENSIONS = {".csv", ".xlsx", ".xls", ".txt"}


@router.post("/api/v1/analyze/transactions", response_model=TransactionAnalysisResponse)
async def analyze_transactions(file: UploadFile = File(...)) -> TransactionAnalysisResponse:
    """Upload a CSV/Excel file of transactions and receive risk metrics."""
    if not file.filename:
        raise HTTPException(status_code=400, detail="No filename provided")

    ext = Path(file.filename).suffix.lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=415,
            detail=f"File type {ext} not allowed. Supported: {', '.join(sorted(ALLOWED_EXTENSIONS))}",
        )

    contents = await file.read()
    max_bytes = get_settings().MAX_UPLOAD_SIZE_MB * 1024 * 1024
    if len(contents) > max_bytes:
        raise HTTPException(
            status_code=413,
            detail=f"File size exceeds {get_settings().MAX_UPLOAD_SIZE_MB}MB limit",
        )

    with tempfile.NamedTemporaryFile(suffix=ext, delete=False) as handle:
        handle.write(contents)
        temp_path = Path(handle.name)

    try:
        result = TransactionAnalyzer.analyze(temp_path, ext)
    except Exception as exc:
        raise HTTPException(status_code=422, detail=f"Analysis failed: {exc}") from exc
    finally:
        temp_path.unlink(missing_ok=True)

    return TransactionAnalysisResponse(
        upload_id=str(uuid.uuid4()),
        filename=file.filename,
        file_size=len(contents),
        **result,
    )


@router.post("/api/v1/analyze/merchant", response_model=MerchantIdAnalysisResponse)
async def analyze_merchant(request: MerchantIdAnalysisRequest) -> MerchantIdAnalysisResponse:
    """Run the 20-point onboarding checklist for a merchant ID.

    Demo build: the checklist outcome is derived from the ID, not from live
    merchant data.
    """
    return analyze_merchant_id(request.merchant_id)
