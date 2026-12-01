"""Merchant business research service.

Returns synthetic business intelligence for demo purposes. No external
calls are made: known demo names hit a fixed fixture set, everything else
is generated deterministically from the input name so repeated lookups of
the same business return the same profile.
"""

import random
from dataclasses import dataclass, field
from typing import Optional


@dataclass
class SocialProfile:
    platform: str
    url: str
    handle: str
    followers: Optional[int] = None
    verified: bool = False


@dataclass
class Review:
    source: str
    rating: float
    total_reviews: int
    summary: str


@dataclass
class BusinessResearchResult:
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
    social_profiles: list[SocialProfile] = field(default_factory=list)
    reviews: list[Review] = field(default_factory=list)
    overall_rating: float = 0.0
    web_presence_score: int = 0
    risk_flags: list[str] = field(default_factory=list)
    news_mentions: list[dict[str, str]] = field(default_factory=list)
    similar_businesses: list[str] = field(default_factory=list)


# Fictional demo fixtures. These are invented businesses, not real companies:
# no real entity's registration numbers appear anywhere in this project.
DEMO_BUSINESSES: dict[str, dict] = {
    "acme traders": {
        "legal_name": "Acme Traders Private Limited",
        "location": "Plot 14, MIDC Industrial Area, Andheri East",
        "city": "Mumbai",
        "state": "Maharashtra",
        "pincode": "400093",
        "category": "Retail / E-commerce",
        "sub_category": "B2B Distribution",
        "founded_year": 2016,
        "website": "https://www.acmetraders.example.com",
        "phone": "+91-22-4000-1200",
        "email": "contact@acmetraders.example.com",
        "gst": "27AAAAA0000A1Z5",
        "pan": "AAAAA0000A",
        "cin": "U51900MH2016PTC000000",
        "socials": [
            {"platform": "LinkedIn", "handle": "acme-traders", "followers": 4200, "verified": False},
            {"platform": "Facebook", "handle": "acmetraders", "followers": 8800, "verified": False},
        ],
        "reviews": [
            {"source": "Google", "rating": 4.1, "total_reviews": 340, "summary": "Reliable wholesale supplier. Order fulfilment is consistent, though delivery timelines slip during festival season."},
            {"source": "Justdial", "rating": 3.8, "total_reviews": 96, "summary": "Competitive pricing on bulk orders. A few buyers mention difficulty reaching support."},
        ],
        "news": [
            {"title": "Acme Traders opens second distribution hub", "source": "Trade Weekly", "date": "2025-02-11", "url": "#"},
        ],
        "similar": ["Northline Supplies", "Vertex Distributors", "Kaveri Wholesale"],
        "risk_flags": [],
    },
    "sunrise foods": {
        "legal_name": "Sunrise Foods & Beverages Private Limited",
        "location": "22 Anna Salai, Guindy",
        "city": "Chennai",
        "state": "Tamil Nadu",
        "pincode": "600032",
        "category": "Food & Beverage",
        "sub_category": "Packaged Foods",
        "founded_year": 2012,
        "website": "https://www.sunrisefoods.example.com",
        "phone": "+91-44-4000-8800",
        "email": "hello@sunrisefoods.example.com",
        "gst": "33BBBBB1111B1Z3",
        "pan": "BBBBB1111B",
        "cin": "U15400TN2012PTC111111",
        "socials": [
            {"platform": "Instagram", "handle": "@sunrisefoods", "followers": 21500, "verified": True},
            {"platform": "LinkedIn", "handle": "sunrise-foods", "followers": 3100, "verified": False},
        ],
        "reviews": [
            {"source": "Google", "rating": 4.4, "total_reviews": 1240, "summary": "Strong local brand recognition. Customers consistently praise product quality and packaging."},
            {"source": "Trustpilot", "rating": 3.9, "total_reviews": 210, "summary": "Mostly positive. Occasional complaints about subscription cancellations."},
        ],
        "news": [
            {"title": "Sunrise Foods expands into ready-to-eat segment", "source": "Retail India", "date": "2025-04-02", "url": "#"},
            {"title": "Sunrise Foods raises growth round", "source": "Startup Ledger", "date": "2024-11-19", "url": "#"},
        ],
        "similar": ["GreenLeaf Provisions", "Harvest Table Co", "Daily Crate"],
        "risk_flags": [],
    },
    "northline supplies": {
        "legal_name": "Northline Supplies LLP",
        "location": "Unit 7, Okhla Industrial Estate Phase III",
        "city": "Delhi",
        "state": "Delhi",
        "pincode": "110020",
        "category": "Logistics / Delivery",
        "sub_category": "Warehousing & Fulfilment",
        "founded_year": 2019,
        "website": "https://www.northlinesupplies.example.com",
        "phone": "+91-11-4000-3300",
        "email": "ops@northlinesupplies.example.com",
        "gst": "07CCCCC2222C1Z8",
        "pan": "CCCCC2222C",
        "cin": "AAB0000LLP2019PTC222222",
        "socials": [
            {"platform": "LinkedIn", "handle": "northline-supplies", "followers": 1450, "verified": False},
        ],
        "reviews": [
            {"source": "Google", "rating": 2.9, "total_reviews": 78, "summary": "Mixed feedback. Several merchants report missed SLA windows and inconsistent tracking updates."},
            {"source": "Trustpilot", "rating": 2.4, "total_reviews": 41, "summary": "Recurring complaints about damaged goods and slow claim resolution."},
        ],
        "news": [],
        "similar": ["Vertex Distributors", "BlueRoute Logistics", "Cargomate"],
        "risk_flags": [
            "Low customer rating across platforms",
            "Recent negative sentiment around claim handling",
        ],
    },
}


class MerchantResearchService:
    """Look up business intelligence for a merchant name."""

    @staticmethod
    def _synthetic(name: str) -> dict:
        """Build a deterministic profile for an unknown business name."""
        rng = random.Random(name.lower().strip())

        categories = [
            "Retail / E-commerce", "Food & Beverage", "Technology / SaaS",
            "Financial Services", "Healthcare", "Education / EdTech",
            "Logistics / Delivery", "Real Estate", "Manufacturing",
            "Travel / Hospitality", "Media / Entertainment", "Consulting",
        ]
        places = [
            ("Mumbai", "Maharashtra", "400001"),
            ("Bangalore", "Karnataka", "560001"),
            ("Delhi", "Delhi", "110001"),
            ("Hyderabad", "Telangana", "500001"),
            ("Chennai", "Tamil Nadu", "600001"),
            ("Pune", "Maharashtra", "411001"),
            ("Kolkata", "West Bengal", "700001"),
            ("Ahmedabad", "Gujarat", "380001"),
        ]

        city, state, pincode = rng.choice(places)
        rating = round(rng.uniform(2.4, 4.8), 1)
        web_score = rng.randint(20, 85)
        slug = name.lower().replace(" ", "")

        risk_flags: list[str] = []
        if rating < 3.0:
            risk_flags.append("Low customer rating across platforms")
        if web_score < 40:
            risk_flags.append("Limited web presence - verify legitimacy")
        if rng.random() < 0.2:
            risk_flags.append("Recent negative news mentions")

        socials = [
            {
                "platform": platform,
                "handle": f"@{slug}",
                "followers": rng.randint(500, 250000),
                "verified": rng.random() < 0.3,
            }
            for platform in ("Instagram", "Twitter", "Facebook", "LinkedIn")
            if rng.random() < 0.7
        ]

        sources = ["Google", "Trustpilot", "Justdial", "Facebook"]
        reviews = [
            {
                "source": source,
                "rating": round(min(max(rating + rng.uniform(-0.5, 0.5), 1.0), 5.0), 1),
                "total_reviews": rng.randint(10, 5000),
                "summary": f"{name} shows mixed feedback on {source}. " + rng.choice([
                    "Customers appreciate the service quality.",
                    "Some users report delays in fulfilment.",
                    "Value for money is frequently mentioned.",
                    "Customer support responsiveness needs improvement.",
                    "Product quality is consistently praised.",
                ]),
            }
            for source in sources[: rng.randint(2, 4)]
        ]

        return {
            "legal_name": f"{name.title()} Private Limited",
            "location": f"{rng.randint(1, 200)} Main Road, Sector {rng.randint(1, 50)}",
            "city": city,
            "state": state,
            "pincode": pincode,
            "category": rng.choice(categories),
            "sub_category": rng.choice(["B2B", "B2C", "D2C", "Marketplace"]),
            "founded_year": rng.randint(2010, 2023),
            "website": f"https://www.{slug}.example.com",
            "phone": f"+91-{rng.randint(70000, 99999)}-{rng.randint(10000, 99999)}",
            "email": f"info@{slug}.example.com",
            # Unknown businesses have no verified registration data.
            "gst": None,
            "pan": None,
            "cin": None,
            "socials": socials,
            "reviews": reviews,
            "news": [],
            "similar": [f"{name.title()} Group {i}" for i in range(1, 3)],
            "risk_flags": risk_flags,
            "overall_rating": rating,
            "web_score": web_score,
        }

    @classmethod
    def research(cls, business_name: str) -> BusinessResearchResult:
        key = business_name.lower().strip()
        if key in DEMO_BUSINESSES:
            data = DEMO_BUSINESSES[key]
        else:
            data = cls._synthetic(business_name)

        social_profiles = [
            SocialProfile(
                platform=s["platform"],
                url=f"https://{s['platform'].lower()}.example.com/{s['handle'].lstrip('@')}",
                handle=s["handle"],
                followers=s.get("followers"),
                verified=s.get("verified", False),
            )
            for s in data.get("socials", [])
        ]

        reviews = [
            Review(
                source=r["source"],
                rating=r["rating"],
                total_reviews=r["total_reviews"],
                summary=r["summary"],
            )
            for r in data.get("reviews", [])
        ]

        if data.get("overall_rating") is not None:
            overall_rating = data["overall_rating"]
        elif reviews:
            overall_rating = round(sum(r.rating for r in reviews) / len(reviews), 1)
        else:
            overall_rating = 0.0

        web_score = data.get("web_score", min(50 + len(social_profiles) * 10, 100))

        return BusinessResearchResult(
            business_name=business_name.title(),
            legal_name=data.get("legal_name"),
            location=data.get("location", "Not available"),
            city=data.get("city", "Unknown"),
            state=data.get("state", "Unknown"),
            pincode=data.get("pincode"),
            category=data.get("category", "Unknown"),
            sub_category=data.get("sub_category", ""),
            founded_year=data.get("founded_year"),
            website=data.get("website"),
            phone=data.get("phone"),
            email=data.get("email"),
            gst_number=data.get("gst"),
            pan_number=data.get("pan"),
            cin_number=data.get("cin"),
            social_profiles=social_profiles,
            reviews=reviews,
            overall_rating=overall_rating,
            web_presence_score=web_score,
            risk_flags=data.get("risk_flags", []),
            news_mentions=data.get("news", []),
            similar_businesses=data.get("similar", []),
        )
