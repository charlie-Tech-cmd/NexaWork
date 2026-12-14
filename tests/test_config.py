from pathlib import Path

import pytest
from dotenv import dotenv_values
from pydantic import ValidationError

from app.core.config import Settings


def test_development_example_enables_local_file_sharing_only():
    example = Path(__file__).resolve().parents[1] / ".env.example"
    values = {
        key.lower(): value
        for key, value in dotenv_values(example).items()
        if value is not None
    }

    settings = Settings(_env_file=None, **values)

    assert settings.environment == "development"
    assert settings.attachments_enabled
    assert settings.allow_unscanned_development_files
    assert settings.attachment_uploads_enabled
    assert settings.email_provider == "fake"


def make_production_settings(**overrides):
    values = {
        "environment": "production",
        "jwt_secret_key": "test-production-secret-with-enough-length",
        "db_host": "db.example.com",
        "db_password": "a-strong-database-password",
        "redis_url": "rediss://redis.example.com:6379/0",
        "password_reset_url": "https://app.example.com/reset-password",
        "cors_origins": "https://app.example.com",
        "allowed_hosts": "app.example.com",
        "email_provider": "smtp",
        "smtp_host": "smtp.example.com",
        "smtp_from_email": "noreply@example.com",
    }
    values.update(overrides)

    return Settings(_env_file=None, **values)


def test_valid_production_settings_are_accepted():
    settings = make_production_settings()

    assert settings.environment == "production"
    assert settings.cors_origin_list == ["https://app.example.com"]


def test_database_url_override_supports_managed_postgres_urls():
    settings = Settings(
        _env_file=None,
        jwt_secret_key="test-secret-nexawork",
        database_url_override="postgres://db-user:db-pass@db.example.com:5432/nexawork",
    )

    assert settings.database_url.drivername == "postgresql+psycopg"
    assert settings.database_url.host == "db.example.com"
    assert settings.database_url.database == "nexawork"


def test_invalid_database_url_override_is_not_silently_ignored():
    settings = Settings(
        _env_file=None,
        jwt_secret_key="test-secret-nexawork",
        database_url_override="mysql://db.example.com/nexawork",
    )

    with pytest.raises(ValueError, match="DATABASE_URL"):
        settings.database_url


def test_valid_production_database_url_override_is_accepted():
    settings = make_production_settings(
        db_host="localhost",
        db_password="postgres",
        database_url_override=(
            "postgresql://db-user:db-pass@db.example.com:5432/nexawork"
        ),
    )

    assert settings.database_url.database == "nexawork"


def test_production_requires_configured_smtp_delivery():
    with pytest.raises(ValidationError, match="EMAIL_PROVIDER"):
        make_production_settings(email_provider="fake")

    with pytest.raises(ValidationError, match="TLS"):
        make_production_settings(smtp_use_tls=False)


@pytest.mark.parametrize(
    ("overrides", "message"),
    [
        ({"email_provider": "smtp"}, "SMTP_HOST"),
        ({"smtp_username": "mailer"}, "SMTP_USERNAME"),
        ({"smtp_use_tls": True, "smtp_use_ssl": True}, "cannot both"),
        (
            {
                "smtp_username": "mailer",
                "smtp_password": "test-password",
                "smtp_use_tls": False,
            },
            "requires TLS",
        ),
    ],
)
def test_invalid_smtp_settings_are_rejected(overrides, message):
    with pytest.raises(ValidationError, match=message):
        Settings(
            _env_file=None,
            jwt_secret_key="test-secret-nexawork",
            **overrides,
        )


def test_production_attachment_storage_root_must_be_absolute():
    required = {
        "attachments_enabled": True,
        "persistent_local_storage": True,
        "storage_local_root": "/srv/nexawork/private-files",
        "file_scan_host": "scanner.internal",
        "messaging_rate_limits_enabled": True,
    }
    assert make_production_settings(**required).attachments_enabled

    with pytest.raises(ValidationError, match="absolute path"):
        make_production_settings(**{**required, "storage_local_root": "./private-files"})


@pytest.mark.parametrize(
    ("override", "message"),
    [
        ({"db_host": "localhost"}, "DB_HOST"),
        ({"redis_url": "redis://localhost:6379/0"}, "REDIS_URL"),
        ({"redis_url": "http://redis.example.com:6379"}, "REDIS_URL"),
        ({"redis_url": "redis://redis.example.com:invalid/0"}, "REDIS_URL"),
        ({"db_password": "postgres"}, "DB_PASSWORD"),
        ({"db_password": ""}, "DB_PASSWORD"),
        ({"jwt_secret_key": "change-me"}, "JWT_SECRET_KEY"),
        (
            {"password_reset_url": "http://localhost:3000/reset-password"},
            "PASSWORD_RESET_URL",
        ),
        ({"cors_origins": ""}, "CORS_ORIGINS"),
        ({"cors_origins": "http://app.example.com"}, "HTTPS"),
    ],
)
def test_unsafe_production_settings_are_rejected(override, message):
    with pytest.raises(ValidationError, match=message):
        make_production_settings(**override)


@pytest.mark.parametrize(
    "setting",
    [
        "rate_limit_max_attempts",
        "rate_limit_window_seconds",
        "rate_limit_ip_max_attempts",
        "rate_limit_ip_window_seconds",
    ],
)
@pytest.mark.parametrize("value", [0, -1])
def test_non_positive_rate_limit_settings_are_rejected(setting, value):
    with pytest.raises(ValidationError):
        make_production_settings(**{setting: value})


@pytest.mark.parametrize(
    "setting",
    [
        "jwt_access_token_expire_minutes",
        "password_reset_token_expire_minutes",
    ],
)
@pytest.mark.parametrize("value", [0, -1])
def test_non_positive_token_lifetimes_are_rejected(setting, value):
    with pytest.raises(ValidationError):
        make_production_settings(**{setting: value})


def test_short_production_jwt_secret_is_rejected():
    with pytest.raises(ValidationError, match="32 bytes"):
        make_production_settings(jwt_secret_key="short-secret")


def test_unsupported_jwt_algorithm_is_rejected():
    with pytest.raises(ValidationError, match="HS256"):
        make_production_settings(jwt_algorithm="none")


def test_development_defaults_remain_available():
    settings = Settings(
        _env_file=None,
        jwt_secret_key="test-secret-nexawork",
    )

    assert settings.environment == "development"
    assert settings.db_host == "localhost"


@pytest.mark.parametrize(
    "password_reset_url",
    [
        "https://",
        "https:///reset-password",
        "https://user:password@app.example.com/reset-password",
        "https://app.example.com/reset-password#fragment",
    ],
)
def test_invalid_production_password_reset_urls_are_rejected(
    password_reset_url,
):
    with pytest.raises(ValidationError):
        make_production_settings(password_reset_url=password_reset_url)


def test_allowed_hosts_are_parsed():
    settings = Settings(
        _env_file=None,
        jwt_secret_key="test-secret-nexawork",
        allowed_hosts="localhost,app.example.com",
    )

    assert settings.allowed_host_list == [
        "localhost",
        "app.example.com",
    ]


@pytest.mark.parametrize(
    "allowed_hosts",
    [
        "",
        "*",
        "app.example.com,*",
        "localhost",
        "127.0.0.1",
        "testserver",
    ],
)
def test_unsafe_production_allowed_hosts_are_rejected(allowed_hosts):
    with pytest.raises(ValidationError, match="ALLOWED_HOSTS"):
        make_production_settings(allowed_hosts=allowed_hosts)


def test_valid_production_allowed_hosts_are_accepted():
    settings = make_production_settings(
        allowed_hosts="app.example.com,api.example.com",
    )

    assert settings.allowed_host_list == [
        "app.example.com",
        "api.example.com",
    ]
