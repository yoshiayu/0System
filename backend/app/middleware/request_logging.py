from __future__ import annotations

import logging
import time
import uuid

from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import Response

logger = logging.getLogger("app.request")


class RequestLoggingMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        started_at = time.perf_counter()
        request_id = request.headers.get("X-Request-ID", str(uuid.uuid4()))
        request.state.request_id = request_id

        method = request.method
        path = request.url.path
        query = request.url.query or "-"
        client_ip = request.client.host if request.client else "-"
        user_agent = request.headers.get("user-agent", "-")

        logger.info(
            "request.start request_id=%s method=%s path=%s query=%s client_ip=%s user_agent=%s",
            request_id,
            method,
            path,
            query,
            client_ip,
            user_agent,
        )

        try:
            response = await call_next(request)
        except Exception:
            duration_ms = (time.perf_counter() - started_at) * 1000
            logger.exception(
                "request.error request_id=%s method=%s path=%s duration_ms=%.2f",
                request_id,
                method,
                path,
                duration_ms,
            )
            raise

        duration_ms = (time.perf_counter() - started_at) * 1000
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Process-Time-Ms"] = f"{duration_ms:.2f}"

        logger.info(
            "request.end request_id=%s method=%s path=%s status_code=%s duration_ms=%.2f",
            request_id,
            method,
            path,
            response.status_code,
            duration_ms,
        )
        return response
