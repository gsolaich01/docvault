from pydantic import BaseModel
from uuid import UUID
from typing import Optional
from datetime import datetime

class DocumentTypeCreate(BaseModel):
    name: str
    has_expiry: bool = True

class DocumentTypeResponse(BaseModel):
    id: UUID
    name: str
    has_expiry: bool
    is_default: bool
    created_at: datetime

    class Config:
        from_attributes = True
