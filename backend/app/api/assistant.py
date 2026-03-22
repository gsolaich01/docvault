from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from typing import Optional
from uuid import uuid4
from datetime import datetime
from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.user import User
from app.models.document import Document
from app.models.document_type import DocumentType
from app.models.location import Location
from app.services.nlp import parse_intent
from app.services.usage import log_usage
from app.schemas.document import DocumentWithDetails
from app.api.documents import enrich_document
import redis
import json
from app.core.config import settings

router = APIRouter(prefix="/assistant", tags=["assistant"])
r = redis.from_url(settings.redis_url)

SESSION_TTL = 600  # 10 minutes

class AssistantMessage(BaseModel):
    message: str
    session_id: Optional[str] = None
    stt_seconds: Optional[float] = 0   # frontend sends recording duration

def get_session(session_id: str) -> dict:
    data = r.get(f"session:{session_id}")
    return json.loads(data) if data else {}

def save_session(session_id: str, data: dict):
    r.setex(f"session:{session_id}", SESSION_TTL, json.dumps(data))

def clear_session(session_id: str):
    r.delete(f"session:{session_id}")

@router.post("/chat")
def chat(
    payload: AssistantMessage,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    session_id = payload.session_id or str(uuid4())
    context = get_session(session_id)

    # Log Sarvam STT if voice was used
    if payload.stt_seconds and payload.stt_seconds > 0:
        log_usage(
            db=db,
            user_id=str(current_user.id),
            family_group_id=str(current_user.family_group_id) if current_user.family_group_id else None,
            subscription_id=str(current_user.subscription_id) if current_user.subscription_id else None,
            service="sarvam",
            action="stt",
            stt_seconds=int(payload.stt_seconds)
        )

    parsed, input_tokens, output_tokens = parse_intent(payload.message, context.get("collected"))

    log_usage(
        db=db,
        user_id=str(current_user.id),
        family_group_id=str(current_user.family_group_id) if current_user.family_group_id else None,
        subscription_id=str(current_user.subscription_id) if current_user.subscription_id else None,
        service="gpt",
        action="chat",
        input_tokens=input_tokens,
        output_tokens=output_tokens
    )

    # Merge newly parsed fields into context
    collected = context.get("collected", {})
    if parsed.get("document_name"):
        collected["document_name"] = parsed["document_name"]
    if parsed.get("document_type"):
        collected["document_type"] = parsed["document_type"]
    if parsed.get("location"):
        loc = parsed["location"]
        if loc.get("room"):
            collected.setdefault("location", {})
            collected["location"]["room"] = loc["room"]
        if loc.get("furniture"):
            collected.setdefault("location", {})
            collected["location"]["furniture"] = loc["furniture"]
        if loc.get("compartment"):
            collected.setdefault("location", {})
            collected["location"]["compartment"] = loc["compartment"]
    if parsed.get("expiry_date"):
        collected["expiry_date"] = parsed["expiry_date"]
    if parsed.get("notes"):
        collected["notes"] = parsed["notes"]

    context["collected"] = collected
    context["intent"] = parsed.get("intent", "UNKNOWN")

    # If still missing fields — ask next question
    if parsed.get("missing_mandatory") and len(parsed["missing_mandatory"]) > 0:
        save_session(session_id, context)
        return {
            "session_id": session_id,
            "status": "incomplete",
            "message": parsed["next_question"],
            "collected": collected
        }

    # All fields collected — execute intent
    intent = parsed.get("intent") or context.get("intent")
    clear_session(session_id)

    if intent == "STORE":
        return _handle_store(collected, current_user, db, session_id)

    elif intent == "RETRIEVE_BY_LOCATION":
        return _handle_retrieve_by_location(collected, current_user, db)

    elif intent == "RETRIEVE_BY_TYPE":
        return _handle_retrieve_by_type(collected, current_user, db)

    elif intent == "LIST_EXPIRING":
        return _handle_list_expiring(current_user, db)

    return {"session_id": session_id, "status": "unknown", "message": "I didn't understand. Try again."}


def _handle_store(collected: dict, user: User, db: Session, session_id: str):
    # Find or match document type
    type_name = collected.get("document_type", "").lower()
    doc_type = db.query(DocumentType).filter(
        DocumentType.name.ilike(f"%{type_name}%")
    ).first()
    if not doc_type:
        return {"status": "error", "message": f"Document type '{type_name}' not found."}

    # Find or create location
    loc_data = collected.get("location", {})
    location = None
    if loc_data.get("room"):
        location = db.query(Location).filter(
            Location.family_group_id == user.family_group_id,
            Location.room.ilike(loc_data["room"])
        ).first()
        if not location:
            from app.api.locations import build_display_name
            location = Location(
                id=uuid4(),
                family_group_id=user.family_group_id,
                room=loc_data["room"],
                furniture=loc_data.get("furniture"),
                compartment=loc_data.get("compartment"),
                display_name=build_display_name(
                    loc_data["room"],
                    loc_data.get("furniture"),
                    loc_data.get("compartment")
                ),
                created_by=user.id
            )
            db.add(location)
            db.flush()

    expiry = None
    if collected.get("expiry_date"):
        from datetime import date
        expiry = datetime.strptime(collected["expiry_date"], "%Y-%m-%d").date()

    doc = Document(
        id=uuid4(),
        family_group_id=user.family_group_id,
        created_by=user.id,
        type_id=doc_type.id,
        name=collected["document_name"],
        location_id=location.id if location else None,
        expiry_date=expiry,
        notes=collected.get("notes")
    )
    db.add(doc)
    db.commit()
    db.refresh(doc)
    return {
        "session_id": session_id,
        "status": "saved",
        "message": f"✅ Saved! '{doc.name}' stored at {location.display_name if location else 'unknown location'}.",
        "document": enrich_document(doc, db)
    }


def _handle_retrieve_by_location(collected: dict, user: User, db: Session):
    loc_data = collected.get("location", {})
    query = db.query(Document).filter(Document.family_group_id == user.family_group_id)
    locations = db.query(Location).filter(
        Location.family_group_id == user.family_group_id,
        Location.room.ilike(f"%{loc_data.get('room', '')}%")
    ).all()
    if not locations:
        return {"status": "not_found", "message": "No documents found at that location."}
    location_ids = [l.id for l in locations]
    docs = query.filter(Document.location_id.in_(location_ids)).all()
    return {
        "status": "found",
        "count": len(docs),
        "documents": [enrich_document(d, db) for d in docs]
    }


def _handle_retrieve_by_type(collected: dict, user: User, db: Session):
    type_name = collected.get("document_type", "")
    doc_type = db.query(DocumentType).filter(
        DocumentType.name.ilike(f"%{type_name}%")
    ).first()
    if not doc_type:
        return {"status": "not_found", "message": f"No type '{type_name}' found."}
    docs = db.query(Document).filter(
        Document.family_group_id == user.family_group_id,
        Document.type_id == doc_type.id
    ).all()
    return {
        "status": "found",
        "count": len(docs),
        "documents": [enrich_document(d, db) for d in docs]
    }


def _handle_list_expiring(user: User, db: Session):
    from datetime import date, timedelta
    threshold = date.today() + timedelta(days=30)
    docs = db.query(Document).filter(
        Document.family_group_id == user.family_group_id,
        Document.expiry_date != None,
        Document.expiry_date <= threshold
    ).order_by(Document.expiry_date).all()
    return {
        "status": "found",
        "count": len(docs),
        "documents": [enrich_document(d, db) for d in docs]
    }
