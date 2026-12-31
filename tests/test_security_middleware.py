from fastapi import FastAPI
from fastapi.testclient import TestClient
from starlette.middleware.trustedhost import TrustedHostMiddleware

from app.core.security_headers import SecurityHeadersMiddleware


def create_test_app():
    app = FastAPI()

    app.add_middleware(
        TrustedHostMiddleware,
        allowed_hosts=["testserver"],
    )

    app.add_middleware(SecurityHeadersMiddleware)

    @app.get("/test")
    def test_endpoint():
        return {"status": "ok"}

    return app


def test_security_headers_are_added():
    client = TestClient(create_test_app())

    response = client.get("/test")

    assert response.status_code == 200
    assert response.headers["X-Content-Type-Options"] == "nosniff"
    assert response.headers["X-Frame-Options"] == "DENY"
    assert response.headers["Referrer-Policy"] == "strict-origin-when-cross-origin"
    assert response.headers["Cache-Control"] == "no-store"


def test_untrusted_host_is_rejected():
    client = TestClient(create_test_app())

    response = client.get(
        "/test",
        headers={"Host": "evil.example.com"},
    )

    assert response.status_code == 400
