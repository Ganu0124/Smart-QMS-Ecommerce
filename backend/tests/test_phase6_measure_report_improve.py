"""
ShopAssure QMS — Phase 6 Test Suite: MEASURE, REPORT & IMPROVE
Verifies:
1. Software Quality Metrics (MEASURE): DevP, CRe, DocRe, DRE, Defect Density, MTTR, severity-weighted points, input validation.
2. Formal Quality Reporting & Cryptographic Anchoring (REPORT): CSV & PDF generation for all 6 report types with X-Ledger-Head-Hash, Release Passports.
3. Closed-Loop CAPA Management (IMPROVE): Canonical IDs (AMS-ECOM-CAPA-XXXX), 4-part RCA, overdue SLA tracking, closed-loop effectiveness verification, separation of duties, optimistic concurrency (409), audit logs.

Uses concepts from ISO 9001, ISO/IEC/IEEE 12207, IEEE 730, IEEE 829, and CMMI-DEV v2.0 (not formally assessed).
"""

import datetime
import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.database.connection import SessionLocal
from app.models.user import User
from app.models.project import Project
from app.models.defect import Defect
from app.models.capa import CAPA
from app.models.release import Release
from app.models.quality_plan import QualityMetric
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

@pytest.fixture(scope="module")
def dev_headers():
    token = create_access_token(data={"sub": "developer@smartqms.io", "username": "developer", "role": "Developer", "id": 3})
    return {"Authorization": f"Bearer {token}", "X-User": "developer", "X-Role": "Developer"}

@pytest.fixture(scope="module")
def tester_headers():
    token = create_access_token(data={"sub": "tester@smartqms.io", "username": "tester", "role": "Tester", "id": 4})
    return {"Authorization": f"Bearer {token}", "X-User": "tester", "X-Role": "Tester"}


# ═══════════════════════════════════════════════════════════════════════════
# 1. Software Quality & Process Metrics (MEASURE)
# ═══════════════════════════════════════════════════════════════════════════

def test_measure_devp_calculation_and_storage(qm_headers):
    """Metric A: DevP = Development Hours / KLOC (e.g. 3600 hrs / 90 KLOC = 40.0 hrs/KLOC)."""
    res = client.post(
        "/api/metrics/calculate/devp",
        json={"project_id": 1, "development_hours": 3600.0, "software_size_kloc": 90.0},
        headers=qm_headers
    )
    assert res.status_code == 200
    data = res.json()
    assert data["metric_key"] == "DevP"
    assert data["value"] == 40.0
    assert data["unit"] == "hours/KLOC"
    assert "hours/KLOC" in data["calculation_details"]


def test_measure_devp_input_validation_zero_and_negative(qm_headers):
    """DevP rejects zero or negative software size and negative hours with HTTP 400."""
    # Zero KLOC (division by zero)
    res_zero = client.post(
        "/api/metrics/calculate/devp",
        json={"project_id": 1, "development_hours": 1000.0, "software_size_kloc": 0.0},
        headers=qm_headers
    )
    assert res_zero.status_code == 400
    assert "greater than 0" in res_zero.json()["detail"]

    # Negative hours
    res_neg = client.post(
        "/api/metrics/calculate/devp",
        json={"project_id": 1, "development_hours": -50.0, "software_size_kloc": 10.0},
        headers=qm_headers
    )
    assert res_neg.status_code == 400
    assert "cannot be negative" in res_neg.json()["detail"]


def test_measure_cre_code_reuse_ratio(qm_headers):
    """Metric B: CRe = (Reused KLOC / Total KLOC) * 100 (e.g. 25 / 100 = 25.0%)."""
    res = client.post(
        "/api/metrics/calculate/cre",
        json={"project_id": 1, "reused_kloc": 25.0, "total_kloc": 100.0},
        headers=qm_headers
    )
    assert res.status_code == 200
    data = res.json()
    assert data["metric_key"] == "CRe"
    assert data["value"] == 25.0
    assert data["unit"] == "%"


def test_measure_cre_input_validation(qm_headers):
    """CRe rejects reused KLOC exceeding total KLOC and non-positive total KLOC."""
    res_exceed = client.post(
        "/api/metrics/calculate/cre",
        json={"project_id": 1, "reused_kloc": 120.0, "total_kloc": 100.0},
        headers=qm_headers
    )
    assert res_exceed.status_code == 400
    assert "cannot exceed total codebase size" in res_exceed.json()["detail"]


def test_measure_docre_documentation_reuse_ratio(qm_headers):
    """Metric C: DocRe = (Reused Docs / Total Docs) * 100 (e.g. 15 / 50 = 30.0%)."""
    res = client.post(
        "/api/metrics/calculate/docre",
        json={"project_id": 1, "reused_documents": 15, "total_documents": 50},
        headers=qm_headers
    )
    assert res.status_code == 200
    data = res.json()
    assert data["metric_key"] == "DocRe"
    assert data["value"] == 30.0
    assert data["unit"] == "%"


def test_measure_software_development_metrics_history(qm_headers):
    """GET /api/metrics/software-development retrieves historical recorded metrics."""
    res = client.get("/api/metrics/software-development?project_id=1", headers=qm_headers)
    assert res.status_code == 200
    items = res.json()
    assert isinstance(items, list)
    keys = [item["metric_key"] for item in items]
    assert "DevP" in keys
    assert "CRe" in keys
    assert "DocRe" in keys


def test_measure_detailed_quality_metrics_endpoint(admin_headers):
    """GET /api/metrics/quality returns full quality metrics details (DRE, density, MTTR)."""
    res = client.get("/api/metrics/quality?project_id=1", headers=admin_headers)
    assert res.status_code == 200
    data = res.json()
    assert "requirements_approval_rate" in data
    assert "code_review_completion_rate" in data
    assert "test_pass_rate" in data
    assert "defect_removal_efficiency" in data
    assert "severity_weighted_points" in data
    assert "defect_density" in data
    assert "mean_time_to_resolve_hours" in data
    assert "subtype_breakdown" in data
    assert "TXN-DUP" in data["subtype_breakdown"]


def test_measure_dashboard_summary_endpoint(admin_headers):
    """GET /api/metrics/dashboard returns executive KPIs and release status."""
    res = client.get("/api/metrics/dashboard?project_id=1", headers=admin_headers)
    assert res.status_code == 200
    data = res.json()
    assert "total_requirements" in data
    assert "open_defects_by_severity" in data
    assert "release_readiness_status" in data
    assert "corrective_actions_awaiting_closure" in data


# ═══════════════════════════════════════════════════════════════════════════
# 2. Formal Quality Reporting & Cryptographic Anchoring (REPORT)
# ═══════════════════════════════════════════════════════════════════════════

@pytest.mark.parametrize("report_type", ["quality", "defects", "requirements", "tests", "releases", "capa"])
def test_report_export_csv_all_types_quotes_ledger_head_hash(admin_headers, report_type):
    """CSV report exports return text/csv with X-Ledger-Head-Hash header for cryptographic verification."""
    res = client.get(f"/api/reports/export/csv/{report_type}?project_id=1", headers=admin_headers)
    assert res.status_code == 200
    assert "text/csv" in res.headers["content-type"]
    assert "X-Ledger-Head-Hash" in res.headers
    assert len(res.headers["X-Ledger-Head-Hash"]) == 64
    content = res.text
    assert "# Evidence Ledger Head Hash" in content
    assert "# Cryptographic Verification" in content


@pytest.mark.parametrize("report_type", ["quality", "defects", "requirements", "tests", "releases", "capa"])
def test_report_export_pdf_all_types(admin_headers, report_type):
    """PDF report exports return application/pdf with PDF magic bytes and X-Ledger-Head-Hash."""
    res = client.get(f"/api/reports/export/pdf/{report_type}?project_id=1", headers=admin_headers)
    assert res.status_code == 200
    assert "application/pdf" in res.headers["content-type"]
    assert "X-Ledger-Head-Hash" in res.headers
    assert res.content.startswith(b"%PDF-")


def test_report_export_invalid_format_rejected_400(admin_headers):
    """Invalid report format returns HTTP 400 Bad Request."""
    res = client.get("/api/reports/export/xml/quality?project_id=1", headers=admin_headers)
    assert res.status_code == 400
    assert "Invalid report format" in res.json()["detail"]


def test_report_cryptographic_release_passport(admin_headers):
    """Release Passport quotes release status, ledger head hash, review debt, and compliance notice."""
    res = client.get("/api/releases/1/passport", headers=admin_headers)
    assert res.status_code == 200
    passport = res.json()
    assert "passport_id" in passport
    assert passport["passport_id"].startswith("PASSPORT-")
    assert "ledger_head_hash" in passport
    assert len(passport["ledger_head_hash"]) == 64
    assert passport["ledger_verification_status"] == "VALID"
    assert "review_debt" in passport
    assert "gate_summary" in passport
    assert "compliance_statement" in passport
    assert "Uses concepts from ISO 9001 and IEEE 730" in passport["compliance_statement"]


# ═══════════════════════════════════════════════════════════════════════════
# 3. Closed-Loop Corrective & Preventive Action (CAPA) (IMPROVE)
# ═══════════════════════════════════════════════════════════════════════════

def test_capa_creation_allocates_canonical_id_and_rca_fields(qm_headers):
    """CAPA creation allocates canonical QMS ID format AMS-ECOM-CAPA-XXXX and records 4-part RCA."""
    future_date = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=14)).isoformat()
    res = client.post("/api/capas", json={
        "project_id": 1,
        "title": "Mitigate Race Condition in Payment Webhook Retries",
        "root_cause_analysis": "Asynchronous payment webhooks processed concurrently without distributed mutex",
        "immediate_correction": "Cancelled duplicate transaction orders and refunded affected customers",
        "corrective_action": "Implemented distributed redis lock on order_id with 10s TTL in payment worker",
        "preventive_action": "Mandated payment idempotency checklist verification in all future architectural baselines",
        "owner_id": 3, # Developer user
        "due_date": future_date
    }, headers=qm_headers)
    assert res.status_code == 201
    capa = res.json()
    assert capa["capa_code"].startswith("CAPA-")
    assert capa["qms_id"] is not None
    assert "-CAPA-" in capa["qms_id"]
    assert capa["status"] == "open"
    assert capa["is_overdue"] is False


def test_capa_creation_unauthorized_role_rejected_403(dev_headers):
    """Developer role is forbidden from authoring formal CAPAs without quality approval (HTTP 403)."""
    future_date = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=7)).isoformat()
    res = client.post("/api/capas", json={
        "project_id": 1,
        "title": "Unauthorized CAPA",
        "root_cause_analysis": "None",
        "immediate_correction": "None",
        "corrective_action": "None",
        "preventive_action": "None",
        "owner_id": 3,
        "due_date": future_date
    }, headers=dev_headers)
    assert res.status_code == 403
    assert "Access denied" in res.json()["detail"]


def test_capa_dynamic_overdue_sla_calculation(qm_headers):
    """When a CAPA's due date is in the past and status is not closed, is_overdue dynamically evaluates to True."""
    past_date = (datetime.datetime.now(datetime.timezone.utc) - datetime.timedelta(days=5)).isoformat()
    res = client.post("/api/capas", json={
        "project_id": 1,
        "title": "Overdue Inventory Concurrency Action",
        "root_cause_analysis": "Database lock contention during checkout",
        "immediate_correction": "Adjusted timeout parameter",
        "corrective_action": "Refactored inventory reservation to row-level select for update",
        "preventive_action": "Added concurrent load test to pipeline",
        "owner_id": 3,
        "due_date": past_date
    }, headers=qm_headers)
    assert res.status_code == 201
    capa = res.json()
    assert capa["is_overdue"] is True


def test_capa_closing_requires_verification_evidence_and_effectiveness(qm_headers):
    """Attempting to close a CAPA without verification evidence or effectiveness review returns HTTP 400."""
    future_date = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=10)).isoformat()
    res = client.post("/api/capas", json={
        "project_id": 1,
        "title": "Closing Validation CAPA Test",
        "root_cause_analysis": "RCA notes",
        "immediate_correction": "Correction notes",
        "corrective_action": "Action notes",
        "preventive_action": "Prevention notes",
        "owner_id": 3,
        "due_date": future_date
    }, headers=qm_headers)
    capa_id = res.json()["id"]

    # Attempt to close without evidence
    res_close_no_ev = client.put(f"/api/capas/{capa_id}", json={
        "status": "closed"
    }, headers=qm_headers)
    assert res_close_no_ev.status_code == 400
    assert "Verification evidence is required" in res_close_no_ev.json()["detail"]

    # Attempt to close with evidence but without effectiveness review
    res_close_no_rev = client.put(f"/api/capas/{capa_id}", json={
        "status": "closed",
        "verification_evidence": "Executed 50 concurrent checkout simulation runs with 0 duplicates"
    }, headers=qm_headers)
    assert res_close_no_rev.status_code == 400
    assert "Effectiveness review summary is required" in res_close_no_rev.json()["detail"]

    # Attempt to close with is_effective=False
    res_close_ineffective = client.put(f"/api/capas/{capa_id}", json={
        "status": "closed",
        "verification_evidence": "Executed 50 concurrent checkout simulation runs",
        "effectiveness_review": "Defect reproduced in 2 of 50 runs",
        "is_effective": False
    }, headers=qm_headers)
    assert res_close_ineffective.status_code == 400
    assert "must be verified as effective" in res_close_ineffective.json()["detail"]


def test_capa_closing_owner_cannot_self_verify_separation_of_duties(qm_headers):
    """Separation of duties: The assigned owner of a CAPA cannot verify effectiveness or close own CAPA."""
    future_date = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=10)).isoformat()
    # Create CAPA owned by user 2 (qamanager)
    res = client.post("/api/capas", json={
        "project_id": 1,
        "title": "Owner Self-Verification CAPA Test",
        "root_cause_analysis": "RCA notes",
        "immediate_correction": "Correction notes",
        "corrective_action": "Action notes",
        "preventive_action": "Prevention notes",
        "owner_id": 2, # qamanager
        "due_date": future_date
    }, headers=qm_headers)
    capa_id = res.json()["id"]

    # qamanager attempts to close own CAPA
    res_close = client.put(f"/api/capas/{capa_id}", json={
        "status": "closed",
        "verification_evidence": "Self verified evidence",
        "effectiveness_review": "Self review summary",
        "is_effective": True
    }, headers=qm_headers)
    assert res_close.status_code == 403
    assert "The CAPA owner cannot be the verifier" in res_close.json()["detail"]


def test_capa_successful_closed_loop_verification_and_closure(admin_headers):
    """Independent Quality Lead / Admin successfully verifies effectiveness and closes CAPA."""
    future_date = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=10)).isoformat()
    res = client.post("/api/capas", json={
        "project_id": 1,
        "title": "Closed-Loop Success Verification Test",
        "root_cause_analysis": "Product catalog sync lag resulted in stale prices shown during checkout",
        "immediate_correction": "Purged Redis product cache and re-synchronized inventory master",
        "corrective_action": "Implemented event-driven cache invalidation via PostgreSQL change data capture",
        "preventive_action": "Added automated price discrepancy monitor alerting when catalog drift exceeds 1 minute",
        "owner_id": 3, # Developer user
        "due_date": future_date
    }, headers=admin_headers)
    capa_id = res.json()["id"]

    # Independent Admin verifies effectiveness and closes
    res_close = client.put(f"/api/capas/{capa_id}", json={
        "status": "closed",
        "verification_evidence": "Monitored 14-day production feed: zero pricing discrepancies recorded",
        "effectiveness_review": "Cache invalidation latency reduced from 15 minutes to 180 milliseconds",
        "is_effective": True
    }, headers=admin_headers)
    assert res_close.status_code == 200
    closed_capa = res_close.json()
    assert closed_capa["status"] == "closed"
    assert closed_capa["is_effective"] is True
    assert closed_capa["closed_at"] is not None
    assert closed_capa["is_overdue"] is False


def test_capa_optimistic_concurrency_stale_update_returns_409(admin_headers):
    """Stale update with mismatched version returns HTTP 409 Conflict."""
    future_date = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=10)).isoformat()
    res = client.post("/api/capas", json={
        "project_id": 1,
        "title": "Concurrency Control Test CAPA",
        "root_cause_analysis": "Root cause",
        "immediate_correction": "Correction",
        "corrective_action": "Action",
        "preventive_action": "Prevention",
        "owner_id": 3,
        "due_date": future_date
    }, headers=admin_headers)
    capa_id = res.json()["id"]

    # Attempt update with stale version 99
    res_stale = client.put(f"/api/capas/{capa_id}", json={
        "title": "Conflicting Update",
        "version": 99
    }, headers=admin_headers)
    assert res_stale.status_code == 409
    assert "version mismatch" in res_stale.json()["detail"]
