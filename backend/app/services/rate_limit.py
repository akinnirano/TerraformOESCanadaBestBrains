from starlette.middleware.base import BaseHTTPMiddleware
from starlette.requests import Request
from starlette.responses import JSONResponse, Response

from app.core.config import get_settings
from app.services.cache import increment_rate_limit


settings = get_settings()


class RateLimitMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next) -> Response:
        if request.url.path in {"/health", "/docs", "/openapi.json"} or request.url.path.endswith("/billing/webhook"):
            return await call_next(request)

        user_id = request.headers.get("x-user-id")
        client_host = request.client.host if request.client else "unknown"
        identity = user_id or client_host
        key = f"rate:{identity}:{request.url.path}"
        count = increment_rate_limit(key, settings.rate_limit_window_seconds)

        if count > settings.rate_limit_requests:
            return JSONResponse(
                status_code=429,
                content={
                    "detail": "Rate limit exceeded",
                    "limit": settings.rate_limit_requests,
                    "window_seconds": settings.rate_limit_window_seconds,
                },
                headers={"Retry-After": str(settings.rate_limit_window_seconds)},
            )

        response = await call_next(request)
        response.headers["X-RateLimit-Limit"] = str(settings.rate_limit_requests)
        response.headers["X-RateLimit-Remaining"] = str(max(settings.rate_limit_requests - count, 0))
        return response
