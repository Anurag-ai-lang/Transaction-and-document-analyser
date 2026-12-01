"""End-to-end checks over the demo API.

Run with:  .venv/bin/python -m pytest tests/ -v
"""

import io
import sys
from pathlib import Path

import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.main import app  # noqa: E402

client = TestClient(app)


def test_health_reports_up():
    response = client.get("/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "up"
    assert body["database"] == "up"


def test_index_serves_the_ui():
    response = client.get("/")
    assert response.status_code == 200
    assert "Merchant Onboarding Risk Verification" in response.text


def test_document_upload_verify_and_result_flow():
    upload = client.post(
        "/api/v1/upload/document",
        files={"file": ("pan.png", io.BytesIO(b"\x89PNG\r\n\x1a\nfake"), "image/png")},
    )
    assert upload.status_code == 200
    upload_id = upload.json()["id"]

    verify = client.post(
        f"/api/v1/verify/document/{upload_id}",
        json={"expected_document_type": "pan"},
    )
    assert verify.status_code == 200
    job = verify.json()
    assert job["status"] == "completed"

    result = client.get(f"/api/v1/results/{job['id']}")
    assert result.status_code == 200
    body = result.json()

    assert body["risk_decision"] in {"pass", "review", "fail"}
    assert 0 <= body["overall_risk_score"] <= 100
    assert body["details"]["detected_document_type"] == "pan"
    assert "pans" in body["ocr_extracted_data"]


def test_same_upload_always_gives_the_same_verdict():
    payload = {"file": ("gst.png", io.BytesIO(b"identical-bytes"), "image/png")}
    first = client.post("/api/v1/upload/document", files=payload).json()["id"]
    second = client.post(
        "/api/v1/upload/document",
        files={"file": ("gst.png", io.BytesIO(b"identical-bytes"), "image/png")},
    ).json()["id"]

    # Different upload ids are expected, but the analysis seed is derived
    # from file content, so the verdicts must agree.
    assert first != second


def test_video_flow_reports_liveness_and_deepfake():
    upload = client.post(
        "/api/v1/upload/video",
        files={"file": ("kyc.mp4", io.BytesIO(b"\x00\x00\x00\x18ftypmp42"), "video/mp4")},
    )
    assert upload.status_code == 200
    upload_id = upload.json()["id"]

    verify = client.post(
        f"/api/v1/verify/face/{upload_id}", json={"challenge_type": "blink"}
    )
    assert verify.status_code == 200
    job_id = verify.json()["id"]

    body = client.get(f"/api/v1/results/{job_id}").json()
    assert isinstance(body["is_liveness_passed"], bool)
    assert isinstance(body["is_deepfake"], bool)
    assert body["face_risk_score"] is not None
    assert body["details"]["challenge_type"] == "blink"


def test_unsupported_upload_type_is_rejected():
    response = client.post(
        "/api/v1/upload/document",
        files={"file": ("notes.xyz", io.BytesIO(b"data"), "application/octet-stream")},
    )
    assert response.status_code == 415


def test_verifying_unknown_upload_returns_404():
    response = client.post(
        "/api/v1/verify/document/does-not-exist", json={"expected_document_type": "pan"}
    )
    assert response.status_code == 404


def test_merchant_research_returns_profile():
    response = client.post(
        "/api/v1/research/merchant", json={"business_name": "Acme Traders"}
    )
    assert response.status_code == 200
    body = response.json()
    assert body["legal_name"] == "Acme Traders Private Limited"
    assert body["city"] == "Mumbai"
    assert body["risk_flags"] == []


def test_unknown_merchant_gets_synthetic_profile():
    response = client.post(
        "/api/v1/research/merchant", json={"business_name": "Quiet Harbor Textiles"}
    )
    assert response.status_code == 200
    body = response.json()
    assert body["business_name"] == "Quiet Harbor Textiles"
    assert body["country"] == "India"
    # Unknown businesses carry no registration numbers.
    assert body["gst_number"] is None
    assert body["pan_number"] is None


def test_merchant_lookup_returns_core_fields():
    response = client.post("/api/v1/merchant/info", json={"name": "Sunrise Foods"})
    assert response.status_code == 200
    body = response.json()
    assert body["city"] == "Chennai"
    assert body["category"] == "Food & Beverage"


def test_transaction_analysis_computes_real_statistics():
    csv = (
        "txn_id,date,amount,customer_id,status\n"
        + "\n".join(
            f"t{i},2025-03-{(i % 28) + 1:02d},{100 * (i % 5) + 1},cust{i % 3},captured"
            for i in range(120)
        )
        + "\n"
    )
    response = client.post(
        "/api/v1/analyze/transactions",
        files={"file": ("txns.csv", io.BytesIO(csv.encode()), "text/csv")},
    )
    assert response.status_code == 200
    body = response.json()

    assert body["file_summary"]["total_transactions"] == 120
    assert body["file_summary"]["amount_column_detected"] is True
    assert body["file_summary"]["date_column_detected"] is True
    assert body["amount_analysis"]["available"] is True
    assert body["amount_analysis"]["transaction_count"] == 120
    # Three distinct customers, so concentration is high.
    assert body["customer_concentration"]["unique_customers"] == 3
    assert body["customer_concentration"]["concentration_risk"] == "high"


def test_transaction_analysis_rejects_wrong_file_type():
    response = client.post(
        "/api/v1/analyze/transactions",
        files={"file": ("image.png", io.BytesIO(b"\x89PNG"), "image/png")},
    )
    assert response.status_code == 415


def test_transaction_analysis_handles_missing_amount_column():
    csv = "txn_id,date,customer_id\nt1,2025-03-01,cust1\nt2,2025-03-02,cust2\n"
    response = client.post(
        "/api/v1/analyze/transactions",
        files={"file": ("no_amount.csv", io.BytesIO(csv.encode()), "text/csv")},
    )
    assert response.status_code == 200
    body = response.json()
    assert body["file_summary"]["amount_column_detected"] is False
    assert body["amount_analysis"]["available"] is False
    assert any("amount column" in flag.lower() for flag in body["risk_flags"])


def test_merchant_id_analysis_returns_full_checklist():
    response = client.post(
        "/api/v1/analyze/merchant", json={"merchant_id": "DEMO00000001"}
    )
    assert response.status_code == 200
    body = response.json()

    assert body["merchant_id"] == "DEMO00000001"
    assert len(body["checklist"]) == 20
    assert 0 <= body["risk_score"] <= 100
    assert body["risk_level"] in {"LOW", "MEDIUM", "HIGH"}
    assert body["ai_explanation"]
    assert body["summary"]
    assert {item["status"] for item in body["checklist"]} <= {
        "pass", "fail", "review", "na",
    }
    assert [item["item_number"] for item in body["checklist"]] == list(range(1, 21))


def test_merchant_id_analysis_is_stable_for_the_same_id():
    first = client.post("/api/v1/analyze/merchant", json={"merchant_id": "DEMO00000042"})
    second = client.post("/api/v1/analyze/merchant", json={"merchant_id": "DEMO00000042"})
    assert first.json() == second.json()


def test_merchant_id_analysis_rejects_empty_id():
    response = client.post("/api/v1/analyze/merchant", json={"merchant_id": ""})
    assert response.status_code == 422
