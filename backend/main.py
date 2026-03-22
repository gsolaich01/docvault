from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import text
from app.core.config import settings
from app.core.database import SessionLocal
from app.api.auth import router as auth_router
from app.api.locations import router as locations_router
from app.api.document_types import router as document_types_router
from app.services.seed import seed_document_types
from app.api.documents import router as documents_router
from app.api.assistant import router as assistant_router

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

@app.on_event("startup")
def on_startup():
    db = SessionLocal()
    try:
        seed_document_types(db)
    finally:
        db.close()