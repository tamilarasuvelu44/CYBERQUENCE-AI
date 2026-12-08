import hmac

from fastapi import Depends, HTTPException, Request, status
from fastapi.security import OAuth2PasswordBearer
from sqlalchemy.orm import Session

from .database import get_db
from .models import User
from .security import csrf_token_for, decode_token

SESSION_COOKIE = "cq_session"
CSRF_COOKIE = "cq_csrf"
SAFE_METHODS = {"GET", "HEAD", "OPTIONS"}
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/api/auth/login-form", auto_error=False)


def get_current_user(
    request: Request,
    bearer: str | None = Depends(oauth2_scheme),
    db: Session = Depends(get_db),
) -> User:
    """Authenticate with the HttpOnly session cookie (browser) or an Authorization header (Swagger/tests).
    Cookie-authenticated state-changing requests must also carry a matching X-CSRF-Token header."""
    cookie = request.cookies.get(SESSION_COOKIE)
    token = bearer or cookie
    via_cookie = bearer is None and cookie is not None
    user_id = decode_token(token) if token else None
    user = db.get(User, user_id) if user_id else None
    if not user or not user.is_active:
        raise HTTPException(
            status.HTTP_401_UNAUTHORIZED,
            "Invalid or expired session",
            headers={"WWW-Authenticate": "Bearer"},
        )
    if via_cookie and request.method not in SAFE_METHODS:
        sent = request.headers.get("x-csrf-token", "")
        if not hmac.compare_digest(sent, csrf_token_for(cookie)):
            raise HTTPException(status.HTTP_403_FORBIDDEN, "CSRF check failed")
    return user


def require_admin(user: User = Depends(get_current_user)) -> User:
    if user.role != "admin":
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Admin only")
    return user
