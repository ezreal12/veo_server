"""
VEO Server - Configuration Management

환경 변수 및 설정 관리를 위한 모듈
Pydantic Settings를 사용하여 타입 안전성 보장
"""

from typing import Optional
from pydantic import Field
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """Application Settings - 환경 변수에서 로드"""

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=True,
        extra="ignore"
    )

    APP_NAME: str = "VEO Server"
    APP_ENV: str = "development"
    APP_DEBUG: bool = True
    APP_VERSION: str = "1.0.0"

    HOST: str = "0.0.0.0"
    PORT: int = 8000

    POSTGRES_HOST: str = "localhost"
    POSTGRES_PORT: int = 5432
    POSTGRES_DB: str = "veo_db"
    POSTGRES_USER: str = "postgres"
    POSTGRES_PASSWORD: str

    DATABASE_URL: Optional[str] = None

    REDIS_HOST: str = "localhost"
    REDIS_PORT: int = 6379
    REDIS_DB: int = 0
    REDIS_PASSWORD: str = ""
    REDIS_URL: Optional[str] = None

    JWT_SECRET_KEY: str
    JWT_ALGORITHM: str = "HS256"
    ACCESS_TOKEN_EXPIRE_MINUTES: int = 15
    REFRESH_TOKEN_EXPIRE_DAYS: int = 7

    BCRYPT_ROUNDS: int = 12

    GOOGLE_VEO_API_KEY: str = ""
    GOOGLE_VEO_BASE_URL: str = "https://api.google.com/veo/v1"

    OPENAI_API_KEY: str = ""
    OPENAI_BASE_URL: str = "https://api.openai.com/v1"

    STRIPE_SECRET_KEY: str = ""
    STRIPE_PUBLISHABLE_KEY: str = ""
    STRIPE_WEBHOOK_SECRET: str = ""

    PAYMENT_SUCCESS_URL: str = "http://localhost:3000/payment/success"
    PAYMENT_CANCEL_URL: str = "http://localhost:3000/payment/cancel"

    CORS_ORIGINS: str = "http://localhost:3000,http://localhost:8000"
    CORS_ALLOW_CREDENTIALS: bool = True

    RATE_LIMIT_LOGIN: str = "10/minute"
    RATE_LIMIT_VIDEO_GENERATION: str = "5/minute"
    RATE_LIMIT_GENERAL: str = "100/minute"
    RATE_LIMIT_ADMIN: str = "50/minute"

    CELERY_BROKER_URL: str = "redis://localhost:6379/1"
    CELERY_RESULT_BACKEND: str = "redis://localhost:6379/2"

    LOG_LEVEL: str = "INFO"
    LOG_FORMAT: str = "json"
    LOG_FILE_PATH: str = "/var/log/veo_server/app.log"

    SECRET_KEY: str = "test_secret_key_for_testing_only_make_it_longer_at_least_32_chars_long"

    SMTP_HOST: str = "smtp.gmail.com"
    SMTP_PORT: int = 587
    SMTP_USER: str = ""
    SMTP_PASSWORD: str = ""
    SMTP_FROM_EMAIL: str = "noreply@veoserver.com"
    SMTP_FROM_NAME: str = "VEO Server"

    STORAGE_TYPE: str = "local"
    STORAGE_LOCAL_PATH: str = "/var/veo_server/storage"
    STORAGE_S3_BUCKET: str = "veo-server-videos"
    STORAGE_S3_REGION: str = "us-east-1"
    AWS_ACCESS_KEY_ID: str = ""
    AWS_SECRET_ACCESS_KEY: str = ""

    VIDEO_EXPIRY_DAYS: int = 30
    VIDEO_NOTIFICATION_DAYS_BEFORE_EXPIRY: int = 7
    VIDEO_CLEANUP_INTERVAL_HOURS: int = 24

    ADMIN_EMAIL: str = "admin@veoserver.com"
    ADMIN_DEFAULT_PASSWORD: str = "ChangeThisPassword123!"

    ENABLE_2FA: bool = False
    ENABLE_EMAIL_VERIFICATION: bool = False
    ENABLE_RATE_LIMITING: bool = True
    ENABLE_AUDIT_LOGGING: bool = True

    SENTRY_DSN: str = ""
    PROMETHEUS_ENABLED: bool = False

    TEST_DATABASE_URL: Optional[str] = None

    @property
    def db_url(self) -> str:
        """데이터베이스 URL 생성"""
        if self.DATABASE_URL:
            return self.DATABASE_URL
        return (
            f"postgresql+asyncpg://{self.POSTGRES_USER}:{self.POSTGRES_PASSWORD}"
            f"@{self.POSTGRES_HOST}:{self.POSTGRES_PORT}/{self.POSTGRES_DB}"
        )

    @property
    def redis_url_computed(self) -> str:
        """Redis URL 생성"""
        if self.REDIS_URL:
            return self.REDIS_URL
        auth = f":{self.REDIS_PASSWORD}@" if self.REDIS_PASSWORD else ""
        return f"redis://{auth}{self.REDIS_HOST}:{self.REDIS_PORT}/{self.REDIS_DB}"

    @property
    def cors_origins_list(self) -> list[str]:
        """CORS allowed origins list"""
        return [origin.strip() for origin in self.CORS_ORIGINS.split(",")]


settings = Settings()
