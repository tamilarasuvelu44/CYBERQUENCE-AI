from datetime import UTC, datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Request, Response, status
from fastapi.security import OAuth2PasswordRequestForm
from sqlalchemy import select
from sqlalchemy.orm import Session

from ..audit import audit
from ..config import settings
from ..database import get_db
from ..deps import CSRF_COOKIE, SESSION_COOKIE, get_current_user
from ..limiter import limiter
from ..models import ConsentRecord, User, utcnow
from ..schemas import LoginIn, RegisterIn, TokenOut, UserOut
from ..security import (
    create_access_token,
    csrf_token_for,
    hash_password,
    verify_password,
)

router = APIRouter(prefix="/api/auth", tags=["auth"])

# Pre-computed hash so login timing is similar whether or not the email exists.
_DUMMY_HASH = hash_password("dummy-password-for-timing")


def _aware(dt: datetime) -> datetime:
    return dt if dt.tzinfo else dt.replace(tzinfo=UTC)


def _start_session(response: Response, user: User) -> TokenOut:
    token = create_access_token(user.id)
    max_age = settings.access_token_minutes * 60
    response.set_cookie(
        SESSION_COOKIE,
        token,
        max_age=max_age,
        httponly=True,
        secure=settings.secure_cookies,
        samesite="lax",
        path="/",
    )
    # readable by the page's JavaScript on purpose: it is echoed back in a header (double-submit CSRF defence)
    response.set_cookie(
        CSRF_COOKIE,
        csrf_token_for(token),
        max_age=max_age,
        httponly=False,
        secure=settings.secure_cookies,
        samesite="lax",
        path="/",
    )
    return TokenOut(access_token=token, user=UserOut.model_validate(user))


@router.post("/register", response_model=TokenOut, status_code=201)
@limiter.limit("5/minute")
def register(
    request: Request,
    response: Response,
    data: RegisterIn,
    db: Session = Depends(get_db),
):
    email = data.email.lower()
    if db.scalar(select(User).where(User.email == email)):
        raise HTTPException(status.HTTP_409_CONFLICT, "Email already registered")
    user = User(
        email=email,
        full_name=data.full_name.strip(),
        password_hash=hash_password(data.password),
    )
    user.consents.append(ConsentRecord(purpose="terms", granted=True))
    db.add(user)
    db.commit()
    db.refresh(user)
    audit(db, "register", user.id, request)
    return _start_session(response, user)


def _authenticate(db: Session, request: Request, email: str, password: str) -> User:
    user = db.scalar(select(User).where(User.email == email.lower()))
    now = utcnow()
    if user and user.locked_until and _aware(user.locked_until) > now:
        audit(db, "login_blocked_locked", user.id, request)
        raise HTTPException(
            status.HTTP_429_TOO_MANY_REQUESTS,
            "Too many failed attempts. Try again in a few minutes.",
        )
    ok = verify_password(password, user.password_hash if user else _DUMMY_HASH)
    if not user or not ok or not user.is_active:
        if user:
            user.failed_logins += 1
            if user.failed_logins >= settings.max_failed_logins:
                user.locked_until = now + timedelta(minutes=settings.lockout_minutes)
                user.failed_logins = 0
            db.commit()
        audit(db, "login_failure", user.id if user else None, request)
        raise HTTPException(status.HTTP_401_UNAUTHORIZED, "Incorrect email or password")
    user.failed_logins, user.locked_until = 0, None
    db.commit()
    audit(db, "login_success", user.id, request)
    return user


@router.post("/login", response_model=TokenOut)
@limiter.limit("10/minute")
def login(
    request: Request, response: Response, data: LoginIn, db: Session = Depends(get_db)
):
    return _start_session(
        response, _authenticate(db, request, data.email, data.password)
    )


@router.post("/login-form", response_model=TokenOut, include_in_schema=False)
@limiter.limit("10/minute")
def login_form(
    request: Request,
    response: Response,
    form: OAuth2PasswordRequestForm = Depends(),
    db: Session = Depends(get_db),
):
    """Lets the Swagger 'Authorize' button work."""
    return _start_session(
        response, _authenticate(db, request, form.username, form.password)
    )


@router.post("/logout", status_code=204)
def logout(response: Response):
    response.delete_cookie(SESSION_COOKIE, path="/")
    response.delete_cookie(CSRF_COOKIE, path="/")


@router.get("/me", response_model=UserOut)
def me(user: User = Depends(get_current_user)):
    return user
