import pytest
from fastapi.testclient import TestClient
from sqlalchemy import text
from app.main import app
from app.database.connection import SessionLocal, get_db
from app.database.init_db import ensure_audit_triggers
from app.models.audit import AuditLog
from app.services.audit import get_ledger_head_hash, verify_ledger_chain, GENESIS_HASH

client = TestClient(app)

def get_active_db():
    if get_db in app.dependency_overrides:
        gen = app.dependency_overrides[get_db]()
        return next(gen)
    return SessionLocal()

@pytest.fixture(scope="module")
def admin_headers():
    return {
        "X-User": "admin",
        "X-Role": "Administrator",
        "Content-Type": "application/json",
    }

@pytest.fixture(scope="module")
def ceo_headers():
    return {
        "X-User": "ceo_alice",
        "X-Role": "CEO",
        "Content-Type": "application/json",
    }

@pytest.fixture(scope="module")
def ba_headers():
    return {
        "X-User": "ba_sarah",
        "X-Role": "BA Team",
        "Content-Type": "application/json",
    }

@pytest.fixture(scope="module")
def dev_headers():
    return {
        "X-User": "dev_david",
        "X-Role": "Developer",
        "Content-Type": "application/json",
    }

@pytest.fixture(scope="module")
def qa_headers():
    return {
        "X-User": "qa_quinn",
        "X-Role": "QA Lead",
        "Content-Type": "application/json",
    }

@pytest.fixture(scope="module")
def ccb_headers():
    return {
        "X-User": "ccb_charlie",
        "X-Role": "CCB Member",
        "Content-Type": "application/json",
    }


def test_1_ledger_hash_chain_validity_after_normal_use(admin_headers):
    """
    Test 1: Verify hash chain integrity after writes.
    Every write action stores prev_hash and entry_hash = SHA-256(prev_hash + canonical_json).
    GET /api/ledger/verify validates the entire chain from genesis.
    """
    # 1. Trigger multiple normal write operations
    res_req = client.post(
        "/api/requirements",
        headers=admin_headers,
        json={
            "project_id": 1,
            "title": "Evidence Ledger Verification Requirement",
            "description": "Requirement to verify cryptographic SHA-256 chaining across write actions.",
            "category": "functional",
            "priority": "High",
            "risk_level": "Low",
            "quality_factor": "Security",
            "acceptance_criteria": "Must cryptographically verify hash chain across write operations.",
        },
    )
    assert res_req.status_code in (200, 201)

    # 2. Check ledger head endpoint
    res_head = client.get("/api/ledger/head", headers=admin_headers)
    assert res_head.status_code == 200
    head_data = res_head.json()
    assert head_data["head_hash"] is not None
    assert len(head_data["head_hash"]) == 64
    assert head_data["total_entries"] > 0
    assert head_data["genesis_hash"] == GENESIS_HASH

    # 3. Check /api/ledger/verify
    res_verify = client.get("/api/ledger/verify", headers=admin_headers)
    assert res_verify.status_code == 200
    verify_data = res_verify.json()
    assert verify_data["valid"] is True
    assert verify_data["entries_checked"] >= head_data["total_entries"]
    assert verify_data["first_broken_entry_id"] is None
    assert verify_data["head_hash"] == head_data["head_hash"]


def test_2_ledger_verification_detects_tampering_in_memory_copy(admin_headers):
    """
    Test 2: Verification detects a modified entry in an in-memory copy.
    The tamper demonstration mutates a field in an in-memory clone of the ledger
    and proves SHA-256 chain verification immediately halts at that exact entry.
    """
    res = client.post("/api/ledger/tamper-demo", headers=admin_headers)
    assert res.status_code == 200
    demo_data = res.json()

    assert demo_data["status"] == "TAMPER_DETECTED"
    assert demo_data["tampered_entry_id"] is not None
    assert demo_data["tampered_field"] == "before_after_summary"
    assert "[TAMPERED]" in demo_data["tampered_value"]

    # Verify that in-memory verification caught the alteration
    simulated = demo_data["verification_result"]
    assert simulated["valid"] is False
    assert simulated["first_broken_entry_id"] == demo_data["tampered_entry_id"]
    assert "Corrupted content" in simulated["failure_reason"] or "Broken chain" in simulated["failure_reason"]


def test_3_real_database_untouched_by_tamper_demo(admin_headers):
    """
    Test 3: Prove that the live database was completely untouched by the tamper demonstration.
    """
    db = get_active_db()
    try:
        # Pre-check live chain
        pre_verify = verify_ledger_chain(db)
        pre_head = get_ledger_head_hash(db)
        assert pre_verify["valid"] is True

        # Run tamper demonstration
        res = client.post("/api/ledger/tamper-demo", headers=admin_headers)
        assert res.status_code == 200

        # Post-check live chain
        post_verify = verify_ledger_chain(db)
        post_head = get_ledger_head_hash(db)

        # Real DB MUST remain 100% valid with identical head hash
        assert post_verify["valid"] is True
        assert post_head == pre_head
        assert post_verify["entries_checked"] == pre_verify["entries_checked"]
    finally:
        db.close()


def test_4_sqlite_trigger_blocks_direct_update_and_delete():
    """
    Test 4: Entries are append-only at the database level.
    SQLite triggers prevent UPDATE or DELETE on audit_logs.
    """
    db = get_active_db()
    try:
        ensure_audit_triggers(bind_engine=db.bind)
        first_entry = db.query(AuditLog).first()
        assert first_entry is not None

        # Attempt direct SQL UPDATE on audit_logs -> MUST raise exception / abort
        with pytest.raises(Exception) as exc_update:
            db.execute(text(f"UPDATE audit_logs SET action = 'ILLEGAL_UPDATE' WHERE id = {first_entry.id}"))
            db.commit()
        assert "immutable" in str(exc_update.value).lower() or "abort" in str(exc_update.value).lower()
        db.rollback()

        # Attempt direct SQL DELETE on audit_logs -> MUST raise exception / abort
        with pytest.raises(Exception) as exc_delete:
            db.execute(text(f"DELETE FROM audit_logs WHERE id = {first_entry.id}"))
            db.commit()
        assert "immutable" in str(exc_delete.value).lower() or "delete" in str(exc_delete.value).lower() or "abort" in str(exc_delete.value).lower()
        db.rollback()
    finally:
        db.close()


def test_5_reports_and_passports_quote_ledger_head_hash(admin_headers):
    """
    Test 5: Reports and release passports quote the ledger head hash at the time they were created.
    """
    # 1. Export CSV report
    res_csv = client.get("/api/reports/export/csv/defects?project_id=1", headers=admin_headers)
    assert res_csv.status_code == 200
    assert "X-Ledger-Head-Hash" in res_csv.headers
    csv_head = res_csv.headers["X-Ledger-Head-Hash"]
    assert len(csv_head) == 64
    assert "# Evidence Ledger Head Hash" in res_csv.text

    # 2. Export PDF report
    res_pdf = client.get("/api/reports/export/pdf/quality?project_id=1", headers=admin_headers)
    assert res_pdf.status_code == 200
    assert "X-Ledger-Head-Hash" in res_pdf.headers
    assert len(res_pdf.headers["X-Ledger-Head-Hash"]) == 64

    # 3. Request Release Passport
    res_passport = client.get("/api/releases/1/passport", headers=admin_headers)
    assert res_passport.status_code == 200
    passport = res_passport.json()
    assert "ledger_head_hash" in passport
    assert len(passport["ledger_head_hash"]) == 64
    assert passport["ledger_verification_status"] == "VALID"
    assert passport["entries_in_ledger"] > 0
    assert "passport_id" in passport


def test_6_next_best_action_inbox_role_specific_matching(
    ceo_headers, ba_headers, dev_headers, qa_headers, ccb_headers
):
    """
    Test 6: 'Next best action' inbox computes a ranked list from real data
    specific to the current persona/role.
    """
    from app.database.init_db import sync_inbox_demo_state
    db = get_active_db()
    try:
        sync_inbox_demo_state(db)
    finally:
        db.close()

    # CEO Inbox: Expects Executive Approval items
    res_ceo = client.get("/api/inbox/actions", headers=ceo_headers)
    assert res_ceo.status_code == 200
    ceo_inbox = res_ceo.json()
    assert ceo_inbox["role"] == "CEO"
    assert any("CEO approval" in a["title"] or "executive approval" in a["title"] for a in ceo_inbox["actions"])

    # BA Team Inbox: Expects Checklist items needing signature
    res_ba = client.get("/api/inbox/actions", headers=ba_headers)
    assert res_ba.status_code == 200
    ba_inbox = res_ba.json()
    assert ba_inbox["role"] == "BA Team"
    assert any("checklist" in a["title"].lower() and "signature" in a["title"].lower() for a in ba_inbox["actions"])

    # Developer Inbox: Expects Open Defects or Code Reviews
    res_dev = client.get("/api/inbox/actions", headers=dev_headers)
    assert res_dev.status_code == 200
    dev_inbox = res_dev.json()
    assert dev_inbox["role"] == "Developer"
    assert any("defect" in a["title"].lower() or "code review" in a["title"].lower() for a in dev_inbox["actions"])

    # QA Lead Inbox: Expects Resolved Defects awaiting re-test verification or mandatory tests
    res_qa = client.get("/api/inbox/actions", headers=qa_headers)
    assert res_qa.status_code == 200
    qa_inbox = res_qa.json()
    assert qa_inbox["role"] == "QA Lead"
    assert any("re-test" in a["title"].lower() or "test" in a["title"].lower() for a in qa_inbox["actions"])

    # CCB Member Inbox: Expects Change Requests in CCB review
    res_ccb = client.get("/api/inbox/actions", headers=ccb_headers)
    assert res_ccb.status_code == 200
    ccb_inbox = res_ccb.json()
    assert ccb_inbox["role"] == "CCB Member"
    assert any("ccb vote" in a["title"].lower() for a in ccb_inbox["actions"])

    # Verify each role sees a distinct count and set of actions
    assert ceo_inbox["actions"] != dev_inbox["actions"]
    assert ba_inbox["actions"] != ccb_inbox["actions"]
