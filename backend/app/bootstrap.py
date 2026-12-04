from sqlalchemy.orm import Session

from app.database import Base, engine, SessionLocal
from app.models.models import User, RoleEnum
from app.security.auth import hash_password

DEMO_ACCOUNTS = [
    ("admin", "Admin@123", RoleEnum.ADMIN),
    ("analyst", "Analyst@123", RoleEnum.SECURITY_ANALYST),
    ("viewer", "Viewer@123", RoleEnum.VIEWER),
]


def init_db():
    Base.metadata.create_all(bind=engine)
    db: Session = SessionLocal()
    try:
        for username, password, role in DEMO_ACCOUNTS:
            existing = db.query(User).filter(User.username == username).first()
            if not existing:
                user = User(
                    username=username,
                    hashed_password=hash_password(password),
                    role=role,
                    is_demo_account=True,
                )
                db.add(user)
        db.commit()
    finally:
        db.close()
