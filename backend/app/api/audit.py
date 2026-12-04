from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.models import AuditLog, User
from app.schemas.schemas import AuditLogOut, AuditVerifyOut
from app.security.auth import get_current_user
from app.services.audit_service import verify_audit_chain

router = APIRouter(prefix="/api/audit", tags=["audit"])


@router.get("", response_model=List[AuditLogOut])
def list_audit_logs(limit: int = 300, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return db.query(AuditLog).order_by(AuditLog.seq.desc()).limit(min(limit, 1000)).all()


@router.get("/verify", response_model=AuditVerifyOut)
def verify(db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return verify_audit_chain(db)
