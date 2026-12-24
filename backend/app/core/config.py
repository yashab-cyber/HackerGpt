import secrets
from functools import lru_cache

from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8", extra="ignore")

    APP_NAME: str = "HackerGPT"
    APP_ENV: str = "development"
    APP_VERSION: str = "2.0.0"
    DEBUG: bool = False
    LOG_LEVEL: str = "INFO"

    SECRET_KEY: str = Field(default_factory=lambda: secrets.token_urlsafe(48))
    ENCRYPTION_KEY: str = ""

    DATABASE_URL: str = "sqlite+aiosqlite:///./hackergpt.db"

    REDIS_URL: str = ""
    CELERY_BROKER_URL: str = ""
    CELERY_RESULT_BACKEND: str = ""

    FRONTEND_URL: str = "http://localhost:3000"
    CORS_ORIGINS: str = "http://localhost:3000,http://127.0.0.1:3000"

    ACCESS_TOKEN_EXPIRE_MINUTES: int = 30
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7
    JWT_ALGORITHM: str = "HS256"
    ALLOW_REGISTRATION: bool = True

    LLM_PROVIDER: str = "none"  # openai | anthropic | openai_compatible | none
    LLM_MODEL: str = "gpt-4o-mini"
    LLM_BASE_URL: str = ""
    OPENAI_API_KEY: str = ""
    ANTHROPIC_API_KEY: str = ""

    NVD_API_KEY: str = ""
    NVD_API_BASE_URL: str = "https://services.nvd.nist.gov/rest/json/cves/2.0"
    CISA_KEV_URL: str = "https://www.cisa.gov/sites/default/files/feeds/known_exploited_vulnerabilities.json"

    STORAGE_BACKEND: str = "local"  # local | s3
    ARTIFACT_STORAGE_PATH: str = "./storage/artifacts"
    S3_BUCKET: str = ""
    S3_REGION: str = "us-east-1"
    S3_ENDPOINT_URL: str = ""
    AWS_ACCESS_KEY_ID: str = ""
    AWS_SECRET_ACCESS_KEY: str = ""

    EXECUTION_MODE: str = "local_restricted"  # local_restricted | docker_sandbox
    TOOL_DOCKER_IMAGE: str = "hackergpt-worker:latest"
    DEFAULT_TOOL_TIMEOUT_SECONDS: int = 120
    MAX_TOOL_TIMEOUT_SECONDS: int = 600
    ALLOW_LOCAL_TARGETS: bool = False
    MAX_REQUESTS_PER_TARGET_PER_MIN: int = 30
    API_RATE_LIMIT_PER_MIN: int = 240
    AUTH_RATE_LIMIT_PER_MIN: int = 20

    @property
    def cors_origins_list(self) -> list[str]:
        origins = [o.strip() for o in self.CORS_ORIGINS.split(",") if o.strip()]
        return origins or [self.FRONTEND_URL]

    @property
    def is_production(self) -> bool:
        return self.APP_ENV.lower() == "production"


@lru_cache
def get_settings() -> Settings:
    return Settings()
