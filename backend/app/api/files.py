from fastapi import APIRouter, Depends, UploadFile, File, HTTPException
from fastapi.responses import Response
from sqlalchemy.orm import Session
from uuid import uuid4
from app.core.database import get_db
from app.core.dependencies import get_current_user
from app.core.storage import upload_file, get_signed_url, delete_file
from app.core.encryption import encrypt_file, decrypt_file, encrypt_text
from app.models.user import User
from app.models.document import Document
from app.services.ocr import extract_document_fields
from app.services.usage import log_usage

router = APIRouter(prefix="/files", tags=["files"])

ALLOWED_TYPES = ["image/jpeg", "image/png", "image/webp", "application/pdf"]
MAX_SIZE_MB = 10

@router.post("/upload/{document_id}")
async def upload_document_file(
    document_id: str,
    run_ocr: bool = True,
    file: UploadFile = File(...),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    if file.content_type not in ALLOWED_TYPES:
        raise HTTPException(status_code=400, detail=f"File type not allowed: {file.content_type}")

    contents = await file.read()
    if len(contents) > MAX_SIZE_MB * 1024 * 1024:
        raise HTTPException(status_code=400, detail=f"File too large. Max {MAX_SIZE_MB}MB.")

    doc = db.query(Document).filter(
        Document.id == document_id,
        Document.family_group_id == current_user.family_group_id
    ).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    if doc.file_url:
        try:
            delete_file(doc.file_url)
        except Exception as e:
            import logging
            logging.getLogger(__name__).warning(f"R2 delete failed for key {doc.file_url}: {e}")

    # Encrypt + upload
    encrypted = encrypt_file(contents, str(current_user.family_group_id))
    ext = file.filename.split(".")[-1] if "." in file.filename else "bin"
    key = f"{current_user.family_group_id}/{document_id}/{uuid4()}.{ext}.enc"
    upload_file(encrypted, key, "application/octet-stream")
    doc.file_url = key

    # Run OCR if image and requested
    ocr_result = None
    if run_ocr and file.content_type in ["image/jpeg", "image/png", "image/webp", "application/pdf"]:
        try:
            ocr_result, gemini_input, gemini_output = await extract_document_fields(contents, file.content_type)
            log_usage(
                db=db,
                user_id=str(current_user.id),
                family_group_id=str(current_user.family_group_id) if current_user.family_group_id else None,
                subscription_id=str(current_user.subscription_id) if current_user.subscription_id else None,
                service="gemini",
                action="ocr",
                images_count=1,
                input_tokens=gemini_input,
                output_tokens=gemini_output
            )
            # Encrypt OCR data before storing
            import json
            doc.extracted_data = encrypt_text(json.dumps(ocr_result), str(current_user.family_group_id))

            # Auto-fill expiry if not already set
            if not doc.expiry_date and ocr_result.get("expiry_date"):
                from datetime import datetime
                doc.expiry_date = datetime.strptime(
                    ocr_result["expiry_date"], "%Y-%m-%d"
                ).date()

            # Auto-fill name if generic
            if ocr_result.get("document_name") and doc.name in ["", "Untitled"]:
                doc.name = ocr_result["document_name"]

        except Exception as e:
            ocr_result = {"error": str(e)}

    db.commit()

    return {
        "message": "File uploaded successfully",
        "key": key,
        "ocr_extracted": ocr_result
    }

@router.get("/view/{document_id}")
def view_document_file(
    document_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    doc = db.query(Document).filter(
        Document.id == document_id,
        Document.family_group_id == current_user.family_group_id
    ).first()
    if not doc or not doc.file_url:
        raise HTTPException(status_code=404, detail="File not found")

    # Get from R2, decrypt, return
    import boto3
    from app.core.storage import get_r2_client
    from app.core.config import settings

    client = get_r2_client()
    obj = client.get_object(Bucket=settings.r2_bucket_name, Key=doc.file_url)
    encrypted = obj["Body"].read()
    decrypted = decrypt_file(encrypted, str(current_user.family_group_id))

    # Detect content type from key
    original_ext = doc.file_url.replace(".enc", "").split(".")[-1]
    content_type_map = {
        "jpg": "image/jpeg", "jpeg": "image/jpeg",
        "png": "image/png", "webp": "image/webp",
        "pdf": "application/pdf"
    }
    content_type = content_type_map.get(original_ext, "application/octet-stream")
    return Response(content=decrypted, media_type=content_type)

@router.get("/ocr/{document_id}")
def get_ocr_data(
    document_id: str,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    from app.core.encryption import decrypt_text
    import json

    doc = db.query(Document).filter(
        Document.id == document_id,
        Document.family_group_id == current_user.family_group_id
    ).first()
    if not doc or not doc.extracted_data:
        raise HTTPException(status_code=404, detail="No OCR data found")

    decrypted = decrypt_text(doc.extracted_data, str(current_user.family_group_id))
    return json.loads(decrypted)
