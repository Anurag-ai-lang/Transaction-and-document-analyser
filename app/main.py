"""FastAPI application entry point.

Serves the merchant onboarding risk verification UI and its API. The
document, face and merchant-research endpoints return synthetic results;
transaction analysis computes real statistics over the uploaded file.
"""

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, JSONResponse
from fastapi.staticfiles import StaticFiles

from app.api import health, research, transactions, upload, verify
from app.config import get_settings

settings = get_settings()

app = FastAPI(
    title="Merchant Onboarding Risk Verification",
    version=settings.APP_VERSION,
    description=(
        "Document forgery, video KYC liveness and merchant risk checks "
        "for merchant onboarding. Demo build: analysis results are synthetic."
    ),
    docs_url="/docs",
    redoc_url="/redoc",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.exception_handler(Exception)
async def unhandled_exception_handler(request: Request, exc: Exception) -> JSONResponse:
    return JSONResponse(
        status_code=500,
        content={
            "error": "Internal server error",
            "detail": str(exc) if settings.DEBUG else None,
        },
    )


app.include_router(health.router, tags=["health"])
app.include_router(upload.router, tags=["upload"])
app.include_router(verify.router, tags=["verify"])
app.include_router(research.router, tags=["research"])
app.include_router(transactions.router, tags=["transactions"])


@app.get("/", include_in_schema=False)
async def index() -> FileResponse:
    return FileResponse("frontend/index.html")


app.mount("/frontend", StaticFiles(directory="frontend"), name="frontend")


if __name__ == "__main__":
    import uvicorn

    uvicorn.run("app.main:app", host="0.0.0.0", port=8000, reload=True)
