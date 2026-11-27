from typing import Annotated
from uuid import UUID

from fastapi import APIRouter, Depends, File, HTTPException, Query, UploadFile, status
from fastapi.responses import FileResponse, Response
from sqlalchemy.orm import Session

from app.core.config import settings
from app.database.connection import get_db
from app.dependencies.auth import CurrentUser
from app.dependencies.tenant import CompanyMembership
from app.models.document import Document
from app.schemas.document import DocumentList, DocumentRead
from app.services.document_service import (
    create_document,
    delete_company_document,
    get_company_document,
    list_company_documents,
    read_valid_pdf,
)
from app.storage.local_storage import LocalStorage


router = APIRouter(prefix="/api/v1/companies/{company_id}/documents", tags=["documents"])


@router.post("/upload", response_model=DocumentRead, status_code=status.HTTP_201_CREATED)
async def upload(
    company_id: int,
    file: Annotated[UploadFile, File(...)],
    current_user: CurrentUser,
    membership: CompanyMembership,
    db: Annotated[Session, Depends(get_db)],
) -> DocumentRead:
    filename, content = await read_valid_pdf(file)
    return create_document(
        db,
        LocalStorage(settings.upload_dir),
        membership.company_id,
        current_user.id,
        filename,
        content,
    )


@router.get("", response_model=DocumentList)
def list_documents(
    company_id: int,
    membership: CompanyMembership,
    db: Annotated[Session, Depends(get_db)],
    limit: int = Query(default=20, ge=1, le=100),
    offset: int = Query(default=0, ge=0),
) -> DocumentList:
    items, total = list_company_documents(db, membership.company_id, limit, offset)
    return DocumentList(items=items, total=total, limit=limit, offset=offset)


@router.get("/{document_id}", response_model=DocumentRead)
def get_document(
    company_id: int,
    document_id: UUID,
    membership: CompanyMembership,
    db: Annotated[Session, Depends(get_db)],
) -> DocumentRead:
    return get_company_document(db, membership.company_id, document_id)


@router.get("/{document_id}/download")
def download(
    company_id: int,
    document_id: UUID,
    membership: CompanyMembership,
    db: Annotated[Session, Depends(get_db)],
) -> FileResponse:
    document = get_company_document(db, membership.company_id, document_id)
    path = LocalStorage(settings.upload_dir).get_path(
        membership.company_id, document.stored_filename
    )
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Stored document not found")
    return FileResponse(
        path=path,
        filename=document.original_filename,
        media_type=document.content_type,
    )


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
def delete(
    company_id: int,
    document_id: UUID,
    membership: CompanyMembership,
    db: Annotated[Session, Depends(get_db)],
) -> Response:
    document = get_company_document(db, membership.company_id, document_id)
    delete_company_document(
        db, LocalStorage(settings.upload_dir), membership.company_id, document
    )
    return Response(status_code=status.HTTP_204_NO_CONTENT)
