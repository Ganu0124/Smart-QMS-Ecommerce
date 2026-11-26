from typing import List, Optional, Dict, Any
import datetime
from pydantic import BaseModel, Field, ConfigDict

class DocumentResponse(BaseModel):
    id: int
    doc_code: str
    qms_id: Optional[str] = None
    legacy_id: Optional[str] = None
    project_id: int
    title: str
    document_type: str
    module: str
    file_name: str
    file_path: str
    file_size_bytes: int
    mime_type: str
    version: str
    author_id: Optional[int] = None
    author_name: Optional[str] = None
    status: str
    metadata_json: Optional[str] = None
    created_at: datetime.datetime
    updated_at: datetime.datetime

    model_config = ConfigDict(from_attributes=True)

class DocumentVersionResponse(BaseModel):
    id: int
    document_id: int
    version_number: str
    file_path: str
    file_size_bytes: int
    created_by_id: Optional[int] = None
    created_by_name: Optional[str] = None
    change_summary: Optional[str] = None
    created_at: datetime.datetime

    model_config = ConfigDict(from_attributes=True)

class DocumentExportRequest(BaseModel):
    module: str
    project_id: int = 1
    status: Optional[str] = None
    category: Optional[str] = None
    date_from: Optional[str] = None
    date_to: Optional[str] = None
    limit: Optional[int] = None
    title: Optional[str] = None

class WordReportRequest(BaseModel):
    report_type: str
    project_id: int = 1
    title: Optional[str] = None
    notes: Optional[str] = None

class CSVImportPreviewResponse(BaseModel):
    module: str
    total_rows: int
    valid_rows_count: int
    invalid_rows_count: int
    headers: List[str]
    missing_headers: List[str]
    preview_rows: List[Dict[str, Any]]
    validation_errors: List[Dict[str, Any]]
    duplicate_keys: List[str]
    can_commit: bool
    session_id: Optional[str] = None

class CSVImportCommitRequest(BaseModel):
    module: str
    project_id: int = 1
    rows: List[Dict[str, Any]]
    dry_run: bool = False

class CSVImportCommitResponse(BaseModel):
    module: str
    imported_count: int
    skipped_count: int
    errors: List[Dict[str, Any]]
    imported_ids: List[str]
    message: str
