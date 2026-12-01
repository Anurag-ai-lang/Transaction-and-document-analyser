"""Application settings.

Every value here is safe to commit: the demo makes no outbound calls and
holds no credentials.
"""

from functools import lru_cache

from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore",
    )

    APP_NAME: str = "merchant-onboarding-risk"
    APP_VERSION: str = "1.0.0"
    ENVIRONMENT: str = "demo"
    LOG_LEVEL: str = "INFO"
    DEBUG: bool = True

    MAX_UPLOAD_SIZE_MB: int = 50

    # Risk bands: below LOW is pass, below HIGH is review, above is fail.
    OVERALL_RISK_THRESHOLD_LOW: float = 30.0
    OVERALL_RISK_THRESHOLD_HIGH: float = 70.0


@lru_cache
def get_settings() -> Settings:
    return Settings()
