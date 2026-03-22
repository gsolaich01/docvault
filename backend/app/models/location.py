from sqlalchemy import Column, String, DateTime, func, JSON
from sqlalchemy.dialects.postgresql import UUID
import uuid
from app.core.database import Base

class Location(Base):
    __tablename__ = "locations"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    family_group_id = Column(UUID(as_uuid=True), nullable=False)
    room = Column(String, nullable=False)
    furniture = Column(String, nullable=True)
    compartment = Column(String, nullable=True)
    display_name = Column(String, nullable=False)
    created_by = Column(UUID(as_uuid=True), nullable=False)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
