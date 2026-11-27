import logging
import uuid
from pathlib import PurePath

from fastapi import HTTPException, UploadFile, status
from sqlalchemy import func, select
from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import Session

from app.models.document import Document
from app.storage.local_storage import LocalStorage


logger = logging.getLogger(__name__)
MAX_FILE_SIZE = 10 * 1024 * 1024
ALLOWED_CONTENT_TYPE = "application/pdf"
PDF_SIGNATURE = b"%PDF-"


def _safe_original_filename(filename: str | None) -> str:
    if not filename:
        raise HTTPException(status_code=400, detail="Filename is required")
    normalized = filename.replace("\\", "/")
    safe_name = PurePath(normalized).name
    if not safe_name or safe_name in {".", ".."} or len(safe_name) > 255:
        raise HTTPException(status_code=400, detail="Invalid filename")
    return safe_name


async def read_valid_pdf(file: UploadFile) -> tuple[str, bytes]:
    filename = _safe_original_filename(file.filename)
    if PurePath(filename).suffix.lower() != ".pdf":
        raise HTTPException(status_code=400, detail="Only PDF files are allowed")
    if file.content_type != ALLOWED_CONTENT_TYPE:
        raise HTTPException(status_code=400, detail="Content-Type must be application/pdf")

    content = await file.read(MAX_FILE_SIZE + 1)
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_413_CONTENT_TOO_LARGE,
            detail="File size exceeds 10 MB",
        )
    if not content.startswith(PDF_SIGNATURE):
        raise HTTPException(status_code=400, detail="Invalid PDF file signature")
    return filename, content


def create_document(
    db: Session,
    storage: LocalStorage,
    company_id: int,
    uploaded_by: int,
    filename: str,
    content: bytes,
) -> Document:
    document_id = uuid.uuid4()
    try:
        relative_path = storage.save(company_id, document_id, content)
    except OSError as exc:
        raise HTTPException(status_code=500, detail="Could not store uploaded document") from exc

    document = Document(
        id=document_id,
        company_id=company_id,
        uploaded_by=uploaded_by,
        original_filename=filename,
        stored_filename=f"{document_id}.pdf",
        storage_path=relative_path,
        content_type=ALLOWED_CONTENT_TYPE,
        file_size=len(content),
    )
    db.add(document)
    try:
        db.commit()
        db.refresh(document)
    except SQLAlchemyError as exc:
        db.rollback()
        try:
            storage.delete(company_id, document.stored_filename)
        except OSError:
            logger.exception(
                "Could not clean uploaded file after database failure: %s", document.id
            )
        raise HTTPException(
            status_code=500, detail="Could not save document metadata"
        ) from exc
    return document


def get_company_document(
    db: Session, company_id: int, document_id: uuid.UUID
) -> Document:
    document = db.scalar(
        select(Document).where(
            Document.id == document_id, Document.company_id == company_id
        )
    )
    if document is None:
        raise HTTPException(status_code=404, detail="Document not found")
    return document


def list_company_documents(
    db: Session, company_id: int, limit: int, offset: int
) -> tuple[list[Document], int]:
    total = db.scalar(
        select(func.count()).select_from(Document).where(Document.company_id == company_id)
    )
    items = list(
        db.scalars(
            select(Document)
            .where(Document.company_id == company_id)
            .order_by(Document.uploaded_at.desc(), Document.id)
            .limit(limit)
            .offset(offset)
        )
    )
    return items, int(total or 0)


def delete_company_document(
    db: Session, storage: LocalStorage, company_id: int, document: Document
) -> None:
    db.delete(document)
    try:
        db.commit()
    except SQLAlchemyError as exc:
        db.rollback()
        raise HTTPException(status_code=500, detail="Could not delete document") from exc
    try:
        storage.delete(company_id, document.stored_filename)
    except OSError as exc:
        logger.exception("Could not remove stored document %s", document.id)
        raise HTTPException(
            status_code=500,
            detail="Document metadata was deleted but file cleanup failed",
        ) from exc
