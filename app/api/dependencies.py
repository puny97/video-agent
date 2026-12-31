from typing import Annotated

import jwt
from fastapi import Depends, HTTPException, status
from fastapi.security import (
    HTTPAuthorizationCredentials,
    HTTPBearer,
)
from redis.exceptions import RedisError
from sqlalchemy.orm import Session

from app.config import get_settings
from app.core.security import decode_access_token
from app.db.database import get_db
from app.db.models.user import User
from core.token_store import is_access_token_revoked

settings = get_settings

bearer_scheme = HTTPBearer(auto_error=False)


def get_current_user(
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(bearer_scheme)],
    db: Annotated[Session, Depends(get_db)],
) -> User:

    credentials_exception = HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Invalid or expired authentication token",
        headers={"WWW-Authenticate": "Bearer"},
    )

    if credentials is None:
        raise credentials_exception

    try:
        payload = decode_access_token(credentials.credentials)

        user_id = payload.get("sub")
        token_id = payload.get("jti")
        token_type = payload.get("type")

        if not user_id or not token_id or token_type != "access":
            raise credentials_exception

        if is_access_token_revoked(token_id):
            raise credentials_exception

    except jwt.InvalidTokenError:
        raise credentials_exception

    except RedisError:
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Authentication service is temporarily unavailable",
            headers={"Retry-After": "5"},
        )

    user = db.get(User, user_id)

    if user is None or not user.is_active:
        raise credentials_exception

    return user
