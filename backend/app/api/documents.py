from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy.orm import Session
from typing import List, Optional
from uuid import uuid4, UUID
from datetime import date
from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.models.user import User
from app.models.document import Document
from app.models.document_type import DocumentType
from app.models.location import Location
from app.models.family import FamilyGroup
from app.schemas.document import DocumentCreate, DocumentResponse, DocumentWithDetails, DocumentUpdate

router = APIRouter(prefix="/documents", tags=["documents"])

def enrich_document(doc: Document, db: Session) -> DocumentWithDetails:
    result = DocumentWithDetails.model_validate(doc)
    doc_type = db.query(DocumentType).filter(DocumentType.id == doc.type_id).first()
    if doc_type:
        result.type_name = doc_type.name
    if doc.location_id:
        location = db.query(Location).filter(Location.id == doc.location_id).first()
        if location:
            result.location_display_name = location.display_name
    if doc.expiry_date:
        result.days_until_expiry = (doc.expiry_date - date.today()).days
    result.file_url = None  # never expose raw R2 key; use /files/view/{id} instead
    return result

@router.post("/", response_model=DocumentWithDetails)
def create_document(
    payload: DocumentCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    # Auto-create a personal family group if user doesn't have one
    if not current_user.family_group_id:
        group = FamilyGroup(
            id=uuid4(),
            name=f"{current_user.full_name or 'My'} Vault",
            created_by=current_user.id
        )
        db.add(group)
        db.flush()
        current_user.family_group_id = group.id
        db.add(current_user)
        db.commit()

    document = Document(
        id=uuid4(),
        family_group_id=current_user.family_group_id,
        created_by=current_user.id,
        type_id=payload.type_id,
        name=payload.name,
        location_id=payload.location_id,
        expiry_date=payload.expiry_date,
        notes=payload.notes,
        is_incomplete=payload.is_incomplete
    )
    db.add(document)
    db.commit()
    db.refresh(document)
    return enrich_document(document, db)

@router.get("/", response_model=List[DocumentWithDetails])
def list_documents(
    type_id: Optional[UUID] = Query(None),
    location_id: Optional[UUID] = Query(None),
    expiring_soon: Optional[bool] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = db.query(Document).filter(
        Document.family_group_id == current_user.family_group_id
    )
    if type_id:
        query = query.filter(Document.type_id == type_id)
    if location_id:
        query = query.filter(Document.location_id == location_id)
    if expiring_soon:
        from datetime import timedelta
        threshold = date.today() + timedelta(days=30)
        query = query.filter(
            Document.expiry_date != None,
            Document.expiry_date <= threshold
        )
    docs = query.order_by(Document.created_at.desc()).all()
    return [enrich_document(doc, db) for doc in docs]

@router.get("/{document_id}", response_model=DocumentWithDetails)
def get_document(
    document_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    doc = db.query(Document).filter(
        Document.id == document_id,
        Document.family_group_id == current_user.family_group_id
    ).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    return enrich_document(doc, db)

@router.patch("/{document_id}", response_model=DocumentWithDetails)
def update_document(
    document_id: UUID,
    payload: DocumentUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    doc = db.query(Document).filter(
        Document.id == document_id,
        Document.family_group_id == current_user.family_group_id
    ).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    for field, value in payload.model_dump(exclude_unset=True).items():
        setattr(doc, field, value)

    db.commit()
    db.refresh(doc)
    return enrich_document(doc, db)

@router.delete("/{document_id}")
def delete_document(
    document_id: UUID,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    doc = db.query(Document).filter(
        Document.id == document_id,
        Document.created_by == current_user.id  # only uploader can delete
    ).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found or not yours")
    db.delete(doc)
    db.commit()
    return {"message": "Deleted"}
