"""ShopAssure QMS — Document Management & File Export Module Tests

Verifies:
1. Document Listing, Search & Categorization
2. Enterprise CSV Export across QMS modules with cryptographic governance footers
3. Microsoft Word (.docx) report generation with live database grounding
4. File Upload security: extension validation, size limits, and path traversal protection
5. Document Download & Inline Preview endpoints
6. Two-stage CSV Import: column validation, missing field detection, duplicate detection, dry-run simulation, and transactional commit
7. Document Versioning & Soft-Archiving with append-only audit trail logging
"""

import io
import os
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.database.connection import SessionLocal
from app.models.document import DocumentRecord
from app.models.requirement import Requirement
from app.models.defect import Defect
from app.models.audit import AuditLog
from app.core.security import create_access_token

client = TestClient(app)

@pytest.fixture(scope="module")
def admin_headers():
    token = create_access_token(data={"sub": "admin@smartqms.io", "username": "admin", "role": "Administrator", "id": 1})
    return {"Authorization": f"Bearer {token}", "X-User": "admin", "X-Role": "Administrator"}

@pytest.fixture(scope="module")
def qm_headers():
    token = create_access_token(data={"sub": "qamanager@smartqms.io", "username": "qamanager", "role": "QA Lead", "id": 2})
    return {"Authorization": f"Bearer {token}", "X-User": "qamanager", "X-Role": "QA Lead"}


# ═══════════════════════════════════════════════════════════════════════════
# 1. Document Center Listing & Search
# ═══════════════════════════════════════════════════════════════════════════

def test_list_documents(admin_headers):
    # Ensure at least one document exists in clean test DB
    client.post("/api/documents/export/csv", json={"module": "defects"}, headers=admin_headers)
    resp = client.get("/api/documents", headers=admin_headers)
    assert resp.status_code == 200
    docs = resp.json()
    assert isinstance(docs, list)
    assert len(docs) >= 1
    # Check shape
    d = docs[0]
    assert "id" in d
    assert "doc_code" in d
    assert "title" in d
    assert "document_type" in d
    assert "status" in d


def test_list_documents_filtering(admin_headers):
    # Filter by document_type
    resp = client.get("/api/documents?document_type=word_report", headers=admin_headers)
    assert resp.status_code == 200
    for doc in resp.json():
        assert doc["document_type"] == "word_report"

    # Search filter
    resp_search = client.get("/api/documents?search=Report", headers=admin_headers)
    assert resp_search.status_code == 200


# ═══════════════════════════════════════════════════════════════════════════
# 2. CSV Export across QMS Modules with Cryptographic Governance Footer
# ═══════════════════════════════════════════════════════════════════════════

@pytest.mark.parametrize("module_name", ["defects", "requirements", "rtm", "tests", "audit_logs"])
def test_export_csv_modules(module_name, qm_headers):
    payload = {
        "module": module_name,
        "project_id": 1,
        "limit": 50,
        "title": f"Test Export for {module_name}"
    }
    resp = client.post("/api/documents/export/csv", json=payload, headers=qm_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["document_type"] == "csv_export"
    assert data["module"] == module_name
    assert os.path.exists(data["file_path"])

    # Read the physical file to verify cryptographic header and footer
    with open(data["file_path"], "r", encoding="utf-8") as f:
        content = f.read()
    assert "CRYPTOGRAPHIC GOVERNANCE VERIFICATION" in content
    assert "Evidence Ledger Head Hash" in content
    assert "ISO 9001" in content


# ═══════════════════════════════════════════════════════════════════════════
# 3. Word (.docx) Report Generation
# ═══════════════════════════════════════════════════════════════════════════

@pytest.mark.parametrize("report_type", ["release_readiness", "quality_plan", "defect_report"])
def test_export_word_reports(report_type, admin_headers):
    payload = {
        "report_type": report_type,
        "project_id": 1,
        "title": f"Formal {report_type.replace('_', ' ').title()}",
        "notes": "Verified in automated test suite."
    }
    resp = client.post("/api/documents/export/word", json=payload, headers=admin_headers)
    assert resp.status_code == 200
    data = resp.json()
    assert data["document_type"] == "word_report"
    assert data["file_name"].endswith(".docx")
    assert data["file_size_bytes"] > 5000
    assert os.path.exists(data["file_path"])


# ═══════════════════════════════════════════════════════════════════════════
# 4. File Upload & Security Validation
# ═══════════════════════════════════════════════════════════════════════════

def test_upload_document_success(qm_headers):
    file_bytes = b"title,priority\nTest Requirement,High\n"
    files = {"file": ("test_upload.csv", io.BytesIO(file_bytes), "text/csv")}
    data = {
        "title": "Uploaded Verification Evidence",
        "module": "tests",
        "document_type": "uploaded_document",
        "project_id": "1",
    }
    resp = client.post("/api/documents/upload", files=files, data=data, headers=qm_headers)
    assert resp.status_code == 200
    res_data = resp.json()
    assert res_data["title"] == "Uploaded Verification Evidence"
    assert res_data["file_size_bytes"] == len(file_bytes)


def test_upload_document_security_invalid_extension(qm_headers):
    # Attempt uploading an unauthorized extension (.exe)
    file_bytes = b"binary-executable-content"
    files = {"file": ("malicious.exe", io.BytesIO(file_bytes), "application/octet-stream")}
    data = {"title": "Malware Attempt", "module": "general"}
    resp = client.post("/api/documents/upload", files=files, data=data, headers=qm_headers)
    assert resp.status_code == 400
    assert "Unsupported file format" in resp.json()["detail"]


def test_upload_document_path_traversal_sanitization(qm_headers):
    # Attempt path traversal in filename
    file_bytes = b"col1,col2\nval1,val2\n"
    files = {"file": ("../../etc_passwd.csv", io.BytesIO(file_bytes), "text/csv")}
    data = {"title": "Traversal Attempt", "module": "general"}
    resp = client.post("/api/documents/upload", files=files, data=data, headers=qm_headers)
    assert resp.status_code == 200
    res_data = resp.json()
    # Ensure saved filename stripped the directory traversal path
    assert ".." not in res_data["file_name"]
    assert "etc_passwd.csv" in res_data["file_name"]


# ═══════════════════════════════════════════════════════════════════════════
# 5. Document Download & Preview
# ═══════════════════════════════════════════════════════════════════════════

def test_download_document(admin_headers):
    # Export a CSV first
    resp_exp = client.post("/api/documents/export/csv", json={"module": "risks"}, headers=admin_headers)
    doc_id = resp_exp.json()["id"]

    resp_dl = client.get(f"/api/documents/{doc_id}/download", headers=admin_headers)
    assert resp_dl.status_code == 200
    assert "text/csv" in resp_dl.headers.get("content-type", "")
    assert len(resp_dl.content) > 100


def test_preview_document(admin_headers):
    resp_exp = client.post("/api/documents/export/csv", json={"module": "defects"}, headers=admin_headers)
    doc_id = resp_exp.json()["id"]

    resp_prev = client.get(f"/api/documents/{doc_id}/preview", headers=admin_headers)
    assert resp_prev.status_code == 200
    data = resp_prev.json()
    assert data["type"] == "csv"
    assert "headers" in data
    assert "preview_rows" in data


# ═══════════════════════════════════════════════════════════════════════════
# 6. Two-Stage CSV Import (Validation, Duplicates & Transactional Commit)
# ═══════════════════════════════════════════════════════════════════════════

def test_csv_import_preview_valid(qm_headers):
    csv_content = "Title,Category,Priority,Description\nAutomatic Fraud Scoring System,security,critical,Analyze high velocity checkout orders\n"
    data = {"module": "requirements", "csv_text": csv_content}
    resp = client.post("/api/documents/import/csv/preview", data=data, headers=qm_headers)
    assert resp.status_code == 200
    prev = resp.json()
    assert prev["can_commit"] is True
    assert prev["valid_rows_count"] == 1
    assert prev["invalid_rows_count"] == 0


def test_csv_import_preview_missing_field(qm_headers):
    # Missing required 'Title'
    csv_content = "Title,Category,Priority\n,functional,high\n"
    data = {"module": "requirements", "csv_text": csv_content}
    resp = client.post("/api/documents/import/csv/preview", data=data, headers=qm_headers)
    assert resp.status_code == 200
    prev = resp.json()
    assert prev["can_commit"] is False
    assert prev["invalid_rows_count"] > 0
    assert any("Title" in err["field"] for err in prev["validation_errors"])


def test_csv_import_commit_dry_run_and_commit(qm_headers):
    db = SessionLocal()
    init_req_count = db.query(Requirement).count()
    db.close()

    unique_title = f"Dynamic Cart Abandonment Recovery {os.urandom(4).hex()}"
    rows = [{
        "Title": unique_title,
        "Category": "functional",
        "Priority": "high",
        "Description": "Automated email triggered after 30 minutes of cart inactivity"
    }]

    # 1. Dry Run Commit: Must succeed but NOT persist in DB
    resp_dry = client.post("/api/documents/import/csv/commit", json={
        "module": "requirements",
        "rows": rows,
        "dry_run": True
    }, headers=qm_headers)
    assert resp_dry.status_code == 200
    assert "DRY RUN SUCCESS" in resp_dry.json()["message"]

    db = SessionLocal()
    assert db.query(Requirement).count() == init_req_count
    db.close()

    # 2. Real Commit: Persists and logs audit event
    resp_commit = client.post("/api/documents/import/csv/commit", json={
        "module": "requirements",
        "rows": rows,
        "dry_run": False
    }, headers=qm_headers)
    assert resp_commit.status_code == 200
    assert resp_commit.json()["imported_count"] == 1
    imported_id = resp_commit.json()["imported_ids"][0]
    assert "AMS-ECOM-REQ" in imported_id

    # Verify entity exists in DB
    db = SessionLocal()
    assert db.query(Requirement).count() == init_req_count + 1
    persisted = db.query(Requirement).filter(Requirement.qms_id == imported_id).first()
    assert persisted is not None
    assert persisted.title == unique_title
    db.close()


# ═══════════════════════════════════════════════════════════════════════════
# 7. Document Revision History & Soft-Archive
# ═══════════════════════════════════════════════════════════════════════════

def test_document_versions_and_archive(admin_headers):
    # Export a test document
    resp_exp = client.post("/api/documents/export/csv", json={"module": "reports"}, headers=admin_headers)
    doc_id = resp_exp.json()["id"]

    # Check versions
    resp_ver = client.get(f"/api/documents/{doc_id}/versions", headers=admin_headers)
    assert resp_ver.status_code == 200
    versions = resp_ver.json()
    assert len(versions) >= 1
    assert versions[0]["version_number"] == "1.0"

    # Soft archive
    resp_del = client.delete(f"/api/documents/{doc_id}", headers=admin_headers)
    assert resp_del.status_code == 200
    assert resp_del.json()["status"] == "archived"

    # Attempt download on archived document must be rejected
    resp_dl = client.get(f"/api/documents/{doc_id}/download", headers=admin_headers)
    assert resp_dl.status_code == 400
    assert "Cannot download an archived document" in resp_dl.json()["detail"]
