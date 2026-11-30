from pydantic import ValidationInfo, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", extra="ignore")

    app_env: str = "development"
    app_name: str = "SOHOZ.APP"
    api_prefix: str = "/api"

    mysql_host: str = "mysql"
    mysql_port: int = 3306
    mysql_user: str = "sohoz"
    mysql_password: str = "sohoz"
    mysql_database: str = "sohoz"

    redis_url: str = "redis://redis:6379/0"

    cors_origins: list[str] = [
        "http://localhost:3000",
        "http://127.0.0.1:3000",
    ]

    session_cookie_name: str = "sohoz_session"
    session_ttl_hours: int = 168
    session_secret: str = "dev-only-change-me-session-secret"

    # Fernet key (url-safe base64 32-byte). Dev default is generated for local only.
    credentials_fernet_key: str = "dev-only-fernet-key-replace-32b!!"

    otp_provider: str = "dev"
    otp_ttl_minutes: int = 10
    otp_max_attempts: int = 5

    private_storage_dir: str = "/data/private"
    media_storage_dir: str = "/data/media"
    signed_url_ttl_seconds: int = 300

    # memory = labeled MOCK in-process index; opensearch = real cluster
    search_backend: str = "memory"
    opensearch_url: str = "http://opensearch:9200"
    search_index_name: str = "sohoz-listings"

    bootstrap_admin_email: str = "admin@sohoz.local"
    bootstrap_admin_password: str = "ChangeMeAdmin1!"
    default_commission_rate_percent: str = "5.00"

    @field_validator("otp_provider")
    @classmethod
    def reject_dev_otp_in_production(cls, value: str, info: ValidationInfo) -> str:
        env = info.data.get("app_env", "development")
        if env == "production" and value == "dev":
            raise ValueError("OTP_PROVIDER=dev is forbidden when APP_ENV=production")
        return value

    @property
    def database_url(self) -> str:
        return (
            f"mysql+aiomysql://{self.mysql_user}:{self.mysql_password}"
            f"@{self.mysql_host}:{self.mysql_port}/{self.mysql_database}"
        )

    @property
    def database_url_sync(self) -> str:
        return (
            f"mysql+pymysql://{self.mysql_user}:{self.mysql_password}"
            f"@{self.mysql_host}:{self.mysql_port}/{self.mysql_database}"
        )

    @property
    def is_production(self) -> bool:
        return self.app_env == "production"


settings = Settings()
