from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.config import get_settings
from app.bootstrap import init_db
from app.api import auth, events, alerts, incidents, ai, responses, audit, analytics, demo

settings = get_settings()

app = FastAPI(
    title="CyberShield AI",
    description="AI-Powered Cyber Resilience & Incident Response Platform (Hackathon POC)",
    version="1.0.0",
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.ALLOWED_ORIGINS,  # explicit allow-list, never "*" with credentials
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


@app.on_event("startup")
def on_startup():
    init_db()


@app.get("/api/health")
def health():
    return {"status": "ok", "service": "CyberShield AI Backend"}


app.include_router(auth.router)
app.include_router(events.router)
app.include_router(alerts.router)
app.include_router(incidents.router)
app.include_router(ai.router)
app.include_router(responses.router)
app.include_router(audit.router)
app.include_router(analytics.router)
app.include_router(demo.router)
