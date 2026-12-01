"""Request and response models for the merchant onboarding risk API."""

from datetime import datetime
from typing import Any, Optional

from pydantic import BaseModel, Field


# ---------------------------------------------------------------------------
# Upload
# ---------------------------------------------------------------------------


class UploadResponse(BaseModel):
    id: str
    filename: str
    original_filename: str
    file_size: int
    mime_type: str
    upload_type: str
    status: str
    created_at: datetime
    updated_at: Optional[datetime] = None


# ---------------------------------------------------------------------------
# Verification
# ---------------------------------------------------------------------------


class DocumentVerificationRequest(BaseModel):
    expected_document_type: Optional[str] = None
    expected_name: Optional[str] = None
    expected_pan: Optional[str] = None
    expected_aadhaar: Optional[str] = None
    expected_gst: Optional[str] = None


class FaceVerificationRequest(BaseModel):
    enable_challenge_response: bool = True
    challenge_type: Optional[str] = None


class VerificationJobResponse(BaseModel):
    id: str
    upload_id: str
    job_type: str
    status: str
    started_at: Optional[datetime] = None
    completed_at: Optional[datetime] = None
    error_message: Optional[str] = None
    created_at: datetime


class VerificationResultResponse(BaseModel):
    id: str
    job_id: str
    document_risk_score: Optional[float] = None
    face_risk_score: Optional[float] = None
    data_consistency_risk_score: Optional[float] = None
    overall_risk_score: Optional[float] = None
    risk_decision: Optional[str] = None
    details: dict[str, Any] = Field(default_factory=dict)
    ocr_text: Optional[str] = None
    ocr_extracted_data: dict[str, Any] = Field(default_factory=dict)
    is_document_forged: Optional[bool] = None
    is_deepfake: Optional[bool] = None
    is_liveness_passed: Optional[bool] = None
    created_at: datetime


class HealthResponse(BaseModel):
    status: str
    version: str
    environment: str
    database: str
    redis: str
    celery: str


# ---------------------------------------------------------------------------
# Merchant research
# ---------------------------------------------------------------------------


class SocialProfileSchema(BaseModel):
    platform: str
    url: str
    handle: str
    followers: Optional[int] = None
    verified: bool = False


class ReviewSchema(BaseModel):
    source: str
    rating: float
    total_reviews: int
    summary: str


class NewsMentionSchema(BaseModel):
    title: str
    source: str
    date: str
    url: str


class MerchantResearchRequest(BaseModel):
    business_name: str = Field(..., min_length=2, max_length=200)


class MerchantResearchResponse(BaseModel):
    business_name: str
    legal_name: Optional[str] = None
    location: str = ""
    city: str = ""
    state: str = ""
    country: str = "India"
    pincode: Optional[str] = None
    category: str = ""
    sub_category: str = ""
    founded_year: Optional[int] = None
    website: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    gst_number: Optional[str] = None
    pan_number: Optional[str] = None
    cin_number: Optional[str] = None
    social_profiles: list[SocialProfileSchema] = Field(default_factory=list)
    reviews: list[ReviewSchema] = Field(default_factory=list)
    overall_rating: float = 0.0
    web_presence_score: int = 0
    risk_flags: list[str] = Field(default_factory=list)
    news_mentions: list[NewsMentionSchema] = Field(default_factory=list)
    similar_businesses: list[str] = Field(default_factory=list)


class MerchantInfoRequest(BaseModel):
    name: str = Field(..., min_length=2, max_length=200)


class MerchantInfoResponse(BaseModel):
    business_name: str
    legal_name: Optional[str] = None
    location: str = ""
    city: str = ""
    state: str = ""
    country: str = "India"
    pincode: Optional[str] = None
    category: str = ""
    sub_category: str = ""
    founded_year: Optional[int] = None
    website: Optional[str] = None
    phone: Optional[str] = None
    email: Optional[str] = None
    gst_number: Optional[str] = None
    pan_number: Optional[str] = None
    cin_number: Optional[str] = None
    web_presence_score: int = 0
    overall_rating: float = 0.0


# ---------------------------------------------------------------------------
# Transaction analysis
# ---------------------------------------------------------------------------


class FileSummarySchema(BaseModel):
    total_transactions: int
    columns: list[str]
    amount_column_detected: bool
    date_column_detected: bool
    missing_amount_rows: Optional[int] = None


class VolumeAnalysisSchema(BaseModel):
    available: bool
    date_range: Optional[dict[str, str]] = None
    total_days: Optional[int] = None
    avg_daily_transactions: Optional[float] = None
    max_daily_transactions: Optional[int] = None
    min_daily_transactions: Optional[int] = None
    peak_day: Optional[str] = None
    days_with_zero_txns: Optional[int] = None


class AmountAnalysisSchema(BaseModel):
    available: bool
    total_volume: Optional[float] = None
    avg_transaction: Optional[float] = None
    median_transaction: Optional[float] = None
    max_transaction: Optional[float] = None
    min_transaction: Optional[float] = None
    std_dev: Optional[float] = None
    transaction_count: Optional[int] = None
    percentile_95: Optional[float] = None
    percentile_99: Optional[float] = None


class SuspiciousPatternSchema(BaseModel):
    flag: bool
    percentage: Optional[float] = None
    max_repeats: Optional[int] = None
    count: Optional[int] = None
    description: Optional[str] = None


class SuspiciousPatternsSchema(BaseModel):
    round_amount_concentration: SuspiciousPatternSchema
    duplicate_amounts: SuspiciousPatternSchema
    rapid_fire: SuspiciousPatternSchema


class TimeSeriesSchema(BaseModel):
    available: bool
    off_hours_percentage: Optional[float] = None
    peak_hour: Optional[int] = None
    peak_hour_volume: Optional[int] = None
    off_hours_flag: Optional[bool] = None


class CustomerConcentrationSchema(BaseModel):
    available: bool
    unique_customers: Optional[int] = None
    top_5_customer_percentage: Optional[float] = None
    top_1_customer_percentage: Optional[float] = None
    concentration_flag: Optional[bool] = None
    concentration_risk: Optional[str] = None


class RefundAnalysisSchema(BaseModel):
    available: bool
    refund_count: Optional[int] = None
    refund_percentage: Optional[float] = None
    refund_total_amount: Optional[float] = None
    refund_risk: Optional[str] = None
    refund_flag: Optional[bool] = None


class TransactionAnalysisResponse(BaseModel):
    upload_id: str
    filename: str
    file_size: int
    file_summary: FileSummarySchema
    volume_analysis: VolumeAnalysisSchema
    amount_analysis: AmountAnalysisSchema
    risk_flags: list[str] = Field(default_factory=list)
    suspicious_patterns: SuspiciousPatternsSchema
    time_series: TimeSeriesSchema
    customer_concentration: CustomerConcentrationSchema
    refund_analysis: RefundAnalysisSchema


# ---------------------------------------------------------------------------
# Merchant ID analysis
# ---------------------------------------------------------------------------


class MerchantChecklistItem(BaseModel):
    item_number: int
    label: str
    value: str
    status: str  # pass, fail, review or na
    risk_note: str = ""


class MerchantIdAnalysisRequest(BaseModel):
    merchant_id: str = Field(..., min_length=1, max_length=100)


class MerchantIdAnalysisResponse(BaseModel):
    merchant_id: str
    merchant_name: str
    checklist: list[MerchantChecklistItem]
    risk_score: int = Field(..., ge=0, le=100)
    risk_level: str  # LOW, MEDIUM or HIGH
    ai_explanation: str
    summary: str
