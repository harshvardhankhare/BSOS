from datetime import UTC, datetime

import jwt
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import select
from sqlalchemy.exc import IntegrityError
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.database import get_db
from app.core.security import (
    create_access_token,
    create_refresh_token,
    digest_token,
    hash_password,
    verify_password,
)
from app.dependencies import Principal, current_principal
from app.models import Business, RefreshSession, User
from app.schemas import LoginIn, RefreshIn, RegisterIn, TokenPair

router = APIRouter(prefix="/auth", tags=["authentication"])


def token_pair(db: Session, user: User) -> TokenPair:
    refresh, digest, expires_at = create_refresh_token()
    db.add(RefreshSession(user_id=user.id, token_hash=digest, expires_at=expires_at))
    db.flush()
    return TokenPair(
        access_token=create_access_token(user.id, user.business_id, user.role),
        refresh_token=refresh,
        expires_in=settings.access_token_minutes * 60,
    )


@router.post("/register", response_model=TokenPair, status_code=201)
def register(payload: RegisterIn, db: Session = Depends(get_db)) -> TokenPair:
    business = Business(name=payload.business_name.strip(), currency=payload.currency.upper())
    user = User(
        business=business,
        email=str(payload.email).lower(),
        full_name=payload.full_name.strip(),
        password_hash=hash_password(payload.password),
        role="owner",
    )
    db.add(user)
    try:
        db.flush()
        pair = token_pair(db, user)
        db.commit()
    except IntegrityError:
        db.rollback()
        raise HTTPException(status_code=409, detail="Unable to register account") from None
    return pair


@router.post("/login", response_model=TokenPair)
def login(payload: LoginIn, db: Session = Depends(get_db)) -> TokenPair:
    user = db.scalar(select(User).where(User.email == str(payload.email).lower()))
    if user is None or not user.is_active or not verify_password(payload.password, user.password_hash):
        raise HTTPException(status_code=401, detail="Invalid email or password")
    pair = token_pair(db, user)
    db.commit()
    return pair


@router.post("/refresh", response_model=TokenPair)
def refresh(payload: RefreshIn, db: Session = Depends(get_db)) -> TokenPair:
    session = db.scalar(
        select(RefreshSession).where(RefreshSession.token_hash == digest_token(payload.refresh_token)).with_for_update()
    )
    now = datetime.now(UTC)
    if session is None or session.revoked_at is not None or session.expires_at <= now:
        raise HTTPException(status_code=401, detail="Invalid refresh token")
    user = db.get(User, session.user_id)
    if user is None or not user.is_active:
        raise HTTPException(status_code=401, detail="Invalid refresh token")
    session.revoked_at = now
    pair = token_pair(db, user)
    db.commit()
    return pair


@router.post("/logout", status_code=204)
def logout(payload: RefreshIn, db: Session = Depends(get_db)) -> None:
    session = db.scalar(select(RefreshSession).where(RefreshSession.token_hash == digest_token(payload.refresh_token)))
    if session is not None and session.revoked_at is None:
        session.revoked_at = datetime.now(UTC)
        db.commit()


@router.get("/me")
def me(principal: Principal = Depends(current_principal), db: Session = Depends(get_db)) -> dict[str, str]:
    user = db.get(User, principal.user_id)
    return {"id": user.id, "business_id": user.business_id, "name": user.full_name, "email": user.email, "role": user.role}

