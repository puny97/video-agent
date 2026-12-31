import os

# Set test environment before importing application modules.
os.environ["DATABASE_URL"] = "sqlite+pysqlite:///:memory:"
os.environ.setdefault("REDIS_URL", "redis://localhost:6379/15")
os.environ["JWT_SECRET_KEY"] = (
    "4a6da6a8d5359614ad9b886027e97bc55c549fd3bddd0e2bd98eeae7e1a9d63c"
)
os.environ["JWT_ALGORITHM"] = "HS256"

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.api.dependencies import get_db
from app.core.rate_limit import check_rate_limit
from app.db.database import Base
from app.db.models.user import User
from app.main import app


@pytest.fixture
def db_session():

    test_engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )

    Base.metadata.create_all(bind=test_engine)

    TestingSessionLocal = sessionmaker(
        bind=test_engine,
        autoflush=False,
        expire_on_commit=False,
    )

    with TestingSessionLocal() as session:
        yield session

    Base.metadata.drop_all(bind=test_engine)
    test_engine.dispose()


@pytest.fixture
def test_user(db_session):
    user = User(
        email="worker-test@example.com",
        hashed_password="test-password-hash",
    )

    db_session.add(user)
    db_session.commit()
    db_session.refresh(user)

    return user


@pytest.fixture
def client(db_session, monkeypatch):

    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    # Keep API tests independent of an actual Redis server.
    monkeypatch.setattr(
        "app.core.rate_limit.check_rate_limit",
        lambda *args, **kwargs: None,
    )

    # Tests can exercise authentication without a real Redis connection.
    monkeypatch.setattr(
        "app.api.dependencies.is_access_token_revoked",
        lambda token_id: False,
    )

    with TestClient(app) as test_client:
        yield test_client

    app.dependency_overrides.clear()
