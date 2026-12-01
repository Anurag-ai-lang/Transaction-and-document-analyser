"""Demo document and face analysers.

These stand in for the real ELA / noise / copy-move / OCR and liveness /
deepfake pipelines. Rather than running any model, each analyser derives a
stable pseudo-random score from a hash of the uploaded file, so the same
file always yields the same verdict and different files spread across the
pass / review / fail bands.

Swap these out for real implementations and the API contract is unchanged.
"""

import hashlib
from datetime import datetime, timezone


def _seed(*parts: str) -> int:
    """Stable integer seed from arbitrary strings."""
    digest = hashlib.sha256("|".join(parts).encode("utf-8")).hexdigest()
    return int(digest[:12], 16)


def _score(seed: int, salt: str, low: float, high: float) -> float:
    """Deterministic float in [low, high] derived from a seed."""
    h = hashlib.sha256(f"{seed}:{salt}".encode("utf-8")).hexdigest()
    frac = int(h[:8], 16) / 0xFFFFFFFF
    return round(low + frac * (high - low), 2)


def _pick(seed: int, salt: str, options: list[str]) -> str:
    h = hashlib.sha256(f"{seed}:{salt}".encode("utf-8")).hexdigest()
    return options[int(h[:8], 16) % len(options)]


# Plausible-looking but entirely fabricated document numbers. The formats are
# realistic so the UI renders sensibly; none of these correspond to real
# registrations.
_FAKE_PANS = ["AAAAA0000A", "BBBBB1111B", "CCCCC2222C", "DDDDD3333D"]
_FAKE_AADHAARS = ["2000 0000 0001", "3000 0000 0002", "4000 0000 0003"]
_FAKE_GSTS = ["27AAAAA0000A1Z5", "33BBBBB1111B1Z3", "07CCCCC2222C1Z8"]


def analyze_document(upload_id: str, expected_type: str | None) -> dict:
    """Produce a document verification result payload."""
    seed = _seed(upload_id, "document")

    ela = _score(seed, "ela", 0.0, 88.0)
    noise = _score(seed, "noise", 0.05, 0.95)
    copy_move = _score(seed, "copy_move", 0.0, 78.0)
    metadata_score = _score(seed, "metadata", 0.0, 70.0)
    edge_score = _score(seed, "edge", 0.0, 82.0)

    detected_type = expected_type or _pick(
        seed, "doctype", ["pan", "aadhaar", "gst_certificate"]
    )
    type_mismatch = bool(expected_type) and _score(seed, "mismatch", 0.0, 1.0) < 0.12

    copy_move_detected = copy_move > 55.0
    metadata_forgeries = []
    if metadata_score > 45.0:
        metadata_forgeries.append("editing software tag present")
    if metadata_score > 60.0:
        metadata_forgeries.append("EXIF timestamp inconsistency")

    qr_present = detected_type in ("aadhaar", "gst_certificate") and _score(
        seed, "qr", 0.0, 1.0
    ) > 0.25

    ocr_extracted: dict[str, list[str]] = {}
    if detected_type == "pan":
        ocr_extracted["pans"] = [_pick(seed, "pan", _FAKE_PANS)]
    elif detected_type == "aadhaar":
        ocr_extracted["aadhaars"] = [_pick(seed, "aadhaar", _FAKE_AADHAARS)]
    elif detected_type == "gst_certificate":
        ocr_extracted["gsts"] = [_pick(seed, "gst", _FAKE_GSTS)]
    if qr_present:
        ocr_extracted["qr_present"] = True

    document_risk = round(
        min(ela * 0.30 + noise * 100 * 0.20 + copy_move * 0.25 + edge_score * 0.25, 100.0),
        2,
    )
    consistency_risk = round(
        min((60.0 if type_mismatch else 5.0) + metadata_score * 0.35, 100.0), 2
    )
    overall = round(document_risk * 0.6 + consistency_risk * 0.4, 2)

    if overall < 30:
        decision = "pass"
    elif overall < 70:
        decision = "review"
    else:
        decision = "fail"

    details = {
        "ela": {"score": round(ela, 1)},
        "noise": {"noise_score": round(noise, 2)},
        "copy_move": {"copy_move_detected": copy_move_detected},
        "metadata": {"forgeries_detected": metadata_forgeries},
        "detected_document_type": detected_type,
        "document_type_mismatch": type_mismatch,
        "document_type_confidence": round(_score(seed, "conf", 0.72, 0.99), 2),
        "edge_artifact_score": round(edge_score, 1),
        "metadata_score": round(metadata_score, 1),
    }

    return {
        "document_risk_score": document_risk,
        "face_risk_score": None,
        "data_consistency_risk_score": consistency_risk,
        "overall_risk_score": overall,
        "risk_decision": decision,
        "details": details,
        "ocr_text": f"[demo OCR output for {detected_type}]",
        "ocr_extracted_data": ocr_extracted,
        "is_document_forged": overall >= 70,
        "is_deepfake": None,
        "is_liveness_passed": None,
    }


def analyze_face(upload_id: str, challenge_type: str | None) -> dict:
    """Produce a video KYC / liveness verification result payload."""
    seed = _seed(upload_id, "face")

    liveness = _score(seed, "liveness", 5.0, 95.0)
    deepfake = _score(seed, "deepfake", 0.0, 85.0)
    texture = _score(seed, "texture", 0.0, 75.0)

    blink_detected = liveness > 45.0
    liveness_passed = liveness > 50.0
    is_deepfake = deepfake > 60.0

    face_risk = round(min(deepfake * 0.6 + (100 - liveness) * 0.4, 100.0), 2)
    overall = face_risk

    if overall < 30:
        decision = "pass"
    elif overall < 70:
        decision = "review"
    else:
        decision = "fail"

    details = {
        "liveness": {"liveness_score": round(liveness, 1)},
        "deepfake": {"deepfake_score": round(deepfake, 1)},
        "texture": {"texture_score": round(texture, 1)},
        "blink_detected": blink_detected,
        "head_pose_variation": round(_score(seed, "pose", 2.0, 28.0), 1),
        "challenge_completed": liveness_passed,
        "challenge_type": challenge_type or "blink",
        "frames_analyzed": int(_score(seed, "frames", 90, 480)),
    }

    return {
        "document_risk_score": None,
        "face_risk_score": face_risk,
        "data_consistency_risk_score": None,
        "overall_risk_score": overall,
        "risk_decision": decision,
        "details": details,
        "ocr_text": None,
        "ocr_extracted_data": {},
        "is_document_forged": None,
        "is_deepfake": is_deepfake,
        "is_liveness_passed": liveness_passed,
    }


def now() -> datetime:
    return datetime.now(timezone.utc)
