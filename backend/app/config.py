import os
from functools import lru_cache
from dotenv import load_dotenv

load_dotenv()


class Settings:
    JWT_SECRET_KEY: str = os.getenv("JWT_SECRET_KEY", "")
    JWT_ALGORITHM: str = os.getenv("JWT_ALGORITHM", "HS256")
    JWT_EXPIRE_MINUTES: int = int(os.getenv("JWT_EXPIRE_MINUTES", "120"))

    DATABASE_URL: str = os.getenv("DATABASE_URL", "sqlite:///./cybershield.db")

    ALLOWED_ORIGINS: list = [
        o.strip() for o in os.getenv(
            "ALLOWED_ORIGINS", "http://localhost:5173,http://127.0.0.1:5173"
        ).split(",") if o.strip()
    ]

    ANTHROPIC_API_KEY: str = os.getenv("ANTHROPIC_API_KEY", "")
    ANTHROPIC_MODEL: str = os.getenv("ANTHROPIC_MODEL", "claude-sonnet-4-6")


@lru_cache()
def get_settings() -> Settings:
    settings = Settings()

    if not settings.JWT_SECRET_KEY:
        raise ValueError(
            "JWT_SECRET_KEY is missing. Please configure it in your .env file."
        )

    if len(settings.JWT_SECRET_KEY) < 32:
        raise ValueError(
            "JWT_SECRET_KEY must be at least 32 characters long."
        )

    return settings