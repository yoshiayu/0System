from __future__ import annotations

import json
from functools import lru_cache
from typing import Literal

from pydantic import AliasChoices, Field, field_validator
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    app_name: str = Field(
        default="0次AI仮説アプリ Backend",
        validation_alias=AliasChoices("APP_NAME"),
    )
    app_env: Literal["local", "dev", "stg", "prod"] = Field(
        default="local",
        validation_alias=AliasChoices("APP_ENV", "ENVIRONMENT"),
    )
    api_prefix: str = Field(
        default="/api/v1",
        validation_alias=AliasChoices("API_PREFIX"),
    )
    database_url: str = Field(
        default="postgresql+psycopg://postgres:postgres@localhost:5432/ai_hypothesis",
        validation_alias=AliasChoices("DATABASE_URL"),
    )
    dify_base_url: str = Field(
        default="https://api.dify.ai/v1",
        validation_alias=AliasChoices("DIFY_BASE_URL"),
    )
    dify_api_key: str = Field(
        default="",
        validation_alias=AliasChoices("DIFY_API_KEY"),
    )
    dify_workflow_id: str = Field(
        default="",
        validation_alias=AliasChoices("DIFY_WORKFLOW_ID"),
    )
    cors_origins_raw: str = Field(
        default='["http://localhost:3000","http://127.0.0.1:3000"]',
        validation_alias=AliasChoices("CORS_ORIGINS", "BACKEND_CORS_ORIGINS"),
    )
    dify_app_type: Literal["workflow", "chat"] = Field(
        default="workflow",
        validation_alias=AliasChoices("DIFY_APP_TYPE"),
    )
    dify_timeout_seconds: float = Field(
        default=60.0,
        validation_alias=AliasChoices("DIFY_TIMEOUT_SECONDS"),
    )
    log_level: Literal["DEBUG", "INFO", "WARNING", "ERROR", "CRITICAL"] = Field(
        default="INFO",
        validation_alias=AliasChoices("LOG_LEVEL"),
    )
    log_dify_response_max_length: int = Field(
        default=1200,
        validation_alias=AliasChoices("LOG_DIFY_RESPONSE_MAX_LENGTH"),
    )
    jwt_secret_key: str = Field(
        default="change-this-jwt-secret-key",
        validation_alias=AliasChoices("JWT_SECRET_KEY"),
    )
    jwt_algorithm: Literal["HS256"] = Field(
        default="HS256",
        validation_alias=AliasChoices("JWT_ALGORITHM"),
    )
    jwt_access_token_expire_minutes: int = Field(
        default=60,
        validation_alias=AliasChoices("JWT_ACCESS_TOKEN_EXPIRE_MINUTES"),
    )
    auth_bootstrap_username: str = Field(
        default="admin",
        validation_alias=AliasChoices("AUTH_BOOTSTRAP_USERNAME"),
    )
    auth_bootstrap_password: str = Field(
        default="admin12345",
        validation_alias=AliasChoices("AUTH_BOOTSTRAP_PASSWORD"),
    )

    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        case_sensitive=False,
        extra="ignore",
    )

    @field_validator("dify_timeout_seconds")
    @classmethod
    def validate_dify_timeout_seconds(cls, value: float) -> float:
        if value <= 0:
            raise ValueError("dify_timeout_seconds must be greater than 0.")
        return value

    @field_validator("log_dify_response_max_length")
    @classmethod
    def validate_log_dify_response_max_length(cls, value: int) -> int:
        if value < 200:
            raise ValueError("log_dify_response_max_length must be 200 or greater.")
        return value

    @field_validator("jwt_access_token_expire_minutes")
    @classmethod
    def validate_jwt_access_token_expire_minutes(cls, value: int) -> int:
        if value <= 0:
            raise ValueError("jwt_access_token_expire_minutes must be greater than 0.")
        return value

    @field_validator("jwt_secret_key")
    @classmethod
    def validate_jwt_secret_key(cls, value: str) -> str:
        if len(value.strip()) < 16:
            raise ValueError("jwt_secret_key must be at least 16 characters.")
        return value

    @property
    def environment(self) -> str:
        return self.app_env

    @property
    def cors_origins(self) -> list[str]:
        return self._parse_cors_origins(self.cors_origins_raw)

    @property
    def backend_cors_origins(self) -> list[str]:
        return self.cors_origins

    @staticmethod
    def _parse_cors_origins(value: str) -> list[str]:
        raw = value.strip()
        if not raw:
            return []

        if raw.startswith("["):
            try:
                parsed = json.loads(raw)
            except json.JSONDecodeError as exc:
                raise ValueError("CORS_ORIGINS must be valid JSON array or comma separated string.") from exc

            if not isinstance(parsed, list):
                raise ValueError("CORS_ORIGINS JSON value must be an array.")

            return [str(item).strip() for item in parsed if str(item).strip()]

        return [item.strip() for item in raw.split(",") if item.strip()]


@lru_cache
def get_settings() -> Settings:
    return Settings()


settings = get_settings()
