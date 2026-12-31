from fastapi import Request
from starlette.middleware.base import BaseHTTPMiddleware


class SecurityHeadersMiddleware(BaseHTTPMiddleware):
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)

        # Prevent MIME-type sniffing.
        response.headers["X-Content-Type-Options"] = "nosniff"

        # Prevent clickjacking.
        response.headers["X-Frame-Options"] = "DENY"

        # Control referrer information.
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"

        # Restrict browser capabilities.
        response.headers["Permissions-Policy"] = (
            "camera=(), microphone=(), geolocation=()"
        )

        # Prevent caching of API responses containing sensitive data.
        response.headers["Cache-Control"] = "no-store"

        # Enable HSTS only when accessed over HTTPS.
        if request.url.scheme == "https":
            response.headers["Strict-Transport-Security"] = (
                "max-age=31536000; includeSubDomains"
            )

        return response
