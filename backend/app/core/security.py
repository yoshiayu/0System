from __future__ import annotations

import base64
import hashlib
import hmac
import json
import os
from datetime import UTC, datetime, timedelta
from typing import Any


class SecurityError(Exception):
    def __init__(self, message: str, error_code: str = "INVALID_TOKEN") -> None:
        super().__init__(message)
        self.error_code = error_code


def hash_password(password: str, *, iterations: int = 120_000) -> str:
    salt = os.urandom(16)
    digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return f"pbkdf2_sha256${iterations}${salt.hex()}${digest.hex()}"


def verify_password(password: str, password_hash: str) -> bool:
    try:
        algorithm, iterations_raw, salt_hex, digest_hex = password_hash.split("$", 3)
        if algorithm != "pbkdf2_sha256":
            return False
        iterations = int(iterations_raw)
        salt = bytes.fromhex(salt_hex)
        expected_digest = bytes.fromhex(digest_hex)
    except (ValueError, TypeError):
        return False

    actual_digest = hashlib.pbkdf2_hmac("sha256", password.encode("utf-8"), salt, iterations)
    return hmac.compare_digest(actual_digest, expected_digest)


def create_jwt_token(
    *,
    secret_key: str,
    algorithm: str,
    subject: str,
    user_id: int,
    expires_delta: timedelta,
    issued_at: datetime | None = None,
) -> str:
    if algorithm != "HS256":
        raise SecurityError("Unsupported JWT algorithm.", error_code="JWT_ALGORITHM_NOT_SUPPORTED")

    now = issued_at or datetime.now(UTC)
    exp = now + expires_delta
    payload = {
        "sub": subject,
        "uid": user_id,
        "iat": int(now.timestamp()),
        "exp": int(exp.timestamp()),
    }
    header = {"alg": "HS256", "typ": "JWT"}

    encoded_header = _b64url_encode(json.dumps(header, separators=(",", ":"), ensure_ascii=False).encode("utf-8"))
    encoded_payload = _b64url_encode(json.dumps(payload, separators=(",", ":"), ensure_ascii=False).encode("utf-8"))
    signing_input = f"{encoded_header}.{encoded_payload}".encode("ascii")
    signature = hmac.new(secret_key.encode("utf-8"), signing_input, hashlib.sha256).digest()
    encoded_signature = _b64url_encode(signature)
    return f"{encoded_header}.{encoded_payload}.{encoded_signature}"


def decode_jwt_token(*, token: str, secret_key: str, algorithm: str) -> dict[str, Any]:
    if algorithm != "HS256":
        raise SecurityError("Unsupported JWT algorithm.", error_code="JWT_ALGORITHM_NOT_SUPPORTED")

    parts = token.split(".")
    if len(parts) != 3:
        raise SecurityError("JWT format is invalid.", error_code="INVALID_TOKEN_FORMAT")

    encoded_header, encoded_payload, encoded_signature = parts
    signing_input = f"{encoded_header}.{encoded_payload}".encode("ascii")

    try:
        header = json.loads(_b64url_decode(encoded_header).decode("utf-8"))
        payload = json.loads(_b64url_decode(encoded_payload).decode("utf-8"))
    except (ValueError, json.JSONDecodeError) as exc:
        raise SecurityError("Failed to decode JWT payload.", error_code="INVALID_TOKEN_PAYLOAD") from exc

    if not isinstance(header, dict) or header.get("alg") != "HS256":
        raise SecurityError("JWT header is invalid.", error_code="INVALID_TOKEN_HEADER")

    try:
        signature = _b64url_decode(encoded_signature)
    except ValueError as exc:
        raise SecurityError("JWT signature is invalid.", error_code="INVALID_TOKEN_SIGNATURE") from exc

    expected_signature = hmac.new(secret_key.encode("utf-8"), signing_input, hashlib.sha256).digest()
    if not hmac.compare_digest(signature, expected_signature):
        raise SecurityError("JWT signature mismatch.", error_code="INVALID_TOKEN_SIGNATURE")

    exp_raw = payload.get("exp")
    if not isinstance(exp_raw, int):
        raise SecurityError("JWT exp is missing.", error_code="INVALID_TOKEN_EXP")

    now_ts = int(datetime.now(UTC).timestamp())
    if exp_raw <= now_ts:
        raise SecurityError("JWT token expired.", error_code="TOKEN_EXPIRED")

    return payload


def _b64url_encode(data: bytes) -> str:
    return base64.urlsafe_b64encode(data).rstrip(b"=").decode("ascii")


def _b64url_decode(value: str) -> bytes:
    padding = "=" * ((4 - len(value) % 4) % 4)
    return base64.urlsafe_b64decode(value + padding)
