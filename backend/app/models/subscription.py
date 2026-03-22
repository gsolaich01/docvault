from sqlalchemy import Column, String, Date, ForeignKey, DateTime
from sqlalchemy.dialects.postgresql import UUID
from app.core.database import Base
import uuid, datetime
from datetime import date, timedelta


class Subscription(Base):
    __tablename__ = "subscriptions"

    id                  = Column(UUID(as_uuid=True), primary_key=True, default=uuid.uuid4)
    plan_id             = Column(UUID(as_uuid=True), ForeignKey("plans.id"), nullable=False)
    owner_user_id       = Column(UUID(as_uuid=True), ForeignKey("users.id"), nullable=False)
    family_group_id     = Column(UUID(as_uuid=True), ForeignKey("family_groups.id"), nullable=True)
    status              = Column(String, default="active")
    billing_cycle_start = Column(Date, default=date.today)
    billing_cycle_end   = Column(Date, default=lambda: date.today() + timedelta(days=30))
    created_at          = Column(DateTime, default=datetime.datetime.utcnow)
