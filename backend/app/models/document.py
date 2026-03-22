from sqlalchemy import Column, String, Boolean, DateTime, Date, func, Text
from sqlalchemy.dialects.postgresql import UUID, JSONB
import uuid
from app.core.database import Base

class Document(Base):
    __tablename__ = "documents"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    family_group_id = Column(UUID(as_uuid=True), nullable=False)
    created_by = Column(UUID(as_uuid=True), nullable=False)
    type_id = Column(UUID(as_uuid=True), nullable=False)
    name = Column(String, nullable=False)
    location_id = Column(UUID(as_uuid=True), nullable=True)
    expiry_date = Column(Date, nullable=True)
    file_url = Column(Text, nullable=True)          # encrypted R2 path
    extracted_data = Column(Text, nullable=True)    # encrypted JSON from OCR
    structured_data = Column(JSONB, nullable=True)  # parsed OCR fields (unencrypted)
    notes = Column(Text, nullable=True)
    is_incomplete = Column(Boolean, default=False)  # slot filling incomplete
    created_at = Column(DateTime(timezone=True), server_default=func.now())
    updated_at = Column(DateTime(timezone=True), onupdate=func.now())
