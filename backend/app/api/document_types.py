from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.orm import Session
from typing import List
from uuid import uuid4
from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.user import User
from app.models.document_type import DocumentType
from app.schemas.document_type import DocumentTypeCreate, DocumentTypeResponse

router = APIRouter(prefix="/document-types", tags=["document-types"])

@router.get("/", response_model=List[DocumentTypeResponse])
def list_document_types(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Return defaults + user's custom types
    return db.query(DocumentType).filter(
        (DocumentType.is_default == True) |
        (DocumentType.family_group_id == current_user.family_group_id)
    ).all()

@router.post("/", response_model=DocumentTypeResponse)
def create_document_type(
    payload: DocumentTypeCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if not current_user.family_group_id:
        raise HTTPException(status_code=400, detail="User has no family group")

    doc_type = DocumentType(
        id=uuid4(),
        name=payload.name,
        has_expiry=payload.has_expiry,
        is_default=False,
        family_group_id=current_user.family_group_id
    )
    db.add(doc_type)
    db.commit()
    db.refresh(doc_type)
    return doc_type
