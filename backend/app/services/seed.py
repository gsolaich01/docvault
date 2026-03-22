from sqlalchemy.orm import Session
from app.models.document_type import DocumentType
from uuid import uuid4
import logging

logger = logging.getLogger(__name__)

DEFAULT_TYPES = [
    {"name": "Warranty", "has_expiry": True},
    {"name": "Insurance", "has_expiry": True},
    {"name": "License", "has_expiry": True},
    {"name": "Bill", "has_expiry": False},
    {"name": "Property", "has_expiry": False},
    {"name": "Medical", "has_expiry": False},
    {"name": "Vehicle", "has_expiry": True},
    {"name": "Passport", "has_expiry": True},
]

def seed_document_types(db: Session):
    try:
        existing = db.query(DocumentType).filter(DocumentType.is_default == True).count()
        if existing > 0:
            return
        for item in DEFAULT_TYPES:
            doc_type = DocumentType(
                id=uuid4(),
                name=item["name"],
                has_expiry=item["has_expiry"],
                is_default=True,
                family_group_id=None
            )
            db.add(doc_type)
        db.commit()
        logger.info(f"✅ Seeded {len(DEFAULT_TYPES)} default document types")
    except Exception as e:
        logger.warning(f"Seed skipped: {e}")
        db.rollback()
