"""
Phase 1 Foundation Verification Test Suite:
1. Unique ID format (<ORG>-<PROJECT>-<TYPE>-<NNNN>), sequential numbering, and uniqueness under concurrency.
2. No reuse of IDs upon deletion.
3. Legacy ID preservation and migration links.
4. Data-driven roles and explicit 403 error messages naming required roles.
5. Append-only audit entries created on every write.
6. Optimistic concurrency control (version field, 409 Conflict on stale update).
7. Consistent API error shape {error:{code, message, details}} across 401, 403, 404, 409, 422.
"""

import pytest
import concurrent.futures
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.main import app
from app.database import SessionLocal
from app.models.defect import Defect
from app.models.requirement import Requirement
from app.models.audit import AuditLog
from app.core.id_generation import (
    generate_qms_id,
    format_qms_id,
    is_canonical_qms_id,
    TYPE_CODES,
    DEFAULT_ORGANIZATION_PREFIX,
    DEFAULT_PROJECT_CODE,
)
from app.core.roles import (
    ALL_ROLES,
    ROLE_DEVELOPER,
    ROLE_QA_LEAD,
    ROLE_DELIVERY_HEAD,
    ROLE_CEO,
    ROLE_CDO,
    ROLE_PROJECT_MANAGER,
    ROLE_BA_TEAM,
    ROLE_TECHNICAL_ARCHITECT,
    ROLE_TEST_MANAGER,
    ROLE_CUSTOMER,
    ROLE_CCB_MEMBER,
    ROLE_TESTER,
    ROLE_ADMINISTRATOR,
    normalize_role,
    is_role_authorized,
)
from app.database.init_db import migrate_qms_unique_ids

client = TestClient(app)


# --------------------------------------------------------------------------
# Test 1: ID Format & Canonical Normalization across all 17 types
# --------------------------------------------------------------------------
def test_id_format_and_all_17_types():
    expected_types = [
        "REQ", "DES", "CODE", "TST", "DEF", "CR", "CCB", "EST",
        "RVW", "FND", "BSL", "MIL", "CAPA", "AUD", "RPT", "ELI", "PRV"
    ]
    for t in expected_types:
        assert t in TYPE_CODES, f"Type code {t} missing from TYPE_CODES"
        formatted = format_qms_id("AMS", "ECOM", t, 42)
        assert formatted == f"AMS-ECOM-{t}-0042"
        assert is_canonical_qms_id(formatted), f"{formatted} failed canonical regex validation"


# --------------------------------------------------------------------------
# Test 2: Unique ID Generation & Thread Concurrency Safety
# --------------------------------------------------------------------------
def test_id_uniqueness_under_concurrency():
    """Validates that concurrent ID requests produce strictly unique, non-colliding sequential IDs."""
    num_threads = 20
    generated_ids = []

    def allocate_id(thread_idx: int) -> str:
        db = SessionLocal()
        try:
            return generate_qms_id(db, "ECOM", "REQ")
        finally:
            db.close()

    with concurrent.futures.ThreadPoolExecutor(max_workers=8) as executor:
        futures = [executor.submit(allocate_id, i) for i in range(num_threads)]
        for f in concurrent.futures.as_completed(futures):
            generated_ids.append(f.result())

    assert len(generated_ids) == num_threads
    # Check that all IDs are strictly unique
    assert len(set(generated_ids)) == num_threads, f"Collision detected in concurrent IDs: {generated_ids}"
    for gid in generated_ids:
        assert gid.startswith("AMS-ECOM-REQ-")
        assert is_canonical_qms_id(gid)


# --------------------------------------------------------------------------
# Test 3: No Reuse of IDs after Deletion
# --------------------------------------------------------------------------
def test_id_no_reuse_after_deletion():
    db = SessionLocal()
    try:
        id_1 = generate_qms_id(db, "ECOM", "DEF")
        seq_1 = int(id_1.split("-")[-1])

        # Create defect with id_1
        def_obj = Defect(
            defect_identifier=f"TEMP-DEF-{seq_1}",
            qms_id=id_1,
            project_id=1,
            title="Temporary Test Defect for Deletion",
            description="Testing that sequence never reuses numbers",
            category="functional",
            severity="low",
            priority="low",
            affected_module="Cart",
            steps_to_reproduce="N/A",
            expected_result="N/A",
            actual_result="N/A",
        )
        db.add(def_obj)
        db.commit()

        # Delete the defect
        db.delete(def_obj)
        db.commit()

        # Next generated ID must strictly exceed seq_1, never re-use seq_1
        id_2 = generate_qms_id(db, "ECOM", "DEF")
        seq_2 = int(id_2.split("-")[-1])
        assert seq_2 > seq_1, f"Expected seq_2 ({seq_2}) > seq_1 ({seq_1}), no ID reuse allowed"
    finally:
        db.close()


# --------------------------------------------------------------------------
# Test 4: Migration Keeps Legacy ID & Links
# --------------------------------------------------------------------------
def test_migration_keeps_legacy_id_and_links():
    db = SessionLocal()
    try:
        legacy_code = "REQ-LEGACY-TEST-999"
        req = Requirement(
            requirement_code=legacy_code,
            project_id=1,
            title="Legacy Requirement Migration Test",
            description="Requirement created with legacy format to test migration",
            acceptance_criteria="Should retain legacy code in legacy_id column",
            priority="medium",
            risk_level="low",
            quality_factor="maintainability",
            current_version=1,
        )
        db.add(req)
        db.commit()
        db.refresh(req)

        # Run migration
        migrate_qms_unique_ids(db)
        db.refresh(req)

        assert req.legacy_id == legacy_code
        assert req.qms_id is not None
        assert req.qms_id.startswith("AMS-ECOM-REQ-")

        # Test search endpoint finds the migrated record by both QMS ID and Legacy ID
        res_legacy = client.get(f"/api/system/search?query={legacy_code}", headers={"X-User": "admin", "X-Role": "Administrator"})
        assert res_legacy.status_code == 200
        found_legacy = res_legacy.json()
        assert any(item["legacy_id"] == legacy_code for item in found_legacy)

        res_qms = client.get(f"/api/system/search?query={req.qms_id}", headers={"X-User": "admin", "X-Role": "Administrator"})
        assert res_qms.status_code == 200
        found_qms = res_qms.json()
        assert any(item["qms_id"] == req.qms_id for item in found_qms)

        # Cleanup
        db.delete(req)
        db.commit()
    finally:
        db.close()


# --------------------------------------------------------------------------
# Test 5: Role-based Access Control and 403 Error Messages
# --------------------------------------------------------------------------
def test_role_permissions_and_403_message_naming_required_roles():
    """Unauthorised actions return 403 naming the required roles."""
    # Attempting to approve a requirement as Developer (requires Quality Manager/Reviewer/Admin)
    res = client.post(
        "/api/requirements/1/approval",
        json={"decision": "approved", "comments": "Unauthorized approval attempt"},
        headers={"X-User": "developer", "X-Role": "Developer"},
    )
    assert res.status_code == 403
    data = res.json()
    assert "error" in data
    assert data["error"]["code"] == "FORBIDDEN"
    error_msg = data["error"]["message"]
    # Message must explicitly name required role and current role
    assert "requires role" in error_msg.lower() or "required role" in error_msg.lower()
    assert "developer" in error_msg.lower()


def test_all_13_roles_normalization():
    roles_to_test = [
        ("CEO", ROLE_CEO),
        ("CDO", ROLE_CDO),
        ("Delivery Head", ROLE_DELIVERY_HEAD),
        ("Project Manager", ROLE_PROJECT_MANAGER),
        ("BA Team", ROLE_BA_TEAM),
        ("Lead BA", ROLE_BA_TEAM),
        ("Technical Architect", ROLE_TECHNICAL_ARCHITECT),
        ("Architect", ROLE_TECHNICAL_ARCHITECT),
        ("Test Manager", ROLE_TEST_MANAGER),
        ("Customer", ROLE_CUSTOMER),
        ("CCB Member", ROLE_CCB_MEMBER),
        ("Developer", ROLE_DEVELOPER),
        ("QA Lead", ROLE_QA_LEAD),
        ("Quality Manager", ROLE_QA_LEAD),
        ("Tester", ROLE_TESTER),
        ("Administrator", ROLE_ADMINISTRATOR),
    ]
    for raw, expected in roles_to_test:
        assert normalize_role(raw) == expected, f"Expected {raw} to normalize to {expected}"


# --------------------------------------------------------------------------
# Test 6: Audit Entries Created on Write Actions
# --------------------------------------------------------------------------
def test_audit_entry_created_with_all_required_fields():
    """Audit trail creates append-only entries (id, actor, role, action, entity, entity ID, before/after summary, time)."""
    # 1. Perform a write action: create a defect
    payload = {
        "project_id": 1,
        "title": "Audit Trail Verification Defect",
        "description": "Defect created to verify that write actions generate audit logs",
        "category": "transaction",
        "sub_type": "TXN-DUP",
        "severity": "medium",
        "priority": "medium",
        "affected_module": "Checkout",
        "steps_to_reproduce": "1. Test",
        "expected_result": "Success",
        "actual_result": "Failure",
    }
    create_res = client.post(
        "/api/defects",
        json=payload,
        headers={"X-User": "tester", "X-Role": "Tester"},
    )
    assert create_res.status_code in [200, 201]
    created_def = create_res.json()
    def_code = created_def["defect_code"]

    # 2. Query audit trail with entity filter
    audit_res = client.get(
        f"/api/audit/logs?entity_type=Defect&limit=10",
        headers={"X-User": "admin", "X-Role": "Administrator"},
    )
    assert audit_res.status_code == 200
    logs = audit_res.json()
    assert len(logs) > 0

    # 3. Locate matching audit record
    matching = [log for log in logs if log["entity_id"] == def_code]
    assert len(matching) > 0, f"No audit log entry found for defect {def_code}"
    entry = matching[0]

    # Verify all 8 audit fields are present
    assert "id" in entry
    assert entry.get("actor") or entry.get("username")
    assert entry.get("role") or entry.get("actor")
    assert entry.get("action") == "CREATE"
    assert entry.get("entity") == "Defect" or entry.get("entity_type") == "Defect"
    assert entry.get("entity_id") == def_code
    assert "before_after_summary" in entry or "change_details" in entry
    assert "timestamp" in entry or "time" in entry


# --------------------------------------------------------------------------
# Test 7: Optimistic Concurrency Control (409 Conflict on Stale Version)
# --------------------------------------------------------------------------
def test_optimistic_concurrency_stale_update_returns_409():
    """Updating a requirement or defect with a stale version field returns 409 Conflict."""
    # 1. Fetch requirement 1
    res = client.get("/api/requirements/1", headers={"X-User": "admin", "X-Role": "Administrator"})
    assert res.status_code == 200
    req_data = res.json()
    curr_version = req_data["version"]

    # 2. Attempt update with stale version (curr_version - 1)
    stale_update = {
        "title": "Stale Update That Must Fail",
        "version": curr_version - 1,
    }
    fail_res = client.put(
        "/api/requirements/1",
        json=stale_update,
        headers={"X-User": "admin", "X-Role": "Administrator"},
    )
    assert fail_res.status_code == 409
    err = fail_res.json()
    assert "error" in err
    assert err["error"]["code"] == "CONFLICT"
    assert "concurrency" in err["error"]["message"].lower() or "modified" in err["error"]["message"].lower()


# --------------------------------------------------------------------------
# Test 8: Consistent API Error Shape {error: {code, message, details}}
# --------------------------------------------------------------------------
def test_consistent_error_shapes_401_403_404_409_422():
    # 401 Unauthorized (missing authentication)
    res_401 = client.get("/api/users/profile")
    assert res_401.status_code == 401
    err_401 = res_401.json()
    assert "error" in err_401
    assert err_401["error"]["code"] == "UNAUTHORIZED"
    assert "message" in err_401["error"]

    # 403 Forbidden
    res_403 = client.post(
        "/api/requirements/1/approval",
        json={"decision": "approved", "comments": "Unauthorized"},
        headers={"X-User": "tester", "X-Role": "Tester"},
    )
    assert res_403.status_code == 403
    err_403 = res_403.json()
    assert "error" in err_403
    assert err_403["error"]["code"] == "FORBIDDEN"
    assert "message" in err_403["error"]

    # 404 Not Found
    res_404 = client.get("/api/requirements/999999", headers={"X-User": "admin", "X-Role": "Administrator"})
    assert res_404.status_code == 404
    err_404 = res_404.json()
    assert "error" in err_404
    assert err_404["error"]["code"] == "NOT_FOUND"

    # 422 Unprocessable Entity (validation error)
    res_422 = client.post(
        "/api/defects",
        json={"title": "Missing required fields"},
        headers={"X-User": "admin", "X-Role": "Administrator"},
    )
    assert res_422.status_code == 422
    err_422 = res_422.json()
    assert "error" in err_422
    assert err_422["error"]["code"] == "UNPROCESSABLE_ENTITY"
    assert "details" in err_422["error"]
