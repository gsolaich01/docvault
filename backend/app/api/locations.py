from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from uuid import uuid4
from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.user import User
from app.models.location import Location
from app.schemas.location import LocationCreate, LocationResponse

router = APIRouter(prefix="/locations", tags=["locations"])

def build_display_name(room: str, furniture: str = None, compartment: str = None) -> str:
    parts = [p for p in [room, furniture, compartment] if p]
    return " > ".join(parts)

@router.post("/", response_model=LocationResponse)
def create_location(
    payload: LocationCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if not current_user.family_group_id:
        raise HTTPException(status_code=400, detail="User has no family group. Create one first.")

    display_name = build_display_name(payload.room, payload.furniture, payload.compartment)

    location = Location(
        id=uuid4(),
        family_group_id=current_user.family_group_id,
        room=payload.room,
        furniture=payload.furniture,
        compartment=payload.compartment,
        display_name=display_name,
        created_by=current_user.id
    )
    db.add(location)
    db.commit()
    db.refresh(location)
    return location

@router.get("/", response_model=List[LocationResponse])
def list_locations(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    return db.query(Location).filter(
        Location.family_group_id == current_user.family_group_id
    ).all()

@router.delete("/{location_id}")
def delete_location(
    location_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    location = db.query(Location).filter(
        Location.id == location_id,
        Location.created_by == current_user.id
    ).first()
    if not location:
        raise HTTPException(status_code=404, detail="Location not found or not yours")
    db.delete(location)
    db.commit()
    return {"message": "Deleted"}
