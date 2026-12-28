from uuid import uuid4

from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware

from app.api.v1.router import api_router
from app.config import get_settings
from app.core.logging_config import (
    configure_logging,
    request_id_var,
)

settings = get_settings()

configure_logging(settings.LOG_LEVEL)


app = FastAPI(title=settings.APP_NAME, debug=settings.DEBUG, version="1.0.0")

@app.middleware("http")
async def request_id_middleware(request: Request, call_next):
    request_id = str(uuid4())

    token = request_id_var.set(request_id)

    try:
        response = await call_next(request)
        response.headers["X-Request-ID"] = request_id
        return response
    finally:
        request_id_var.reset(token)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix=settings.API_V1_PREFIX)
