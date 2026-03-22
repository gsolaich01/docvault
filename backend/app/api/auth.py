from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from pydantic import BaseModel
from app.core.database import get_db
from app.core.config import settings
from app.core.security import create_access_token
from app.core.dependencies import get_current_user
from app.models.user import User
import redis, uuid, json
from app.models.family import FamilyGroup
from app.models.plan import Plan
from app.models.subscription import Subscription
from uuid import uuid4
import uuid

router = APIRouter(prefix="/auth", tags=["auth"])
r = redis.from_url(settings.redis_url)

class SendOTPRequest(BaseModel):
    phone: str

class VerifyOTPRequest(BaseModel):
    phone: str
    otp: str

@router.post("/send-otp")
def send_otp(payload: SendOTPRequest):
    otp = settings.otp_bypass_code if settings.otp_bypass else "______"  # Fast2SMS later
    r.setex(f"otp:{payload.phone}", 300, otp)  # expires in 5 mins
    return {"message": "OTP sent", "debug_otp": otp if settings.otp_bypass else None}

@router.post("/verify-otp")
def verify_otp(payload: VerifyOTPRequest, db: Session = Depends(get_db)):
    stored_otp = r.get(f"otp:{payload.phone}")
    if not stored_otp:
        raise HTTPException(status_code=400, detail="OTP expired or not found")
    if stored_otp.decode() != payload.otp:
        raise HTTPException(status_code=400, detail="Invalid OTP")

    # Get or create user
    user = db.query(User).filter(User.phone == payload.phone).first()
    if not user:
        user = User(id=uuid.uuid4(), phone=payload.phone)
        db.add(user)
        db.commit()
        db.refresh(user)

        # Auto-assign starter plan on registration
        starter_plan = db.query(Plan).filter(Plan.name == "starter").first()
        if starter_plan:
            sub = Subscription(
                id=uuid4(),
                plan_id=starter_plan.id,
                owner_user_id=user.id,
                family_group_id=user.family_group_id,
                status="active",
            )
            db.add(sub)
            user.subscription_id = sub.id
            db.commit()

    r.delete(f"otp:{payload.phone}")
    token = create_access_token(str(user.id))
    return {"access_token": token, "token_type": "bearer", "user_id": str(user.id)}

@router.get("/me")
def get_me(current_user: User = Depends(get_current_user)):
    return {
        "id": str(current_user.id),
        "phone": current_user.phone,
        "full_name": current_user.full_name
    }

@router.post("/create-family")
def create_family(
    name: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if current_user.family_group_id:
        return {"message": "Already in a family group", "family_group_id": str(current_user.family_group_id)}

    family = FamilyGroup(id=uuid4(), name=name, created_by=current_user.id)
    db.add(family)

    current_user.family_group_id = family.id
    db.commit()
    db.refresh(current_user)

    return {"family_group_id": str(family.id), "name": name}