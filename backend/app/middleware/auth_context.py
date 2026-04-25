from __future__ import annotations

import logging

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

from app.services import AuthService, get_auth_service

logger = logging.getLogger("app.auth")


class AuthContextMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, auth_service: AuthService | None = None):
        super().__init__(app)
        self.auth_service = auth_service or get_auth_service()

    async def dispatch(self, request: Request, call_next) -> Response:
        request.state.auth_user_id = None
        request.state.auth_subject = None
        request.state.auth_error = None

        auth_header = request.headers.get("Authorization", "")
        if auth_header.startswith("Bearer "):
            token = auth_header[len("Bearer ") :].strip()
            if token:
                try:
                    payload = self.auth_service.decode_access_token(token)
                    user_id_raw = payload.get("uid")
                    if isinstance(user_id_raw, int):
                        request.state.auth_user_id = user_id_raw
                    elif isinstance(user_id_raw, str) and user_id_raw.isdigit():
                        request.state.auth_user_id = int(user_id_raw)
                    else:
                        request.state.auth_error = "invalid_uid"

                    subject = payload.get("sub")
                    if isinstance(subject, str):
                        request.state.auth_subject = subject
                except Exception as exc:
                    request.state.auth_error = getattr(exc, "error_code", "INVALID_TOKEN")
                    logger.warning("auth.token_invalid path=%s error=%s", request.url.path, request.state.auth_error)

        return await call_next(request)
