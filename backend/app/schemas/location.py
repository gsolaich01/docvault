from pydantic import BaseModel
from uuid import UUID
from typing import Optional
from datetime import datetime

class LocationCreate(BaseModel):
    room: str
    furniture: Optional[str] = None
    compartment: Optional[str] = None

class LocationResponse(BaseModel):
    id: UUID
    room: str
    furniture: Optional[str]
    compartment: Optional[str]
    display_name: str
    created_at: datetime

    class Config:
        from_attributes = True
