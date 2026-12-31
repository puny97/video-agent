import logging
from datetime import UTC, datetime
from typing import Annotated

import jwt
from fastapi import APIRouter, Depends, HTTPException, status
from fastapi.security import HTTPAuthorizationCredentials
from jwt import InvalidTokenError
from sqlalchemy import select, update
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.api.dependencies import bearer_scheme
from app.config import get_settings
from app.core.rate_limit import rate_limit
from app.core.security import (
    create_access_token,
    create_refresh_token,
    decode_access_token,
    decode_refresh_token,
    hash_password,
    hash_refresh_token,
    verify_password,
)
from app.db.database import get_db
from app.db.models.refresh_token import RefreshToken
from app.db.models.user import User
from app.schemas.auth import (
    LoginRequest,
    LogoutRequest,
    RefreshRequest,
    TokenResponse,
    UserRegisterRequest,
    UserResponse,
)
from core.token_store import revoke_access_token

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/auth", tags=["Authentication"])

settings = get_settings()


def issue_tokens(db: Session, user: User) -> TokenResponse:
    access_token = create_access_token(user.id)
    refresh_token, expires_at = create_refresh_token(user.id)

    token_record = RefreshToken(
        user_id=user.id,
        token_hash=hash_refresh_token(refresh_token),
        expires_at=expires_at,
    )

    db.add(token_record)

    return TokenResponse(
        access_token=access_token,
        refresh_token=refresh_token,
        expires_in=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
    )


@router.post(
    "/register",
    response_model=UserResponse,
    status_code=status.HTTP_201_CREATED,
    dependencies=[Depends(rate_limit("auth:register", 3, 60))],
)
def register(request: UserRegisterRequest, db: Annotated[Session, Depends(get_db)]):
    email = str(request.email).lower()

    existing_user = db.scalar(select(User).where(User.email == email))

    if existing_user:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Email is already registered"
        )

    user = User(email=email, hashed_password=hash_password(request.password))

    db.add(user)

    try:
        db.commit()
        db.refresh(user)

    except IntegrityError:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT, detail="Email is already registered"
        )

    return user


@router.post(
    "/login",
    response_model=TokenResponse,
    dependencies=[Depends(rate_limit("auth:login", 5, 60))],
)
def login(request: LoginRequest, db: Annotated[Session, Depends(get_db)]):

    email = str(request.email).lower()

    user = db.scalar(select(User).where(User.email == email))

    if user is None or not verify_password(request.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password",
            headers={"WWW-Authenticate": "Bearer"},
        )

    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN, detail="User account is inactive"
        )

    tokens = issue_tokens(db, user)

    db.commit()

    return tokens


@router.post(
    "/refresh",
    response_model=TokenResponse,
    dependencies=[Depends(rate_limit("auth:refresh", 10, 60))],
)
def refresh(request: RefreshRequest, db: Annotated[Session, Depends(get_db)]):
    try:
        payload = decode_refresh_token(request.refresh_token)
        user_id = payload.get("sub")

        if not user_id:
            raise InvalidTokenError("Missing subject")

    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token",
        )

    token_hash = hash_refresh_token(request.refresh_token)
    now = datetime.now(UTC)

    # Atomically revoke the old token. Only one concurrent
    # refresh request can successfully revoke this record.

    result = db.execute(
        update(RefreshToken)
        .where(
            RefreshToken.token_hash == token_hash,
            RefreshToken.user_id == user_id,
            RefreshToken.revoked_at.is_(None),
            RefreshToken.expires_at > now,
        )
        .values(revoked_at=now)
        .returning(RefreshToken.id)
    )

    if result.scalar_one_or_none() is None:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token is invalid or has been already used",
        )

    user = db.get(User, user_id)

    if user is None or not user.is_active:
        db.rollback()
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account is unavailable",
        )

    tokens = issue_tokens(db, user)
    db.commit()

    return tokens


@router.post(
    "/logout",
    status_code=status.HTTP_204_NO_CONTENT,
    dependencies=[Depends(rate_limit("auth:logout", 10, 60))],
)
def logout(
    request: LogoutRequest,
    db: Annotated[Session, Depends(get_db)],
    credentials: Annotated[HTTPAuthorizationCredentials, Depends(bearer_scheme)],
):

    access_token = credentials.credentials

    # validate access token
    try:
        access_payload = decode_access_token(access_token)
        access_token_id = access_payload.get("jti")
        expires_at = access_payload.get("exp")

        if not access_token_id or not expires_at:
            raise jwt.InvalidTokenError("Invalid access token")

    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired access token",
        )

    # validate refresh token
    try:
        refresh_payload = decode_refresh_token(request.refresh_token)
        user_id = refresh_payload.get("sub")

        if not user_id:
            raise jwt.InvalidTokenError("Missing Subject")

    except jwt.InvalidTokenError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired refresh token",
        )

    # Ensure both tokens belong to the same user
    if access_payload.get("sub") != user_id:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Tokens do not belong to the same user",
        )

    # Revoke refresh token in PostgreSQL first.
    token_hash = hash_refresh_token(request.refresh_token)
    now = datetime.now(UTC)

    result = db.execute(
        update(RefreshToken)
        .where(
            RefreshToken.token_hash == token_hash,
            RefreshToken.user_id == user_id,
            RefreshToken.revoked_at.is_(None),
            RefreshToken.expires_at > now,
        )
        .values(revoked_at=now)
        .returning(RefreshToken.id)
    )

    if result.scalar_one_or_none() is None:
        db.rollback()

        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Refresh token is invalid or has already been revoked",
        )

    # Revoke access token in Redis.
    remaining_seconds = int(expires_at - datetime.now(UTC).timestamp())

    try:
        if remaining_seconds > 0:
            revoke_access_token(
                access_token_id,
                remaining_seconds,
            )

    except Exception:
        db.rollback()
        logger.exception("Failed to revoke access token")

        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail="Unable to complete logout. Please try again.",
        )

    db.commit()
