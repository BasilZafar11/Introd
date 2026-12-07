import hashlib
import hmac
import re
import secrets
from threading import BoundedSemaphore
from typing import Annotated
from uuid import UUID

import jwt
from fastapi import APIRouter, Depends, Request, Response
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from pydantic import BaseModel, Field, SecretStr, field_validator
from sqlalchemy import select
from sqlalchemy.orm import Session

from .db import AuthRateBucket, AuthSession, Profile, User, insert_for, timestamp
from .http import ApiError, database


router = APIRouter()
bearer = HTTPBearer(auto_error=False)
AUTH_HEADERS = {"WWW-Authenticate": "Bearer"}
SESSION_SECONDS = 1800
PASSWORD_SLOTS = BoundedSemaphore(2)
Db = Annotated[Session, Depends(database)]


class Login(BaseModel, extra="forbid"):
    email: str = Field(min_length=3, max_length=254)
    password: SecretStr = Field(min_length=1, max_length=128)

    @field_validator("email")
    @classmethod
    def canonical_email(cls, value):
        email = value.strip().casefold()
        if not re.fullmatch(r"[^@\s]+@[^@\s.]+(?:\.[^@\s.]+)+", email):
            raise ValueError("Enter a valid email address.")
        return email


class Register(Login):
    display_name: str = Field(min_length=1, max_length=200)
    password: SecretStr = Field(min_length=12, max_length=128)

    @field_validator("display_name")
    @classmethod
    def clean_name(cls, value):
        result = " ".join(value.split())
        if not result:
            raise ValueError("Enter your name.")
        return result


def derive_password(password: SecretStr, salt: str) -> str:
    if not PASSWORD_SLOTS.acquire(blocking=False):
        raise ApiError(503, "auth_busy", "Sign-in is busy. Wait a moment and try again.", {"Retry-After": "2"})
    try:
        return hashlib.scrypt(password.get_secret_value().encode(), salt=bytes.fromhex(salt),
                              n=2**16, r=8, p=2, maxmem=96 * 1024 * 1024, dklen=32).hex()
    finally:
        PASSWORD_SLOTS.release()


def check_login_request(request: Request):
    settings = request.app.state.settings
    if request.headers.get("origin") not in settings.origins:
        raise ApiError(403, "login_origin_forbidden", "Sign in from the application website.")
    if request.headers.get("content-type", "").split(";")[0].strip() != "application/json":
        raise ApiError(415, "json_required", "Send a JSON request.")


def rate_limit(db: Session, request: Request, operation: str, limit: int):
    minute = timestamp() // 60
    client = request.client.host if request.client else "unknown"
    key = hmac.new(
        request.app.state.settings.jwt_secret.encode(), f"{operation}:{client}:{minute}".encode(), "sha256"
    ).hexdigest()
    insert = insert_for(db, AuthRateBucket).values(key=key, minute=minute, count=1)
    count = db.scalar(insert.on_conflict_do_update(
        index_elements=[AuthRateBucket.key], set_={"count": AuthRateBucket.count + 1},
        where=AuthRateBucket.count < limit,
    ).returning(AuthRateBucket.count))
    db.commit()
    if count is None:
        raise ApiError(429, "auth_rate_limited", "Wait a moment and try signing in again.",
                       {"Retry-After": str(60 - timestamp() % 60)})


def invalid_session(code="invalid_session"):
    return ApiError(401, code, "Sign in to continue.", AUTH_HEADERS)


def current_session(
    request: Request,
    db: Db,
    credential: Annotated[HTTPAuthorizationCredentials | None, Depends(bearer)],
) -> AuthSession:
    if credential is None:
        raise invalid_session()
    settings = request.app.state.settings
    try:
        claims = jwt.decode(
            credential.credentials, settings.jwt_secret, algorithms=["HS256"],
            issuer=settings.jwt_issuer, audience=settings.jwt_audience,
            options={"require": ["sub", "sid", "iss", "aud", "iat", "exp"]},
        )
        user_id = str(UUID(claims["sub"]))
        session_id = str(UUID(claims["sid"]))
    except jwt.ExpiredSignatureError as exc:
        raise invalid_session("session_expired") from exc
    except (jwt.InvalidTokenError, ValueError, TypeError, AttributeError) as exc:
        raise invalid_session() from exc
    row = db.execute(
        select(AuthSession, User).join(User, AuthSession.user_id == User.id).where(
            AuthSession.id == session_id, AuthSession.user_id == user_id,
            AuthSession.revoked_at.is_(None), AuthSession.expires_at > timestamp()
        )
    ).first()
    if row is None:
        raise invalid_session()
    session, user = row
    if user.disabled_at is not None:
        raise ApiError(403, "account_disabled", "This account is disabled.")
    return session


SignedIn = Annotated[AuthSession, Depends(current_session)]


def account_summary(db: Session, user: User):
    profile = db.get(Profile, user.id)
    return {"id": user.id, "display_name": user.display_name, "email": user.email,
            "profile_complete": bool(profile and profile.facts), "capabilities": {"send_email": False}}


def establish_session(db: Session, request: Request, user: User):
    now = timestamp()
    user.last_login_at = now
    session = AuthSession(user_id=user.id, expires_at=now + SESSION_SECONDS)
    db.add(session)
    db.flush()
    settings = request.app.state.settings
    token = jwt.encode({"sub": user.id, "sid": session.id, "iss": settings.jwt_issuer,
                        "aud": settings.jwt_audience, "iat": now, "exp": session.expires_at},
                       settings.jwt_secret, algorithm="HS256")
    summary = account_summary(db, user)
    db.commit()
    return {"access_token": token, "token_type": "bearer", "expires_in": SESSION_SECONDS, "user": summary}


@router.post("/auth/register", status_code=201)
def register(payload: Register, request: Request, db: Db):
    check_login_request(request)
    rate_limit(db, request, "register", 5)
    salt = secrets.token_hex(16)
    insert = insert_for(db, User).values(
        email=payload.email, display_name=payload.display_name,
        password_salt=salt, password_hash=derive_password(payload.password, salt),
    )
    user = db.scalar(insert.on_conflict_do_nothing(index_elements=[User.email]).returning(User))
    if user is None:
        raise ApiError(409, "account_exists", "An account already exists for this email. Sign in to continue.")
    return establish_session(db, request, user)


@router.post("/auth/login")
def login(payload: Login, request: Request, db: Db):
    check_login_request(request)
    rate_limit(db, request, "login", 10)
    user = db.scalar(select(User).where(User.email == payload.email))
    provided = derive_password(payload.password, user.password_salt if user else "0" * 32)
    expected = user.password_hash if user else "0" * 64
    if not hmac.compare_digest(provided, expected) or user is None:
        raise ApiError(401, "invalid_credentials", "The email or password is incorrect.")
    if user.disabled_at is not None:
        raise ApiError(403, "account_disabled", "This account is disabled.")
    return establish_session(db, request, user)


@router.get("/me")
def me(db: Db, session: SignedIn):
    return account_summary(db, db.get(User, session.user_id))


@router.post("/auth/logout", status_code=204)
def logout(db: Db, session: SignedIn):
    session.revoked_at = timestamp()
    db.commit()
    return Response(status_code=204)
