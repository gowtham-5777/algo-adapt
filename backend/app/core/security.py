"""Password and stateless bearer authentication. Secrets never leave the server."""
from datetime import datetime, timedelta, timezone

import bcrypt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from jose import JWTError, jwt
from sqlalchemy.orm import Session

from app.core.config import settings
from app.db.session import get_db
from app.models import User

bearer = HTTPBearer(auto_error=False)


def hash_password(password: str) -> str:
    return bcrypt.hashpw(password.encode("utf-8"), bcrypt.gensalt()).decode()


def verify_password(password: str, password_hash: str) -> bool:
    try:
        return bcrypt.checkpw(password.encode("utf-8"), password_hash.encode())
    except ValueError:
        return False


def signing_key():
    key = settings.jwt_secret.get_secret_value()
    if not key:
        raise HTTPException(503, "Authentication is not configured")
    return key


def create_access_token(user_id: str) -> str:
    now = datetime.now(timezone.utc)
    return jwt.encode({"sub": user_id, "iat": now, "exp": now + timedelta(hours=24)},
                      signing_key(), algorithm="HS256")


def get_optional_user(credentials: HTTPAuthorizationCredentials | None = Depends(bearer),
                      db: Session = Depends(get_db)):
    if credentials is None:
        return None
    try:
        payload = jwt.decode(credentials.credentials, signing_key(), algorithms=["HS256"],
                             options={"require_exp": True, "require_sub": True})
        user = db.get(User, payload["sub"])
        if user is not None:
            return user
    except (JWTError, TypeError, ValueError):
        pass
    raise HTTPException(401, "Invalid or expired token", headers={"WWW-Authenticate": "Bearer"})


def get_current_user(user=Depends(get_optional_user)):
    if user is None:
        raise HTTPException(401, "Authentication required", headers={"WWW-Authenticate": "Bearer"})
    return user
