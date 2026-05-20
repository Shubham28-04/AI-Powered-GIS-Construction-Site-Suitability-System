from __future__ import annotations

import time
from collections import defaultdict
from threading import Lock

from fastapi.responses import JSONResponse
from starlette.middleware.base import BaseHTTPMiddleware


class RateLimitMiddleware(BaseHTTPMiddleware):
    def __init__(self, app, *, max_requests: int, window_seconds: int = 60) -> None:
        super().__init__(app)
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self._lock = Lock()
        self._request_log: dict[str, list[float]] = defaultdict(list)

    async def dispatch(self, request, call_next):
        if request.url.path.startswith(("/docs", "/openapi.json", "/redoc", "/assets")):
            return await call_next(request)

        client_host = request.client.host if request.client else "unknown"
        key = f"{client_host}:{request.url.path}"
        current_time = time.time()

        with self._lock:
            request_times = self._request_log[key]
            cutoff = current_time - self.window_seconds
            request_times[:] = [value for value in request_times if value >= cutoff]
            if len(request_times) >= self.max_requests:
                return JSONResponse(
                    status_code=429,
                    content={
                        "message": "Too many requests. Please slow down and try again shortly.",
                        "details": {
                            "limit": self.max_requests,
                            "window_seconds": self.window_seconds,
                        },
                    },
                )
            request_times.append(current_time)

        return await call_next(request)
