import os
import re
import csv
import io
import datetime
from pathlib import Path
from typing import Optional, List

from fastapi import APIRouter, Depends, HTTPException, Query, UploadFile, File, Form, status
from fastapi.responses import FileResponse, Response
from sqlalchemy.orm import Session
from sqlalchemy import desc

from app.database import get_db
from app.models.document import DocumentRecord, DocumentVersion
from app.models.user import User
from app.schemas.document_schemas import (
    DocumentResponse,
    DocumentVersionResponse,
    DocumentExportRequest,
    WordReportRequest,
    CSVImportPreviewResponse,
    CSVImportCommitRequest,
    CSVImportCommitResponse,
)
from app.core.dependencies import get_current_user, get_optional_current_user
from app.core.id_generation import generate_qms_id
from app.services.audit import log_audit
from app.services.csv_manager import export_csv, preview_csv_import, commit_csv_import
from app.services.word_generator import generate_word_report

router = APIRouter(prefix="/api/documents", tags=["Document Management & Exports"])

ALLOWED_EXTENSIONS = {".csv", ".docx", ".pdf", ".txt", ".json", ".xlsx"}
MAX_FILE_SIZE_BYTES = 15 * 1024 * 1024  # 15 MB
STORAGE_DIR = Path(__file__).resolve().parent.parent.parent / "storage" / "documents"
STORAGE_DIR.mkdir(parents=True, exist_ok=True)


def sanitize_filename(filename: str) -> str:
    """Strips directory traversal sequences and removes dangerous characters."""
    base = os.path.basename(filename)
    safe = re.sub(r"[^a-zA-Z0-9_.-]", "_", base)
    if not safe or safe.startswith("."):
        safe = f"doc_{safe}"
    return safe


def get_mime_type(ext: str) -> str:
    mime_map = {
        ".csv": "text/csv",
        ".docx": "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        ".pdf": "application/pdf",
        ".txt": "text/plain",
        ".json": "application/json",
        ".xlsx": "application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
    }
    return mime_map.get(ext.lower(), "application/octet-stream")


def serialize_doc(doc: DocumentRecord) -> DocumentResponse:
    return DocumentResponse(
        id=doc.id,
        doc_code=doc.doc_code,
        qms_id=doc.qms_id,
        legacy_id=doc.legacy_id,
        project_id=doc.project_id,
        title=doc.title,
        document_type=doc.document_type,
        module=doc.module,
        file_name=doc.file_name,
        file_path=doc.file_path,
        file_size_bytes=doc.file_size_bytes,
        mime_type=doc.mime_type,
        version=doc.version,
        author_id=doc.author_id,
        author_name=doc.author.full_name if doc.author else "System Administrator",
        status=doc.status,
        metadata_json=doc.metadata_json,
        created_at=doc.created_at,
        updated_at=doc.updated_at,
    )


@router.get("", response_model=List[DocumentResponse])
def list_documents(
    project_id: int = Query(1),
    document_type: Optional[str] = Query(None),
    module: Optional[str] = Query(None),
    search: Optional[str] = Query(None),
    doc_status: Optional[str] = Query(None, alias="status"),
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user),
):
    """Lists repository documents with filters for type, module, search term, and status."""
    q = db.query(DocumentRecord).filter(DocumentRecord.project_id == project_id)
    if doc_status:
        q = q.filter(DocumentRecord.status == doc_status)
    else:
        # Default exclude archived unless explicitly requested
        q = q.filter(DocumentRecord.status != "archived")

    if document_type and document_type != "all":
        q = q.filter(DocumentRecord.document_type == document_type)
    if module and module != "all":
        q = q.filter(DocumentRecord.module == module)
    if search:
        search_filter = f"%{search}%"
        q = q.filter(
            (DocumentRecord.title.ilike(search_filter))
            | (DocumentRecord.doc_code.ilike(search_filter))
            | (DocumentRecord.file_name.ilike(search_filter))
            | (DocumentRecord.qms_id.ilike(search_filter))
        )

    q = q.order_by(desc(DocumentRecord.id))
    docs = q.all()
    return [serialize_doc(d) for d in docs]


@router.get("/{doc_id}", response_model=DocumentResponse)
def get_document(
    doc_id: int,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user),
):
    """Retrieves metadata for a specific document record."""
    doc = db.query(DocumentRecord).filter(DocumentRecord.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document record not found")
    return serialize_doc(doc)


@router.post("/upload", response_model=DocumentResponse)
async def upload_document(
    file: UploadFile = File(...),
    title: str = Form(...),
    document_type: str = Form("uploaded_document"),
    module: str = Form("general"),
    project_id: int = Form(1),
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user),
):
    """
    Secure file upload endpoint with strict file type and size validation,
    sanitized storage paths, and cryptographic audit ledger recording.
    """
    clean_name = sanitize_filename(file.filename or "uploaded_file.bin")
    ext = os.path.splitext(clean_name)[1].lower()
    if ext not in ALLOWED_EXTENSIONS:
        raise HTTPException(
            status_code=400,
            detail=f"Unsupported file format '{ext}'. Allowed formats: {', '.join(sorted(ALLOWED_EXTENSIONS))}",
        )

    content = await file.read()
    file_size = len(content)
    if file_size > MAX_FILE_SIZE_BYTES:
        raise HTTPException(
            status_code=400,
            detail=f"File exceeds maximum allowed size of {MAX_FILE_SIZE_BYTES // (1024*1024)} MB",
        )

    timestamp_str = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%d_%H%M%S")
    count = db.query(DocumentRecord).count() + 1
    doc_code = f"DOC-{timestamp_str[:8]}-{count:04d}"
    qms_id = generate_qms_id(db, "ECOM", "DOC")

    target_filename = f"{doc_code}_{clean_name}"
    target_path = STORAGE_DIR / target_filename
    with open(target_path, "wb") as f:
        f.write(content)

    doc = DocumentRecord(
        doc_code=doc_code,
        qms_id=qms_id,
        project_id=project_id,
        title=title,
        document_type=document_type,
        module=module,
        file_name=target_filename,
        file_path=str(target_path).replace("\\", "/"),
        file_size_bytes=file_size,
        mime_type=get_mime_type(ext),
        version="1.0",
        author_id=current_user.id if current_user else None,
        status="available",
    )
    db.add(doc)
    db.flush()

    ver = DocumentVersion(
        document_id=doc.id,
        version_number="1.0",
        file_path=doc.file_path,
        file_size_bytes=file_size,
        created_by_id=current_user.id if current_user else None,
        change_summary="Initial upload",
    )
    db.add(ver)
    db.commit()
    db.refresh(doc)

    log_audit(
        db=db,
        user=current_user,
        action="DOCUMENT_UPLOAD",
        entity_type="DOCUMENT",
        entity_id=doc.doc_code,
        change_details=f"Uploaded '{clean_name}' ({file_size} bytes) as document '{title}' ({doc.qms_id})",
        actor=current_user.username if current_user else "SYSTEM",
        role=current_user.role if current_user else "SYSTEM",
    )

    return serialize_doc(doc)


@router.post("/export/csv", response_model=DocumentResponse)
def export_csv_endpoint(
    req: DocumentExportRequest,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user),
):
    """
    Exports records from any of the 15 QMS modules to CSV with a cryptographic
    audit verification footer, persists the document, and registers it.
    """
    filters = {
        "status": req.status,
        "category": req.category,
        "date_from": req.date_from,
        "date_to": req.date_to,
        "limit": req.limit,
    }
    csv_content, filename, row_count = export_csv(
        db=db,
        module=req.module,
        project_id=req.project_id,
        filters=filters,
    )

    target_path = STORAGE_DIR / filename
    with open(target_path, "w", encoding="utf-8") as f:
        f.write(csv_content)
    file_size = target_path.stat().st_size

    timestamp_str = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%d_%H%M%S")
    count = db.query(DocumentRecord).count() + 1
    doc_code = f"DOC-CSV-{timestamp_str[:8]}-{count:04d}"
    qms_id = generate_qms_id(db, "ECOM", "DOC")
    display_title = req.title or f"{req.module.replace('_', ' ').title()} Data Export"

    doc = DocumentRecord(
        doc_code=doc_code,
        qms_id=qms_id,
        project_id=req.project_id,
        title=display_title,
        document_type="csv_export",
        module=req.module,
        file_name=filename,
        file_path=str(target_path).replace("\\", "/"),
        file_size_bytes=file_size,
        mime_type="text/csv",
        version="1.0",
        author_id=current_user.id if current_user else None,
        status="available",
        metadata_json=f'{{"row_count": {row_count}, "module": "{req.module}"}}',
    )
    db.add(doc)
    db.flush()

    ver = DocumentVersion(
        document_id=doc.id,
        version_number="1.0",
        file_path=doc.file_path,
        file_size_bytes=file_size,
        created_by_id=current_user.id if current_user else None,
        change_summary=f"Automated CSV export of {row_count} records",
    )
    db.add(ver)
    db.commit()
    db.refresh(doc)

    log_audit(
        db=db,
        user=current_user,
        action="DOCUMENT_EXPORT_CSV",
        entity_type="DOCUMENT",
        entity_id=doc.doc_code,
        change_details=f"Exported {row_count} {req.module} records to CSV '{filename}'",
        actor=current_user.username if current_user else "SYSTEM",
        role=current_user.role if current_user else "SYSTEM",
    )

    return serialize_doc(doc)


@router.post("/export/word", response_model=DocumentResponse)
def export_word_endpoint(
    req: WordReportRequest,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user),
):
    """
    Generates a formal, professional Microsoft Word (.docx) report using python-docx
    grounded in live database governance records.
    """
    saved_path, filename, file_size = generate_word_report(
        report_type=req.report_type,
        db=db,
        project_id=req.project_id,
        title=req.title,
        notes=req.notes,
        user=current_user,
    )

    timestamp_str = datetime.datetime.now(datetime.timezone.utc).strftime("%Y%m%d_%H%M%S")
    count = db.query(DocumentRecord).count() + 1
    doc_code = f"DOC-DOCX-{timestamp_str[:8]}-{count:04d}"
    qms_id = generate_qms_id(db, "ECOM", "DOC")
    display_title = req.title or f"{req.report_type.replace('_', ' ').title()} Technical Report"

    doc = DocumentRecord(
        doc_code=doc_code,
        qms_id=qms_id,
        project_id=req.project_id,
        title=display_title,
        document_type="word_report",
        module=req.report_type,
        file_name=filename,
        file_path=saved_path.replace("\\", "/"),
        file_size_bytes=file_size,
        mime_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
        version="1.0",
        author_id=current_user.id if current_user else None,
        status="available",
    )
    db.add(doc)
    db.flush()

    ver = DocumentVersion(
        document_id=doc.id,
        version_number="1.0",
        file_path=doc.file_path,
        file_size_bytes=file_size,
        created_by_id=current_user.id if current_user else None,
        change_summary="Generated formal Word document",
    )
    db.add(ver)
    db.commit()
    db.refresh(doc)

    log_audit(
        db=db,
        user=current_user,
        action="DOCUMENT_EXPORT_WORD",
        entity_type="DOCUMENT",
        entity_id=doc.doc_code,
        change_details=f"Generated Word report '{req.report_type}' ({filename})",
        actor=current_user.username if current_user else "SYSTEM",
        role=current_user.role if current_user else "SYSTEM",
    )

    return serialize_doc(doc)


@router.get("/{doc_id}/download")
def download_document(
    doc_id: int,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user),
):
    """Streams the requested document binary to the client with audit tracking."""
    doc = db.query(DocumentRecord).filter(DocumentRecord.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")
    if doc.status == "archived":
        raise HTTPException(status_code=400, detail="Cannot download an archived document")

    file_path = Path(doc.file_path)
    if not file_path.is_absolute():
        file_path = Path.cwd() / file_path

    if not file_path.exists():
        # Fallback check inside storage dir by filename
        alt_path = STORAGE_DIR / doc.file_name
        exports_path = Path("exports") / doc.file_name
        if alt_path.exists():
            file_path = alt_path
        elif exports_path.exists():
            file_path = exports_path
        else:
            raise HTTPException(status_code=404, detail="Physical document file missing on server storage")

    log_audit(
        db=db,
        user=current_user,
        action="DOCUMENT_DOWNLOAD",
        entity_type="DOCUMENT",
        entity_id=doc.doc_code,
        change_details=f"Downloaded '{doc.file_name}' ({doc.qms_id})",
        actor=current_user.username if current_user else "SYSTEM",
        role=current_user.role if current_user else "SYSTEM",
    )

    return FileResponse(
        path=str(file_path),
        filename=doc.file_name,
        media_type=doc.mime_type,
    )


@router.get("/{doc_id}/preview")
def preview_document(
    doc_id: int,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_optional_current_user),
):
    """
    Returns an inline structured preview of document content.
    For CSVs, parses and delivers rows for tabular display.
    """
    doc = db.query(DocumentRecord).filter(DocumentRecord.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    file_path = Path(doc.file_path)
    if not file_path.is_absolute():
        file_path = Path.cwd() / file_path
    if not file_path.exists():
        file_path = STORAGE_DIR / doc.file_name

    if not file_path.exists():
        return {
            "type": "error",
            "message": "File not found on storage disk.",
            "doc": serialize_doc(doc),
        }

    ext = os.path.splitext(doc.file_name)[1].lower()
    if ext == ".csv":
        try:
            with open(file_path, "r", encoding="utf-8", errors="replace") as f:
                lines = [l for l in f if not l.startswith("#")]
            reader = csv.reader(lines)
            all_rows = list(reader)
            headers = all_rows[0] if all_rows else []
            preview_rows = all_rows[1:26] if len(all_rows) > 1 else []
            return {
                "type": "csv",
                "headers": headers,
                "preview_rows": preview_rows,
                "total_rows": max(0, len(all_rows) - 1),
                "doc": serialize_doc(doc),
            }
        except Exception as e:
            return {"type": "error", "message": f"Failed to parse CSV preview: {str(e)}", "doc": serialize_doc(doc)}
    else:
        return {
            "type": "binary",
            "message": f"Document is a {doc.mime_type} binary document. Use Download to view in full application.",
            "doc": serialize_doc(doc),
        }


@router.post("/import/csv/preview", response_model=CSVImportPreviewResponse)
async def preview_csv_import_endpoint(
    module: str = Form(...),
    file: Optional[UploadFile] = File(None),
    csv_text: Optional[str] = Form(None),
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user),
):
    """
    Validates CSV columns and row content, flags missing fields and duplicate titles,
    and returns an interactive dry-run preview before database persistence.
    """
    raw_text = ""
    if file:
        content_bytes = await file.read()
        raw_text = content_bytes.decode("utf-8", errors="replace")
    elif csv_text:
        raw_text = csv_text
    else:
        raise HTTPException(status_code=400, detail="Must provide either 'file' or 'csv_text'")

    preview_res = preview_csv_import(csv_text=raw_text, module=module, db=db)
    return CSVImportPreviewResponse(**preview_res)


@router.post("/import/csv/commit", response_model=CSVImportCommitResponse)
def commit_csv_import_endpoint(
    req: CSVImportCommitRequest,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user),
):
    """
    Executes transactional database insert of validated rows, generates canonical
    QMS IDs, and records an append-only audit log entry.
    """
    res = commit_csv_import(
        rows=req.rows,
        module=req.module,
        project_id=req.project_id,
        db=db,
        user=current_user,
        dry_run=req.dry_run,
    )
    return CSVImportCommitResponse(**res)


@router.get("/{doc_id}/versions", response_model=List[DocumentVersionResponse])
def get_document_versions(
    doc_id: int,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user),
):
    """Returns the revision history for a document."""
    versions = (
        db.query(DocumentVersion)
        .filter(DocumentVersion.document_id == doc_id)
        .order_by(desc(DocumentVersion.id))
        .all()
    )
    return [
        DocumentVersionResponse(
            id=v.id,
            document_id=v.document_id,
            version_number=v.version_number,
            file_path=v.file_path,
            file_size_bytes=v.file_size_bytes,
            created_by_id=v.created_by_id,
            created_by_name=v.created_by.full_name if v.created_by else None,
            change_summary=v.change_summary,
            created_at=v.created_at,
        )
        for v in versions
    ]


@router.delete("/{doc_id}")
def archive_document(
    doc_id: int,
    db: Session = Depends(get_db),
    current_user: Optional[User] = Depends(get_current_user),
):
    """Soft-archives a document record, preserving audit trail integrity."""
    doc = db.query(DocumentRecord).filter(DocumentRecord.id == doc_id).first()
    if not doc:
        raise HTTPException(status_code=404, detail="Document not found")

    doc.status = "archived"
    db.commit()

    log_audit(
        db=db,
        user=current_user,
        action="DOCUMENT_ARCHIVE",
        entity_type="DOCUMENT",
        entity_id=doc.doc_code,
        change_details=f"Archived document '{doc.title}' ({doc.qms_id})",
        actor=current_user.username if current_user else "SYSTEM",
        role=current_user.role if current_user else "SYSTEM",
    )

    return {"message": "Document archived successfully", "id": doc_id, "status": "archived"}
