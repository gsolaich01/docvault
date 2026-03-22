from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from sqlalchemy.orm import Session
import httpx
from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.config import settings
from app.models.user import User
from app.services.usage import log_usage, ensure_subscription

router = APIRouter(prefix="/stt", tags=["stt"])

@router.post("")
async def speech_to_text(
    audio: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    contents = await audio.read()
    duration_seconds = len(contents) / 16000  # estimate: 16kbps mono

    # Call Sarvam STT
    async with httpx.AsyncClient(timeout=30) as client:
        response = await client.post(
            "https://api.sarvam.ai/speech-to-text",
            headers={"api-subscription-key": settings.sarvam_api_key},
            files={"file": (audio.filename, contents, audio.content_type)},
            data={
                "model": "saarika:v2",
                "language_code": "hi-IN",   # handles Hindi + Hinglish auto
                "with_timestamps": False
            }
        )

    if response.status_code != 200:
        raise HTTPException(status_code=502, detail=f"Sarvam STT failed: {response.text}")

    data = response.json()
    transcript = data.get("transcript", "")

    # ✅ Log Sarvam usage
    sub_id = ensure_subscription(db, current_user)
    log_usage(
        db=db,
        user_id=str(current_user.id),
        family_group_id=str(current_user.family_group_id) if current_user.family_group_id else None,
        subscription_id=sub_id,
        service="sarvam",
        action="stt",
        stt_seconds=int(duration_seconds),
        characters=len(transcript)
    )

    # Detect language from transcript content
    is_hindi = detect_hindi_content(transcript)

    return {
        "transcript": transcript,
        "is_hindi": is_hindi,
        "duration_seconds": round(duration_seconds, 1)
    }


def detect_hindi_content(text: str) -> bool:
    """True if Devanagari script OR ≥2 Hinglish keywords found."""
    for char in text:
        if '\u0900' <= char <= '\u097F':
            return True
    hinglish = ['mera','meri','hai','mein','ka','ki','ke','wala','niche',
                'upar','aur','kya','kahan','rakh','rakha','passport','drawer']
    return sum(1 for w in hinglish if w in text.lower()) >= 2
