from datetime import datetime, timedelta, timezone

import bcrypt
import jwt
from fastapi import Depends
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy import select
from sqlalchemy.orm import Session

from app.config import settings
from app.database import get_db
from app.exceptions import AppProblemError
from app.models import User

oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/v1/auth/login", auto_error=False)


def hash_password(plain_password: str) -> str:
    """Hash a password with bcrypt."""
    salt = bcrypt.gensalt(rounds=10)
    return bcrypt.hashpw(plain_password.encode("utf-8"), salt).decode("utf-8")


def verify_password(plain_password: str, hashed_password: str) -> bool:
    """Verify a plaintext password against a stored bcrypt hash."""
    return bcrypt.checkpw(plain_password.encode("utf-8"), hashed_password.encode("utf-8"))


def create_access_token(user: User) -> str:
    """Create a signed HS256 JWT containing user identity and role."""
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user.id),
        "email": user.email,
        "role": user.role,
        "iat": int(now.timestamp()),
        "exp": int((now + timedelta(minutes=settings.jwt_expire_minutes)).timestamp()),
    }
    return jwt.encode(payload, settings.jwt_secret_key, algorithm=settings.jwt_algorithm)


def decode_access_token(token: str) -> dict:
    """Decode and validate a JWT access token."""
    try:
        return jwt.decode(token, settings.jwt_secret_key, algorithms=[settings.jwt_algorithm])
    except jwt.PyJWTError as exc:
        raise AppProblemError(
            status_code=401,
            title="Invalid Authentication Token",
            detail="Authentication token is missing, expired, or invalid.",
            error_type="https://example.local/problems/unauthorized",
        ) from exc


def get_current_user(
    token: str | None = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    """FastAPI dependency returning the authenticated User or raising 401."""
    if not token:
        raise AppProblemError(
            status_code=401,
            title="Authentication Required",
            detail="Missing bearer token.",
            error_type="https://example.local/problems/unauthorized",
        )
    payload = decode_access_token(token)
    user_id = payload.get("sub")
    if not user_id or not str(user_id).isdigit():
        raise AppProblemError(
            status_code=401,
            title="Invalid Authentication Token",
            detail="Token subject is malformed.",
            error_type="https://example.local/problems/unauthorized",
        )
    user = db.scalar(select(User).where(User.id == int(user_id)))
    if user is None:
        raise AppProblemError(
            status_code=401,
            title="Authentication Failed",
            detail="User account no longer exists.",
            error_type="https://example.local/problems/unauthorized",
        )
    return user


def require_agent(current_user: User = Depends(get_current_user)) -> User:
    """Enforce that the caller has support agent privileges."""
    if current_user.role != "agent":
        raise AppProblemError(
            status_code=403,
            title="Forbidden",
            detail="Only support agents can perform this action.",
            error_type="https://example.local/problems/forbidden",
        )
    return current_user
