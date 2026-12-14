from pathlib import Path, PurePosixPath, PureWindowsPath
from typing import Literal
from urllib.parse import urlsplit

from pydantic import Field, model_validator
from pydantic_settings import BaseSettings, SettingsConfigDict
from sqlalchemy.engine import URL, make_url
from sqlalchemy.exc import ArgumentError


class Settings(BaseSettings):
    app_name: str = "NexaWork"
    environment: str = "development"
    cors_origins: str = "http://localhost:3000"
    allowed_hosts: str = "localhost,127.0.0.1,testserver"
    redis_url: str = "redis://localhost:6379/0"
    email_provider: Literal["fake", "smtp"] = "fake"
    smtp_host: str = ""
    smtp_port: int = Field(default=587, ge=1, le=65535)
    smtp_username: str = ""
    smtp_password: str = ""
    smtp_from_email: str = ""
    smtp_from_name: str = "NexaWork"
    smtp_use_tls: bool = True
    smtp_use_ssl: bool = False
    smtp_timeout_seconds: int = Field(default=15, ge=1, le=120)

    rate_limit_max_attempts: int = Field(default=5, gt=0)
    rate_limit_window_seconds: int = Field(default=60, gt=0)
    rate_limit_ip_max_attempts: int = Field(default=30, gt=0)
    rate_limit_ip_window_seconds: int = Field(default=60, gt=0)

    attachments_enabled: bool = False
    storage_local_root: str = "./var/private-attachments"
    persistent_local_storage: bool = False
    attachment_max_bytes: int = Field(default=10485760, ge=1, le=52428800)
    attachment_max_per_message: int = Field(default=10, ge=1, le=10)
    attachment_max_drafts: int = Field(default=20, ge=1, le=100)
    attachment_org_daily_bytes: int = Field(default=1073741824, ge=10485760)
    attachment_upload_timeout: int = Field(default=120, ge=1, le=300)
    file_scan_host: str = ""
    file_scan_port: int = Field(default=3310, ge=1, le=65535)
    file_scan_timeout: int = Field(default=30, ge=1, le=120)
    allow_unscanned_development_files: bool = False
    messaging_rate_limits_enabled: bool = False

    @property
    def cors_origin_list(self) -> list[str]:
        return [
            origin.strip()
            for origin in self.cors_origins.split(",")
            if origin.strip()
        ]

    @property
    def allowed_host_list(self) -> list[str]:
        return [
            host.strip()
            for host in self.allowed_hosts.split(",")
            if host.strip()
        ]

    @property
    def attachment_uploads_enabled(self) -> bool:
        return self.attachments_enabled and (
            bool(self.file_scan_host.strip())
            or self.allow_unscanned_development_files
        )

    jwt_secret_key: str
    jwt_algorithm: Literal["HS256"] = "HS256"
    jwt_access_token_expire_minutes: int = Field(default=30, gt=0)

    password_reset_token_expire_minutes: int = Field(default=30, gt=0)
    password_reset_url: str = "http://localhost:3000/reset-password"

    db_host: str = "localhost"
    db_port: int = 5432
    db_name: str = "nexawork"
    db_user: str = "postgres"
    db_password: str = "postgres"
    database_url_override: str | None = Field(default=None, alias="DATABASE_URL")

    @property
    def database_url(self) -> URL:
        if self.database_url_override:
            raw_url = self.database_url_override.strip()
            if raw_url.startswith("postgres://"):
                raw_url = "postgresql://" + raw_url[len("postgres://"):]
            parsed_url = make_url(raw_url)
            if parsed_url.drivername not in {
                "postgresql",
                "postgresql+psycopg",
            }:
                raise ValueError(
                    "DATABASE_URL must use a supported PostgreSQL driver"
                )
            if parsed_url.drivername == "postgresql":
                parsed_url = parsed_url.set(
                    drivername="postgresql+psycopg",
                )
            return parsed_url

        return URL.create(
            "postgresql+psycopg",
            username=self.db_user,
            password=self.db_password,
            host=self.db_host,
            port=self.db_port,
            database=self.db_name,
        )

    @model_validator(mode="after")
    def validate_production_settings(self):
        if self.smtp_use_tls and self.smtp_use_ssl:
            raise ValueError("SMTP_USE_TLS and SMTP_USE_SSL cannot both be enabled")
        if bool(self.smtp_username.strip()) != bool(self.smtp_password):
            raise ValueError("SMTP_USERNAME and SMTP_PASSWORD must be configured together")
        if self.smtp_username.strip() and not (
            self.smtp_use_tls or self.smtp_use_ssl
        ):
            raise ValueError("SMTP authentication requires TLS")
        if self.email_provider == "smtp":
            smtp_errors = []
            if not self.smtp_host.strip():
                smtp_errors.append("SMTP_HOST is required for SMTP email")
            if not self.smtp_from_email.strip():
                smtp_errors.append("SMTP_FROM_EMAIL is required for SMTP email")
            if smtp_errors:
                raise ValueError("; ".join(smtp_errors))

        if self.allow_unscanned_development_files and self.environment.strip().lower() not in {
            "development",
            "test",
        }:
            raise ValueError("Unscanned file bypass is only allowed in development/test")
        if self.environment.strip().lower() != "production":
            return self

        errors = []
        if self.email_provider != "smtp":
            errors.append("EMAIL_PROVIDER must be smtp in production")
        if not (self.smtp_use_tls or self.smtp_use_ssl):
            errors.append("SMTP email must use TLS in production")
        if self.allow_unscanned_development_files:
            errors.append("Unscanned file bypass is forbidden in production")
        if self.email_provider == "fake":
            errors.append("Production email delivery must use the SMTP provider")
        if self.email_provider == "smtp" and (
            not self.smtp_host.strip()
            or not self.smtp_from_email.strip()
        ):
            errors.append("SMTP_HOST and SMTP_FROM_EMAIL are required in production")
        if self.attachments_enabled and (
            not self.persistent_local_storage
            or not self.file_scan_host.strip()
            or not self.messaging_rate_limits_enabled
        ):
            errors.append("Production files require persistent storage acknowledgement, scanner and rate limits")
        storage_path = self.storage_local_root
        if self.attachments_enabled and not (
            PurePosixPath(storage_path).is_absolute()
            or PureWindowsPath(storage_path).is_absolute()
        ):
            errors.append("STORAGE_LOCAL_ROOT must be an absolute path in production")

        if self.database_url_override:
            try:
                override_url = self.database_url_override.strip()
                if override_url.startswith("postgres://"):
                    override_url = "postgresql://" + override_url[len("postgres://"):]
                parsed_database_url = make_url(override_url)
                database_url_valid = (
                    parsed_database_url.drivername in {"postgresql", "postgresql+psycopg"}
                    and bool(parsed_database_url.host)
                    and bool(parsed_database_url.database)
                    and bool(parsed_database_url.password)
                )
                parsed_database_url.port
            except (ArgumentError, TypeError, ValueError):
                database_url_valid = False
                parsed_database_url = None

            if not database_url_valid:
                errors.append(
                    "DATABASE_URL must be a valid PostgreSQL URL with host, database and password"
                )
            elif parsed_database_url.host.strip().lower() in {
                "localhost",
                "127.0.0.1",
                "::1",
            }:
                errors.append(
                    "DATABASE_URL must not point to localhost in production"
                )
        elif self.db_host.strip().lower() in {
            "localhost",
            "127.0.0.1",
            "::1",
        }:
            errors.append(
                "DB_HOST must not point to localhost in production"
            )

        try:
            parsed_redis_url = urlsplit(self.redis_url.strip())
            redis_url_valid = (
                parsed_redis_url.scheme.lower() in {"redis", "rediss"}
                and bool(parsed_redis_url.hostname)
            )
            parsed_redis_url.port
        except ValueError:
            redis_url_valid = False

        if not redis_url_valid:
            errors.append(
                "REDIS_URL must be a valid redis:// or rediss:// URL in production"
            )
        elif parsed_redis_url.hostname.strip().lower() in {
            "localhost",
            "127.0.0.1",
            "::1",
        }:
            errors.append(
                "REDIS_URL must not point to localhost in production"
            )

        if not self.database_url_override:
            if self.db_password.strip().lower() in {
                "",
                "postgres",
                "change-me",
            }:
                errors.append(
                    "DB_PASSWORD must be explicitly configured in production"
                )

        if self.jwt_secret_key.strip().lower() in {
            "",
            "change-me",
            "secret",
            "your-secret-key",
            "replace-with-a-long-random-secret",
        }:
            errors.append(
                "JWT_SECRET_KEY must not use a placeholder in production"
            )

        if len(self.jwt_secret_key.encode("utf-8")) < 32:
            errors.append(
                "JWT_SECRET_KEY must be at least 32 bytes in production"
            )

        try:
            parsed_reset_url = urlsplit(self.password_reset_url.strip())
            reset_url_valid = (
                parsed_reset_url.scheme.lower() == "https"
                and bool(parsed_reset_url.hostname)
                and parsed_reset_url.username is None
                and parsed_reset_url.password is None
                and not parsed_reset_url.fragment
            )
            parsed_reset_url.port
        except ValueError:
            reset_url_valid = False

        if not reset_url_valid:
            errors.append(
                "PASSWORD_RESET_URL must be an absolute HTTPS URL "
                "without credentials or fragments in production"
            )

        origins = self.cors_origin_list
        if not origins:
            errors.append(
                "CORS_ORIGINS must contain at least one origin in production"
            )

        if any(
            origin == "*" or not origin.lower().startswith("https://")
            for origin in origins
        ):
            errors.append(
                "CORS_ORIGINS must contain explicit HTTPS origins in production"
            )

        hosts = self.allowed_host_list
        development_hosts = {
            "localhost", "127.0.0.1", "::1", "testserver"
        }
        if not hosts or any(
            host == "*"
            or "*" in host
            or host.strip().lower() in development_hosts
            for host in hosts
        ):
            errors.append(
                "ALLOWED_HOSTS must contain explicit non-development "
                "hostnames without wildcards in production"
            )

        if errors:
            raise ValueError("; ".join(errors))

        return self

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        populate_by_name=True,
    )


settings = Settings()
