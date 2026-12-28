"""Auth: register, login, me."""

from __future__ import annotations

from secrets import token_urlsafe
from typing import Annotated
from uuid import uuid4

from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel, EmailStr, Field
from sqlalchemy.orm import Session

from database import get_db
from dependencies.deps import get_current_user
from models.db_models import User
from services import auth_service

router = APIRouter(prefix="/auth", tags=["auth"])


class RegisterBody(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8)


class LoginBody(BaseModel):
    email: EmailStr
    password: str


class TokenOut(BaseModel):
    access_token: str
    token_type: str = "bearer"


class UserOut(BaseModel):
    id: int
    email: str

    class Config:
        from_attributes = True


@router.post("/register", response_model=TokenOut)
def register(body: RegisterBody, db: Annotated[Session, Depends(get_db)]):
    try:
        user = auth_service.register_user(db, body.email, body.password)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e)) from e
    token = auth_service.create_access_token(user.id)
    return TokenOut(access_token=token)


@router.post("/login", response_model=TokenOut)
def login(body: LoginBody, db: Annotated[Session, Depends(get_db)]):
    user = auth_service.authenticate(db, body.email, body.password)
    if not user:
        raise HTTPException(status_code=401, detail="Invalid email or password")
    return TokenOut(access_token=auth_service.create_access_token(user.id))


@router.post("/guest", response_model=TokenOut)
def guest(db: Annotated[Session, Depends(get_db)]):
    """A private throw-away account, so visitors can try every page without signing up."""
    # shortcut: guests are never deleted, add a clean-up once the database is permanent.
    user = auth_service.register_user(db, f"guest-{uuid4().hex[:12]}@example.com", token_urlsafe(24))
    return TokenOut(access_token=auth_service.create_access_token(user.id))


@router.get("/me", response_model=UserOut)
def me(user: Annotated[User, Depends(get_current_user)]):
    return UserOut(id=user.id, email=user.email)
