from sqlalchemy import Column, Boolean, DateTime, Integer, func
from sqlalchemy.dialects.postgresql import UUID
import uuid
from app.core.database import Base

class ReminderSchedule(Base):
    __tablename__ = "reminder_schedules"

    id = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    document_id = Column(UUID(as_uuid=True), nullable=False)
    days_before = Column(Integer, nullable=False)   # 30, 15, 7, 1
    scheduled_at = Column(DateTime(timezone=True), nullable=False)
    sent = Column(Boolean, default=False)
    sent_at = Column(DateTime(timezone=True), nullable=True)
    created_at = Column(DateTime(timezone=True), server_default=func.now())
