"""
Rate-limiting middleware for LibAPI.

Uses a fixed-window counter keyed on the caller's IP address.
Default: 120 requests / 60 seconds per IP.
Configurable via env vars:
  RATE_LIMIT_REQUESTS  – max requests per window (default 120)
  RATE_LIMIT_WINDOW    – window size in seconds   (default 60)
"""

import time
import logging
from collections import defaultdict
from fastapi import Request, Response
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import JSONResponse
from config import RATE_LIMIT_REQUESTS, RATE_LIMIT_WINDOW

logger = logging.getLogger(__name__)


class RateLimitMiddleware(BaseHTTPMiddleware):
    """Fixed-window rate limiter keyed on client IP."""

    def __init__(self, app, requests_per_window: int = RATE_LIMIT_REQUESTS, window_seconds: int = RATE_LIMIT_WINDOW):
        super().__init__(app)
        self.limit = requests_per_window
        self.window = window_seconds
        # {ip: [window_start_ts, request_count]}
        self._counters: dict[str, list] = defaultdict(lambda: [0.0, 0])

    def _get_client_ip(self, request: Request) -> str:
        """Extract real client IP, respecting X-Forwarded-For."""
        forwarded = request.headers.get("X-Forwarded-For")
        if forwarded:
            return forwarded.split(",")[0].strip()
        return request.client.host if request.client else "unknown"

    async def dispatch(self, request: Request, call_next):
        # Health check is exempt from rate limiting
        if request.url.path in ("/health", "/"):
            return await call_next(request)

        ip = self._get_client_ip(request)
        now = time.monotonic()
        window_start, count = self._counters[ip]

        if now - window_start > self.window:
            # New window
            self._counters[ip] = [now, 1]
        else:
            count += 1
            self._counters[ip][1] = count
            if count > self.limit:
                retry_after = int(self.window - (now - window_start)) + 1
                logger.warning("Rate limit exceeded for IP %s (%d/%d in window)", ip, count, self.limit)
                return JSONResponse(
                    status_code=429,
                    content={
                        "detail": "Too many requests. Please slow down.",
                        "retry_after_seconds": retry_after,
                    },
                    headers={"Retry-After": str(retry_after)},
                )

        response: Response = await call_next(request)
        remaining = max(0, self.limit - self._counters[ip][1])
        response.headers["X-RateLimit-Limit"] = str(self.limit)
        response.headers["X-RateLimit-Remaining"] = str(remaining)
        response.headers["X-RateLimit-Window"] = str(self.window)
        return response
