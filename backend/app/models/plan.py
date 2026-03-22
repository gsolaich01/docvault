from sqlalchemy import Column, String, Numeric, Integer, Boolean, DateTime
from sqlalchemy.dialects.postgresql import UUID
from app.core.database import Base
import uuid, datetime


class Plan(Base):
    __tablename__ = "plans"

    id                = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    name              = Column(String, unique=True, nullable=False)
    display_name      = Column(String)
    price_inr         = Column(Numeric(10, 2))
    max_users         = Column(Integer, default=1)
    images_limit      = Column(Integer, default=0)
    stt_minutes_limit = Column(Integer, default=0)
    gpt_tokens_limit  = Column(Integer, default=0)
    is_shared_pool    = Column(Boolean, default=False)
    is_active         = Column(Boolean, default=True)
    created_at        = Column(DateTime, default=datetime.datetime.utcnow)
