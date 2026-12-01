"""Verification and results endpoints.

Jobs are computed synchronously and stored in memory: this demo has no
Celery worker, so a job is created already in the "completed" state and
the frontend's polling loop picks the result up on its first tick.
"""

from datetime import datetime, timezone

from fastapi import APIRouter, HTTPException

from app.schemas import (
    DocumentVerificationRequest,
    FaceVerificationRequest,
    VerificationJobResponse,
    VerificationResultResponse,
)
from app.services import analyzer
from app.store import JOBS, RESULTS, UPLOADS

router = APIRouter()


def _job_response(job: dict) -> VerificationJobResponse:
    return VerificationJobResponse(**job)


def _result_response(result: dict) -> VerificationResultResponse:
    return VerificationResultResponse(**result)


@router.post("/api/v1/verify/document/{upload_id}", response_model=VerificationJobResponse)
async def verify_document(
    upload_id: str, request: DocumentVerificationRequest
) -> VerificationJobResponse:
    """Submit a document for forgery and data validation analysis."""
    upload = UPLOADS.get(upload_id)
    if not upload:
        raise HTTPException(status_code=404, detail="Upload not found")
    if upload["upload_type"] != "document":
        raise HTTPException(status_code=400, detail="Upload is not a document type")

    payload = analyzer.analyze_document(upload_id, request.expected_document_type)
    stamp = datetime.now(timezone.utc)

    job_id = f"job-{upload_id[:8]}"
    job = {
        "id": job_id,
        "upload_id": upload_id,
        "job_type": "document",
        "status": "completed",
        "started_at": stamp,
        "completed_at": stamp,
        "error_message": None,
        "created_at": stamp,
    }
    JOBS[job_id] = job
    RESULTS[job_id] = {
        "id": f"result-{upload_id[:8]}",
        "job_id": job_id,
        "created_at": stamp,
        **payload,
    }
    return _job_response(job)


@router.post("/api/v1/verify/face/{upload_id}", response_model=VerificationJobResponse)
async def verify_face(
    upload_id: str, request: FaceVerificationRequest
) -> VerificationJobResponse:
    """Submit a video for face liveness and deepfake analysis."""
    upload = UPLOADS.get(upload_id)
    if not upload:
        raise HTTPException(status_code=404, detail="Upload not found")
    if upload["upload_type"] not in ("video", "document"):
        raise HTTPException(status_code=400, detail="Invalid upload type for face verification")

    payload = analyzer.analyze_face(upload_id, request.challenge_type)
    stamp = datetime.now(timezone.utc)

    job_id = f"job-{upload_id[:8]}"
    job = {
        "id": job_id,
        "upload_id": upload_id,
        "job_type": "face",
        "status": "completed",
        "started_at": stamp,
        "completed_at": stamp,
        "error_message": None,
        "created_at": stamp,
    }
    JOBS[job_id] = job
    RESULTS[job_id] = {
        "id": f"result-{upload_id[:8]}",
        "job_id": job_id,
        "created_at": stamp,
        **payload,
    }
    return _job_response(job)


@router.get("/api/v1/jobs/{job_id}", response_model=VerificationJobResponse)
async def get_job(job_id: str) -> VerificationJobResponse:
    """Get verification job status."""
    job = JOBS.get(job_id)
    if not job:
        raise HTTPException(status_code=404, detail="Job not found")
    return _job_response(job)


@router.get("/api/v1/results/{job_id}", response_model=VerificationResultResponse)
async def get_result(job_id: str) -> VerificationResultResponse:
    """Get verification results by job ID."""
    result = RESULTS.get(job_id)
    if not result:
        raise HTTPException(status_code=404, detail="Verification result not found")
    return _result_response(result)
