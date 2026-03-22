from pydantic import BaseModel
from uuid import UUID
from typing import Optional
from datetime import datetime, date

class DocumentCreate(BaseModel):
    name: str
    type_id: UUID
    location_id: Optional[UUID] = None
    expiry_date: Optional[date] = None
    notes: Optional[str] = None
    is_incomplete: bool = False

class DocumentResponse(BaseModel):
    id: UUID
    name: str
    type_id: UUID
    location_id: Optional[UUID]
    expiry_date: Optional[date]
    notes: Optional[str]
    is_incomplete: bool
    file_url: Optional[str]
    created_at: datetime

    class Config:
        from_attributes = True

class DocumentWithDetails(DocumentResponse):
    type_name: Optional[str] = None
    location_display_name: Optional[str] = None
    days_until_expiry: Optional[int] = None
    structured_data: Optional[dict] = None

class DocumentUpdate(BaseModel):
    name: Optional[str] = None
    type_id: Optional[UUID] = None
    location_id: Optional[UUID] = None
    expiry_date: Optional[date] = None
    notes: Optional[str] = None
    is_incomplete: Optional[bool] = None
    structured_data: Optional[dict] = None
