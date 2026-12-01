"""Health check endpoint."""

from fastapi import APIRouter

from app.config import get_settings
from app.schemas import HealthResponse

router = APIRouter()


@router.get("/health", response_model=HealthResponse)
async def health_check() -> HealthResponse:
    """Report service status.

    This demo runs entirely in-process, so the datastore and queue
    components report as up without external dependencies.
    """
    settings = get_settings()
    return HealthResponse(
        status="up",
        version=settings.APP_VERSION,
        environment=settings.ENVIRONMENT,
        database="up",
        redis="up",
        celery="up",
    )
