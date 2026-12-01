"""Module 1: Identity and Access API endpoints."""

from datetime import datetime, timezone

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_current_user_and_token
from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import (
    client_ip,
    create_access_token,
    hash_password,
    rate_limiter,
    verify_password,
)
from app.models.models import RevokedToken, User
from app.schemas.schemas import (
    TokenResponse,
    UserLoginRequest,
    UserProfileResponse,
    UserRegisterRequest,
)
from app.services.activity_service import log_activity

router = APIRouter(prefix="/auth", tags=["Authentication"])


@router.post("/register", response_model=TokenResponse, status_code=status.HTTP_201_CREATED)
def register(
    payload: UserRegisterRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    settings = get_settings()
    rate_limiter.check(f"auth:reg:{client_ip(request)}", settings.RATE_LIMIT_AUTH_PER_MINUTE)

    normalized_email = payload.email.strip().lower()
    existing = db.query(User).filter(User.email == normalized_email).first()
    if existing:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail="An account with this email address already exists.",
        )

    user = User(
        email=normalized_email,
        hashed_password=hash_password(payload.password),
        full_name=payload.full_name.strip(),
        headline=payload.headline.strip() if payload.headline else None,
        target_role=payload.target_role.strip() if payload.target_role else None,
        location=payload.location.strip() if payload.location else None,
    )
    db.add(user)
    db.flush()

    log_activity(db, user.id, "account_created", "Registered NEXUS AI workspace account.", "user", user.id)
    db.commit()
    db.refresh(user)

    token, _jti, _exp = create_access_token(user.id)
    return TokenResponse(
        access_token=token,
        expires_in_seconds=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=UserProfileResponse.model_validate(user),
    )


@router.post("/login", response_model=TokenResponse)
def login(
    payload: UserLoginRequest,
    request: Request,
    db: Session = Depends(get_db),
):
    settings = get_settings()
    rate_limiter.check(f"auth:login:{client_ip(request)}", settings.RATE_LIMIT_AUTH_PER_MINUTE)

    normalized_email = payload.email.strip().lower()
    user = db.query(User).filter(User.email == normalized_email, User.is_active.is_(True)).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid email or password.",
        )

    log_activity(db, user.id, "login", "Signed in to NEXUS AI.", "user", user.id)
    db.commit()

    token, _jti, _exp = create_access_token(user.id)
    return TokenResponse(
        access_token=token,
        expires_in_seconds=settings.ACCESS_TOKEN_EXPIRE_MINUTES * 60,
        user=UserProfileResponse.model_validate(user),
    )


@router.post("/logout", status_code=status.HTTP_200_OK)
def logout(
    auth_ctx: tuple[User, dict] = Depends(get_current_user_and_token),
    db: Session = Depends(get_db),
):
    user, payload = auth_ctx
    exp_ts = payload.get("exp")
    expires_at = (
        datetime.fromtimestamp(exp_ts, tz=timezone.utc)
        if exp_ts
        else datetime.now(timezone.utc)
    )
    revoked = RevokedToken(
        jti=payload["jti"],
        user_id=user.id,
        expires_at=expires_at,
    )
    db.add(revoked)
    log_activity(db, user.id, "logout", "Signed out of NEXUS AI.", "user", user.id)
    db.commit()
    return {"message": "Successfully signed out."}


@router.get("/me", response_model=UserProfileResponse)
def get_me(current_user: User = Depends(get_current_user)):
    return UserProfileResponse.model_validate(current_user)
