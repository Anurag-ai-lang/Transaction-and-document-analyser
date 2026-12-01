"""Merchant research and lookup endpoints."""

from fastapi import APIRouter

from app.schemas import (
    MerchantInfoRequest,
    MerchantInfoResponse,
    MerchantResearchRequest,
    MerchantResearchResponse,
    NewsMentionSchema,
    ReviewSchema,
    SocialProfileSchema,
)
from app.services.merchant_research_service import MerchantResearchService

router = APIRouter()


@router.post("/api/v1/research/merchant", response_model=MerchantResearchResponse)
async def research_merchant(request: MerchantResearchRequest) -> MerchantResearchResponse:
    """Research a merchant by name and return a business intelligence profile."""
    result = MerchantResearchService.research(request.business_name)

    return MerchantResearchResponse(
        business_name=result.business_name,
        legal_name=result.legal_name,
        location=result.location,
        city=result.city,
        state=result.state,
        country=result.country,
        pincode=result.pincode,
        category=result.category,
        sub_category=result.sub_category,
        founded_year=result.founded_year,
        website=result.website,
        phone=result.phone,
        email=result.email,
        gst_number=result.gst_number,
        pan_number=result.pan_number,
        cin_number=result.cin_number,
        social_profiles=[
            SocialProfileSchema(
                platform=s.platform,
                url=s.url,
                handle=s.handle,
                followers=s.followers,
                verified=s.verified,
            )
            for s in result.social_profiles
        ],
        reviews=[
            ReviewSchema(
                source=r.source,
                rating=r.rating,
                total_reviews=r.total_reviews,
                summary=r.summary,
            )
            for r in result.reviews
        ],
        overall_rating=result.overall_rating,
        web_presence_score=result.web_presence_score,
        risk_flags=result.risk_flags,
        news_mentions=[
            NewsMentionSchema(
                title=n["title"], source=n["source"], date=n["date"], url=n["url"]
            )
            for n in result.news_mentions
        ],
        similar_businesses=result.similar_businesses,
    )


@router.post("/api/v1/merchant/info", response_model=MerchantInfoResponse)
async def get_merchant_info(request: MerchantInfoRequest) -> MerchantInfoResponse:
    """Quick business details lookup by merchant name."""
    result = MerchantResearchService.research(request.name)

    return MerchantInfoResponse(
        business_name=result.business_name,
        legal_name=result.legal_name,
        location=result.location,
        city=result.city,
        state=result.state,
        country=result.country,
        pincode=result.pincode,
        category=result.category,
        sub_category=result.sub_category,
        founded_year=result.founded_year,
        website=result.website,
        phone=result.phone,
        email=result.email,
        gst_number=result.gst_number,
        pan_number=result.pan_number,
        cin_number=result.cin_number,
        web_presence_score=result.web_presence_score,
        overall_rating=result.overall_rating,
    )
