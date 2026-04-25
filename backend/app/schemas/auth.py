from __future__ import annotations

from pydantic import BaseModel, Field, field_validator


def _normalize_required_text(value: str, field_name: str, min_length: int) -> str:
    normalized = value.strip()
    if not normalized:
        raise ValueError(f"{field_name} must not be empty.")
    if len(normalized) < min_length:
        raise ValueError(f"{field_name} must be at least {min_length} characters.")
    return normalized


class LoginRequest(BaseModel):
    username: str = Field(..., description="ログインユーザー名")
    password: str = Field(..., description="パスワード")

    @field_validator("username", mode="before")
    @classmethod
    def validate_username(cls, value: str) -> str:
        if not isinstance(value, str):
            raise TypeError("username must be a string.")
        return _normalize_required_text(value, "username", min_length=3)

    @field_validator("password", mode="before")
    @classmethod
    def validate_password(cls, value: str) -> str:
        if not isinstance(value, str):
            raise TypeError("password must be a string.")
        return _normalize_required_text(value, "password", min_length=8)


class UserResponse(BaseModel):
    id: int = Field(..., description="ユーザーID")
    username: str = Field(..., description="ユーザー名")


class LoginResponse(BaseModel):
    access_token: str = Field(..., description="JWTアクセストークン")
    token_type: str = Field(default="bearer", description="トークン種別")
    expires_in: int = Field(..., description="有効期限（秒）")
    user: UserResponse = Field(..., description="ログインユーザー")
