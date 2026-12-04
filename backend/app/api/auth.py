from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.models import User
from app.schemas.schemas import LoginRequest, LoginResponse, UserOut
from app.security.auth import verify_password, create_access_token, get_current_user
from app.services.audit_service import record_audit_event

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/login", response_model=LoginResponse)
def login(payload: LoginRequest, db: Session = Depends(get_db)):
    user = db.query(User).filter(User.username == payload.username).first()
    if not user or not verify_password(payload.password, user.hashed_password):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid username or password")

    token = create_access_token({"sub": user.id, "role": user.role.value, "username": user.username})
    record_audit_event(db, event="USER_LOGIN", action="LOGIN", user=user,
                        metadata={"username": user.username})
    return LoginResponse(access_token=token, username=user.username, role=user.role.value)


@router.get("/me", response_model=UserOut)
def me(current_user: User = Depends(get_current_user)):
    return current_user
