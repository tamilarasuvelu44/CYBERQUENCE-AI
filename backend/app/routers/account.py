from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.orm import Session

from ..audit import audit
from ..database import get_db
from ..deps import get_current_user
from ..limiter import limiter
from ..models import User
from ..schemas import PasswordChangeIn, ProfileIn, UserOut
from ..security import hash_password, verify_password

router = APIRouter(prefix="/api/account", tags=["account"])


@router.put("/profile", response_model=UserOut)
def update_profile(
    request: Request,
    data: ProfileIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    user.full_name = data.full_name.strip()
    db.commit()
    audit(db, "profile_updated", user.id, request)
    return user


@router.post("/password", status_code=204)
@limiter.limit("5/minute")
def change_password(
    request: Request,
    data: PasswordChangeIn,
    user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if not verify_password(data.current_password, user.password_hash):
        audit(db, "password_change_failed", user.id, request)
        raise HTTPException(403, "Current password is incorrect")
    user.password_hash = hash_password(data.new_password)
    db.commit()
    audit(db, "password_changed", user.id, request)
