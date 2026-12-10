import re
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, ConfigDict, Field, field_validator
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.security import create_access_token, get_current_user, hash_password, signing_key, verify_password
from app.db.session import get_db
from app.models import User
from app.api.v1.common import record

router = APIRouter()


class LoginRequest(BaseModel):
    model_config = ConfigDict(extra="forbid")
    email: str = Field(max_length=320)
    password: str = Field(min_length=1, max_length=72)

    @field_validator("email")
    @classmethod
    def email_valid(cls, value):
        value = value.strip().lower()
        if not re.fullmatch(r"[^\s@]+@[^\s@]+\.[^\s@]+", value):
            raise ValueError("Invalid email address")
        return value

    @field_validator("password")
    @classmethod
    def password_valid(cls, value):
        if len(value.encode("utf-8")) > 72:
            raise ValueError("Password must be at most 72 UTF-8 bytes")
        return value


class RegisterRequest(LoginRequest):
    full_name: str = Field(min_length=1, max_length=200)
    password: str = Field(min_length=8, max_length=72)

    @field_validator("full_name")
    @classmethod
    def name_valid(cls, value):
        if not value.strip():
            raise ValueError("Name is required")
        return value.strip()


def auth_result(user):
    return {"access_token": create_access_token(user.id), "token_type": "bearer",
            "user": record(user, ("password_hash",))}


@router.post("/auth/register", status_code=201)
def register(body: RegisterRequest, db: Session = Depends(get_db)):
    signing_key()
    user = User(email=body.email, full_name=body.full_name, password_hash=hash_password(body.password))
    db.add(user)
    try:
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(409, "Email is already registered") from None
    return auth_result(user)


@router.post("/auth/login")
def login(body: LoginRequest, db: Session = Depends(get_db)):
    user = db.scalar(select(User).where(User.email == body.email))
    if not user or not verify_password(body.password, user.password_hash):
        raise HTTPException(401, "Invalid email or password")
    return auth_result(user)


@router.post("/auth/logout")
def logout():
    return {"status": "logged_out"}


@router.get("/me")
def me(user=Depends(get_current_user)):
    return record(user, ("password_hash",))
