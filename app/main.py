from contextlib import asynccontextmanager

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import inspect

from app.api.v1.router import api_router
from app.config import get_settings
from app.db.database import Base, engine

settings = get_settings()


@asynccontextmanager
async def lifespan(app: FastAPI):
    print("Database:", engine.url.database)
    print("Database host:", engine.url.host)

    print("Registered models:", Base.metadata.tables.keys())

    Base.metadata.create_all(bind=engine)

    print(
        "Created tables:",
        inspect(engine).get_table_names()
    )

    yield


app = FastAPI(
    title=settings.APP_NAME, debug=settings.DEBUG, version="1.0.0", lifespan=lifespan
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.CORS_ORIGINS,
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE"],
    allow_headers=["*"],
)

app.include_router(api_router, prefix=settings.API_V1_PREFIX)
