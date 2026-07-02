from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from sqlalchemy import or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_active_employee
from app.core.database import get_db
from app.core.ids import generate_id
from app.models.audit_log import AuditLog
from app.models.document import Document
from app.models.employee import Employee
from app.models.enums import DocumentVisibility, Role
from app.schemas.document import DocumentListItem, DownloadResponse
from app.services.storage import (
    ALLOWED_DOCUMENT_CONTENT_TYPES,
    MAX_DOCUMENT_BYTES,
    InvalidDocumentError,
    generate_presigned_url,
    upload_document,
)

router = APIRouter(prefix="/documents", tags=["documents"])


def _safe_filename(name: str) -> str:
    return "".join(c if c.isalnum() or c in "._-" else "_" for c in name)


def _can_see(doc: Document, employee: Employee) -> bool:
    if employee.role == Role.HR_ADMIN:
        return True
    if doc.visibility == DocumentVisibility.ORG_WIDE:
        return True
    if doc.uploaded_by == employee.id:
        return True
    if doc.employee_id == employee.id:
        return True
    return False


@router.post("", response_model=DocumentListItem, status_code=status.HTTP_201_CREATED)
async def upload_doc(
    file: UploadFile = File(...),
    type: str = Form(...),
    employee_id: str | None = Form(default=None),
    employee: Employee = Depends(get_current_active_employee),
    db: AsyncSession = Depends(get_db),
) -> Document:
    # Validate before touching S3.
    content_type = file.content_type or ""
    if content_type not in ALLOWED_DOCUMENT_CONTENT_TYPES:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "Only PDF, JPG, and PNG files are accepted")
    raw = await file.read()
    if len(raw) > MAX_DOCUMENT_BYTES:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, "File must be 5MB or smaller")

    doc_id = generate_id("doc")
    key = f"documents/{doc_id}/{_safe_filename(file.filename or 'document')}"

    if employee.role == Role.HR_ADMIN:
        if employee_id is not None:
            if await db.get(Employee, employee_id) is None:
                raise HTTPException(status.HTTP_422_UNPROCESSABLE_ENTITY, "Unknown employee_id")
            visibility = DocumentVisibility.PRIVATE
            scoped_employee_id: str | None = employee_id
        else:
            visibility = DocumentVisibility.ORG_WIDE
            scoped_employee_id = None
    else:
        # Non-HR_ADMIN employees always upload to their own vault.
        visibility = DocumentVisibility.PRIVATE
        scoped_employee_id = employee.id

    try:
        upload_document(doc_id, file.filename or "document", raw, content_type)
    except InvalidDocumentError as exc:
        raise HTTPException(status.HTTP_400_BAD_REQUEST, str(exc)) from exc

    doc = Document(
        id=doc_id,
        employee_id=scoped_employee_id,
        type=type,
        file_url=key,
        uploaded_by=employee.id,
        visibility=visibility,
    )
    db.add(doc)
    if visibility == DocumentVisibility.ORG_WIDE:
        db.add(
            AuditLog(
                id=generate_id("audit"),
                actor_id=employee.id,
                action="document.org_wide_publish",
                entity="Document",
                entity_id=doc_id,
                metadata_={"type": type, "filename": file.filename},
            )
        )
    await db.commit()
    await db.refresh(doc)
    return doc


@router.get("", response_model=list[DocumentListItem])
async def list_documents(
    employee: Employee = Depends(get_current_active_employee),
    db: AsyncSession = Depends(get_db),
) -> list[Document]:
    if employee.role == Role.HR_ADMIN:
        rows = (await db.execute(select(Document).order_by(Document.created_at.desc()))).scalars().all()
    else:
        rows = (
            await db.execute(
                select(Document)
                .where(
                    or_(
                        Document.uploaded_by == employee.id,
                        Document.employee_id == employee.id,
                        Document.visibility == DocumentVisibility.ORG_WIDE,
                    )
                )
                .order_by(Document.created_at.desc())
            )
        ).scalars().all()
    return list(rows)


@router.get("/{document_id}/download", response_model=DownloadResponse)
async def download_document(
    document_id: str,
    employee: Employee = Depends(get_current_active_employee),
    db: AsyncSession = Depends(get_db),
) -> DownloadResponse:
    doc = await db.get(Document, document_id)
    if doc is None or not _can_see(doc, employee):
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Access denied")
    url, expires_at = generate_presigned_url(doc.file_url)
    return DownloadResponse(url=url, expires_at=expires_at)


@router.delete("/{document_id}", status_code=status.HTTP_204_NO_CONTENT)
async def delete_document(
    document_id: str,
    employee: Employee = Depends(get_current_active_employee),
    db: AsyncSession = Depends(get_db),
) -> None:
    doc = await db.get(Document, document_id)
    if doc is None:
        raise HTTPException(status.HTTP_404_NOT_FOUND, "Document not found")
    if doc.uploaded_by != employee.id and employee.role != Role.HR_ADMIN:
        raise HTTPException(status.HTTP_403_FORBIDDEN, "Not permitted to delete this document")
    await db.delete(doc)
    await db.commit()
