from sqlalchemy import Column, String, Integer, Numeric, DateTime, ForeignKey
from sqlalchemy.dialects.postgresql import UUID
from app.core.database import Base
import uuid, datetime


class UsageLog(Base):
    __tablename__ = "usage_logs"

    id              = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    user_id         = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    subscription_id = Column(UUID(as_uuid=True), ForeignKey("subscriptions.id"), nullable=True)
    family_group_id = Column(UUID(as_uuid=True), ForeignKey("family_groups.id"), nullable=True)
    service         = Column(String, nullable=False)
    action          = Column(String, nullable=False)
    input_tokens    = Column(Integer, default=0)
    output_tokens   = Column(Integer, default=0)
    images_count    = Column(Integer, default=0)
    stt_seconds     = Column(Integer, default=0)
    characters      = Column(Integer, default=0)
    cost_usd        = Column(Numeric(10, 6), default=0)
    cost_inr        = Column(Numeric(10, 4), default=0)
    created_at      = Column(DateTime, default=datetime.datetime.utcnow)
