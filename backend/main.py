from fastapi import FastAPI, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text
from sqlalchemy.orm import Session
from app.core.config import settings
from app.core.database import SessionLocal, get_db
from app.models.user import User
from app.core.dependencies import get_current_user
from app.api.auth import router as auth_router
from app.api.locations import router as locations_router
from app.api.document_types import router as document_types_router
from app.services.seed import seed_document_types
from apscheduler.schedulers.background import BackgroundScheduler
from app.services.reminder import check_and_send_reminders
from alembic.config import Config
from alembic import command
from app.api.documents import router as documents_router
from app.api.assistant import router as assistant_router
from app.api.files import router as files_router
from app.services.usage import get_monthly_usage

app = FastAPI(
    title="DocVault API",
    version="0.1.0"
)


app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/health")
def health_check():
    return {
        "status": "ok",
        "service": "docvault-api",
        "env": settings.app_env
    }

@app.get("/health/db")
def db_health_check():
    try:
        db = SessionLocal()
        db.execute(text("SELECT 1"))
        db.close()
        return {"status": "ok", "database": "connected"}
    except Exception as e:
        return {"status": "error", "database": str(e)}

app.include_router(auth_router)
app.include_router(locations_router)
app.include_router(document_types_router)
app.include_router(documents_router)
app.include_router(assistant_router)
app.include_router(files_router)

@app.get("/api/usage/summary")
def usage_summary(db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    family_group_id = str(current_user.family_group_id) if current_user.family_group_id else None
    data = get_monthly_usage(db, str(current_user.id), family_group_id)

    limits = {
        "starter":    {"images": 30,   "stt_minutes": 30,  "gpt_tokens": 500000},
        "family":     {"images": 200,  "stt_minutes": 90,  "gpt_tokens": 2000000},
        "enterprise": {"images": 1000, "stt_minutes": 60,  "gpt_tokens": 3000000},
        "godmode":    {"images": -1,   "stt_minutes": -1,  "gpt_tokens": -1},
    }
    plan = getattr(current_user, "plan", "starter") or "starter"
    data["limits"] = limits.get(plan, limits["starter"])
    data["plan"] = plan
    return data

#app.mount("/static", StaticFiles(directory="static", html=True), name="static")


@app.on_event("startup")
def on_startup():
    # Run migrations automatically
    alembic_cfg = Config("/app/alembic.ini")
    command.upgrade(alembic_cfg, "head")

    # Then seed
    db = SessionLocal()
    try:
        seed_document_types(db)
    finally:
        db.close()

    scheduler = BackgroundScheduler()
    scheduler.add_job(check_and_send_reminders, 'cron', hour=9, minute=0)
    scheduler.start()

# @app.get("/test/reminders")
# def test_reminders():
#     from app.services.reminder import check_and_send_reminders
#     check_and_send_reminders()
#     return {"status": "reminders triggered"}
app.mount("/", StaticFiles(directory="static", html=True), name="static")