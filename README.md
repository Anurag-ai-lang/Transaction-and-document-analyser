# Merchant Onboarding Risk Verification

A web UI and API for checking merchant onboarding documents and merchant risk signals: PAN, Aadhaar and GST document verification, Video KYC liveness checks, merchant business research, and transaction pattern analysis.

This is a **demo build**. The document, face and merchant-research endpoints return synthetic results rather than running real ML models, and no external services are called. Transaction analysis computes real statistics over whatever file you upload.

## What it does

| Panel | Behaviour |
|---|---|
| PAN / Aadhaar / GST verification | Returns a risk verdict with a breakdown across error-level analysis, noise consistency, copy-move detection, metadata integrity and document-type matching |
| Video KYC (face liveness) | Returns liveness, deepfake and texture scores with a challenge result |
| Merchant Research | Returns a business profile: legal name, location, category, registration numbers, social presence, reviews, news mentions and risk flags |
| Merchant Information Lookup | The same profile, trimmed to core business details |
| Transaction Analysis | Reads a CSV/XLSX of transactions and reports volume, amount distribution, suspicious patterns, timing and customer concentration |

Risk verdicts fall into three bands: below 30 is **pass**, 30–70 is **review**, above 70 is **fail**.

## Running it

Requires Python 3.11 or newer.

```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```

Then open <http://localhost:8000>. The interactive API docs are at <http://localhost:8000/docs>.

## Deploying

The repo ships a [`render.yaml`](render.yaml) blueprint. On [Render](https://render.com):

1. **New → Blueprint**, pick this repo, apply.
2. Render runs `pip install -r requirements.txt` and starts
   `uvicorn app.main:app --host 0.0.0.0 --port $PORT`.
3. Health checks hit `/health`.

Every push to `main` redeploys automatically. On the free plan the service
sleeps after 15 minutes idle and takes ~30s to wake on the next request.

The app keeps uploads, jobs and results in memory, so a redeploy or a wake
from sleep clears them. That is intended for a demo.

## Tests

```bash
pip install pytest httpx
python -m pytest tests/ -v
```

The suite covers the upload → verify → result flow for both documents and video, merchant research for known and unknown businesses, transaction analysis against a generated CSV, and the error paths (unsupported file type, unknown upload ID).

## API

| Method | Path | Purpose |
|---|---|---|
| GET | `/health` | Service status |
| POST | `/api/v1/upload/document` | Upload a document image or PDF |
| POST | `/api/v1/upload/video` | Upload a Video KYC recording |
| POST | `/api/v1/verify/document/{upload_id}` | Submit a document for analysis |
| POST | `/api/v1/verify/face/{upload_id}` | Submit a video for liveness analysis |
| GET | `/api/v1/jobs/{job_id}` | Job status |
| GET | `/api/v1/results/{job_id}` | Verification result |
| POST | `/api/v1/research/merchant` | Full business research profile |
| POST | `/api/v1/merchant/info` | Core business details |
| POST | `/api/v1/analyze/transactions` | Analyse an uploaded transaction file |

Example:

```bash
curl -X POST http://localhost:8000/api/v1/upload/document -F "file=@pan_card.png"
curl -X POST http://localhost:8000/api/v1/verify/document/<upload_id> \
  -H "Content-Type: application/json" \
  -d '{"expected_document_type": "pan"}'
curl http://localhost:8000/api/v1/results/<job_id>
```

## Layout

```
app/
  main.py                 FastAPI app, serves the UI and mounts the routers
  config.py               Settings
  schemas.py              Request and response models
  store.py                In-memory upload/job/result store
  api/
    health.py             Health check
    upload.py             File upload
    verify.py             Verification jobs and results
    research.py           Merchant research and lookup
    transactions.py       Transaction analysis
  services/
    analyzer.py           Document and face verdicts
    merchant_research_service.py   Business profiles
    transaction_analyzer.py        Transaction statistics
frontend/
  index.html              The UI (single self-contained file)
tests/
  test_api.py             End-to-end API checks
```

## How the synthetic results work

`app/services/analyzer.py` derives a score from a SHA-256 hash of the upload's ID and salt, so the same file always produces the same verdict and different files spread across the pass / review / fail bands. Merchant profiles are the same idea: three fixed fixtures for demo names, and a deterministic generator for anything else.

To wire in real analysis, replace the functions in `app/services/analyzer.py` (and `merchant_research_service.py` for live research). The API contract in `app/schemas.py` stays as it is, so the UI needs no changes.

## Notes

- Uploads, jobs and results live in memory and are cleared on restart.
- Uploaded transaction files are written to a temporary path and deleted immediately after analysis.
- Every registration number in this repo is fictional. The three fixture businesses are invented, and generated profiles carry no GST, PAN or CIN at all.
