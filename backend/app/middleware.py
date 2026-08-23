import time
import uuid
import logging
from typing import Dict, List, Tuple
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse

from app.config import settings

logger = logging.getLogger(__name__)


class RequestIDMiddleware(BaseHTTPMiddleware):
    """
    Middleware that assigns a unique X-Request-ID to every incoming HTTP request,
    propagating it through request state and response headers for end-to-end tracing.
    """

    async def dispatch(self, request: Request, call_next) -> Response:
        request_id = request.headers.get("X-Request-ID") or request.headers.get("x-request-id")
        if not request_id:
            request_id = str(uuid.uuid4())

        request.state.request_id = request_id
        start_time = time.perf_counter()

        response = await call_next(request)

        elapsed_ms = (time.perf_counter() - start_time) * 1000.0
        response.headers["X-Request-ID"] = request_id
        response.headers["X-Response-Time-Ms"] = f"{elapsed_ms:.2f}"

        return response


class RateLimitingMiddleware(BaseHTTPMiddleware):
    """
    In-memory rate limiting middleware per client IP address.
    Protects expensive upload and LLM query endpoints from usage exhaustion.
    """

    def __init__(self, app):
        super().__init__(app)
        # Mapping: (ip, endpoint) -> List of timestamp floats
        self.request_history: Dict[Tuple[str, str], List[float]] = {}

    async def dispatch(self, request: Request, call_next) -> Response:
        client_ip = request.client.host if request.client else "127.0.0.1"
        path = request.url.path.lower()
        now = time.time()
        window_seconds = 60.0

        limit = None
        rate_key = None

        if "/upload" in path:
            limit = settings.RATE_LIMIT_UPLOADS_PER_MIN
            rate_key = (client_ip, "upload")
        elif "/query" in path:
            limit = settings.RATE_LIMIT_QUERIES_PER_MIN
            rate_key = (client_ip, "query")

        if limit and rate_key:
            timestamps = self.request_history.get(rate_key, [])
            # Prune entries older than 60s
            timestamps = [ts for ts in timestamps if (now - ts) < window_seconds]

            if len(timestamps) >= limit:
                request_id = getattr(request.state, "request_id", str(uuid.uuid4()))
                logger.warning(f"Rate limit exceeded for IP {client_ip} on endpoint '{path}' (Request ID: {request_id}).")
                return JSONResponse(
                    status_code=429,
                    headers={"X-Request-ID": request_id, "Retry-After": "60"},
                    content={
                        "error": "RATE_LIMIT_EXCEEDED",
                        "message": f"Rate limit of {limit} requests per minute exceeded. Please try again later.",
                        "request_id": request_id
                    }
                )

            timestamps.append(now)
            self.request_history[rate_key] = timestamps

        return await call_next(request)
