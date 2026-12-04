from typing import List

from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session

from app.database import get_db
from app.models.models import Alert, User
from app.schemas.schemas import AlertOut
from app.security.auth import get_current_user

router = APIRouter(prefix="/api/alerts", tags=["alerts"])


@router.get("", response_model=List[AlertOut])
def list_alerts(limit: int = 200, db: Session = Depends(get_db), user: User = Depends(get_current_user)):
    return db.query(Alert).order_by(Alert.created_at.desc()).limit(min(limit, 1000)).all()
