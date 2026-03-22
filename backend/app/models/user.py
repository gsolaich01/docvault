from sqlalchemy import Column, String, Boolean, DateTime, ForeignKey, func
from sqlalchemy.dialects.postgresql import UUID
import uuid
from app.core.database import Base

class User(Base):
    __tablename__ = "users"

    id               = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    phone            = Column(String, unique=True, nullable=True)
    email            = Column(String, unique=True, nullable=True)
    full_name        = Column(String, nullable=True)
    is_active        = Column(Boolean, default=True)
    telegram_chat_id = Column(String, nullable=True)
    family_group_id  = Column(UUID(as_uuid=True), ForeignKey("family_groups.id"), nullable=True)
    subscription_id  = Column(UUID(as_uuid=True), ForeignKey("subscriptions.id"), nullable=True)
    plan             = Column(String, default="starter")
    created_at       = Column(DateTime(timezone=True), server_default=func.now())
    updated_at       = Column(DateTime(timezone=True), onupdate=func.now())
