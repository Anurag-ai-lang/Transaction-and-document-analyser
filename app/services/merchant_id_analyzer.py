"""Merchant ID checklist analysis.

Produces a 20-point onboarding checklist for a given merchant ID. Results
are synthetic: the checks are derived deterministically from the ID, so the
same ID always returns the same assessment.
"""

import hashlib

from app.schemas import MerchantChecklistItem, MerchantIdAnalysisResponse

# Each check is (label, value when passing, value when flagged).
# A deterministic hash decides the outcome for a given merchant ID.
CHECKS: list[tuple[str, str, str, str]] = [
    ("Merchant Details Present", "All required fields populated", "Address line missing", "fail"),
    ("Account Activated", "Account active for 14 months", "Account activated within last 30 days", "review"),
    ("Account Type", "Registered as Private Limited", "Registered as Proprietorship", "review"),
    ("Business Category", "Category declared: Retail / E-commerce", "Category not declared", "review"),
    ("Business Vintage", "Operating for over 3 years", "Operating for under 12 months", "review"),
    ("Website Reachable", "Website resolves and loads", "No website on record", "review"),
    ("Contact Details Verified", "Email and phone verified", "Phone number unverified", "review"),
    ("KYC Documents Submitted", "PAN, Aadhaar and GST on file", "GST certificate pending", "fail"),
    ("GST Registration Valid", "GSTIN format and state code valid", "GSTIN state code mismatch", "fail"),
    ("PAN Verification", "PAN format valid and name matched", "PAN name match below threshold", "review"),
    ("Bank Account Verified", "Penny-drop verification succeeded", "Bank verification pending", "review"),
    ("Settlement Cycle", "T+2 settlement configured", "Custom settlement cycle in use", "review"),
    ("Average Ticket Size", "Within expected band for category", "Ticket size well above category norm", "review"),
    ("Transaction Volume Trend", "Stable month over month", "Sharp volume spike in last 30 days", "fail"),
    ("Refund Rate", "Refund rate under 5%", "Refund rate above 15%", "fail"),
    ("Chargeback History", "No chargebacks on record", "Open chargeback case", "fail"),
    ("Customer Concentration", "Top 5 customers under 40% of volume", "Top 5 customers above 80% of volume", "review"),
    ("Off-Hours Activity", "Under 10% of volume outside business hours", "Over 30% of volume outside business hours", "review"),
    ("Velocity Check", "No abnormal transaction bursts", "Bursts above 3x daily average detected", "review"),
    ("Negative Balance Check", "Account balance is positive", "Account carries a negative balance", "fail"),
]

_WEIGHTS = {"fail": 12, "review": 4, "pass": 0, "na": 0}


def _roll(merchant_id: str, label: str) -> int:
    """Deterministic 0-99 value for a (merchant ID, check) pair."""
    digest = hashlib.sha256(f"{merchant_id.lower()}:{label}".encode("utf-8")).hexdigest()
    return int(digest[:8], 16) % 100


def analyze_merchant_id(merchant_id: str) -> MerchantIdAnalysisResponse:
    checklist: list[MerchantChecklistItem] = []

    for index, (label, pass_value, flag_value, flag_status) in enumerate(CHECKS, start=1):
        roll = _roll(merchant_id, label)

        if roll < 70:
            status, value, note = "pass", pass_value, ""
        elif roll < 88:
            status, value = "review", flag_value
            note = "Requires manual review before approval"
        else:
            status, value = flag_status, flag_value
            note = (
                "Requires manual review before approval"
                if flag_status == "review"
                else "Blocking issue - resolve before onboarding"
            )

        checklist.append(
            MerchantChecklistItem(
                item_number=index,
                label=label,
                value=value,
                status=status,
                risk_note=note,
            )
        )

    raw_score = sum(_WEIGHTS[item.status] for item in checklist)
    risk_score = min(int(round(raw_score)), 100)

    if risk_score < 30:
        risk_level = "LOW"
    elif risk_score < 70:
        risk_level = "MEDIUM"
    else:
        risk_level = "HIGH"

    failures = [i.label for i in checklist if i.status == "fail"]
    reviews = [i.label for i in checklist if i.status == "review"]

    if failures:
        explanation = (
            f"{len(failures)} blocking issue(s) found: {', '.join(failures)}. "
            f"A further {len(reviews)} check(s) need manual review. "
            "The merchant should not be onboarded until the blocking issues are resolved."
        )
    elif reviews:
        explanation = (
            f"No blocking issues, but {len(reviews)} check(s) need manual review: "
            f"{', '.join(reviews)}. Approve only after these are confirmed."
        )
    else:
        explanation = (
            "All 20 checks passed. The merchant profile is consistent with a "
            "low-risk onboarding with no outstanding flags."
        )

    summary = (
        f"Merchant {merchant_id} scored {risk_score}/100 ({risk_level}). "
        f"{sum(1 for i in checklist if i.status == 'pass')} passed, "
        f"{len(reviews)} flagged for review, {len(failures)} failed."
    )

    return MerchantIdAnalysisResponse(
        merchant_id=merchant_id,
        merchant_name=f"Demo Merchant {merchant_id[:6].upper()}",
        checklist=checklist,
        risk_score=risk_score,
        risk_level=risk_level,
        ai_explanation=explanation,
        summary=summary,
    )
