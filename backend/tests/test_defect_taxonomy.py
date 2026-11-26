import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.database import SessionLocal
from app.models.defect import Defect
from app.core.defect_taxonomy import (
    SUB_TYPES,
    SEVERITY_WEIGHTS,
    suggest_subtypes,
    calculate_dre,
    calculate_capa_ranking,
)

client = TestClient(app)

@pytest.fixture(scope="module", autouse=True)
def setup_test_data():
    from app.seed import seed_database
    db = SessionLocal()
    seed_database(db)
    db.close()

@pytest.fixture(scope="module")
def admin_token():
    res = client.post("/api/auth/login", json={"username": "admin", "password": "Admin@12345"})
    assert res.status_code == 200
    return res.json()["access_token"]


# Test 1: Creating transaction defect without sub_type returns 422
def test_transaction_defect_missing_subtype_rejected_422(admin_token):
    headers = {"Authorization": f"Bearer {admin_token}"}
    
    # Missing sub_type
    payload_no_subtype = {
        "project_id": 1,
        "title": "Unclassified transaction glitch",
        "description": "Payment was processed with error",
        "category": "transaction",
        "severity": "high",
        "priority": "high",
        "affected_module": "Payment Gateway",
        "steps_to_reproduce": "1. Pay\n2. Wait",
        "expected_result": "Success",
        "actual_result": "Error",
        "phase_injected": "Code",
        "phase_detected": "Test",
    }
    res = client.post("/api/defects", json=payload_no_subtype, headers=headers)
    assert res.status_code == 422, f"Expected 422 for missing sub_type, got {res.status_code}: {res.text}"

    # Invalid sub_type
    payload_invalid_subtype = dict(payload_no_subtype)
    payload_invalid_subtype["sub_type"] = "INVALID-CODE-999"
    res2 = client.post("/api/defects", json=payload_invalid_subtype, headers=headers)
    assert res2.status_code == 422, f"Expected 422 for invalid sub_type, got {res2.status_code}: {res2.text}"


# Test 2: Creating defects with each valid sub_type succeeds
@pytest.mark.parametrize("sub_type,category", [
    ("TXN-DUP", "transaction"),
    ("TXN-FAIL", "transaction"),
    ("TXN-AMT", "transaction"),
    ("TXN-STATE", "transaction"),
    ("TXN-INV", "transaction"),
    ("DAT-PROD", "data_integrity"),
    ("DLV", "functional"),
])
def test_create_all_valid_subtypes_succeeds(admin_token, sub_type, category):
    headers = {"Authorization": f"Bearer {admin_token}"}
    payload = {
        "project_id": 1,
        "title": f"Validation test for {sub_type}",
        "description": f"Testing creation of defect sub-type {sub_type}",
        "category": category,
        "sub_type": sub_type,
        "severity": "medium",
        "priority": "medium",
        "affected_module": "Automated Test Suite",
        "steps_to_reproduce": "Automated verification steps",
        "expected_result": "Properly registered defect",
        "actual_result": "Defect created with sub-type",
        "phase_injected": "Code",
        "phase_detected": "Test",
    }
    res = client.post("/api/defects", json=payload, headers=headers)
    assert res.status_code == 200, f"Failed to create defect with {sub_type}: {res.text}"
    data = res.json()
    assert data["sub_type"] == sub_type
    assert data["category"] == category
    assert data["phase_injected"] == "Code"
    assert data["phase_detected"] == "Test"


# Test 3: Legacy payment_transaction migration maps to transaction and TXN-DUP
def test_legacy_payment_transaction_migration():
    # Instantiating the ORM model with legacy category
    defect = Defect(
        defect_code="LEGACY-001",
        project_id=1,
        title="Old payment transaction defect",
        description="Recorded before taxonomy split",
        category="payment_transaction",
        severity="high",
        priority="high",
        affected_module="Payment Service",
        steps_to_reproduce="Legacy step",
        expected_result="Success",
        actual_result="Failure",
    )
    assert defect.category == "transaction"
    assert defect.sub_type == "TXN-DUP"


# Test 4: Gate blocks on open Critical transaction defect and names TXN-DUP in the message
def test_release_gate_blocks_and_names_txndup(admin_token):
    headers = {"Authorization": f"Bearer {admin_token}"}
    
    # Evaluate release 1
    res = client.post("/api/releases/1/evaluate", headers=headers)
    assert res.status_code == 200
    gate_data = res.json()
    assert gate_data["release_decision"] == "BLOCKED"

    # Find Rule 5 (GATE-DEFECT)
    checks = gate_data["gate_results"]
    defect_check = next((c for c in checks if c["check_code"] == "GATE-DEFECT"), None)
    assert defect_check is not None, "GATE-DEFECT check not found"
    assert defect_check["status"] == "FAIL"
    # Verify sub_type is named in explanation
    assert "TXN-DUP" in defect_check["explanation"]
    assert "transaction defect" in defect_check["explanation"].lower()


# Test 5: Defect Removal Efficiency (DRE) calculation on known dataset
def test_defect_removal_efficiency_calculation():
    sample_defects = [
        {"phase_detected": "Requirements"},
        {"phase_detected": "Design"},
        {"phase_detected": "Code"},
        {"phase_detected": "Test"},
        {"phase_detected": "Test"},
        {"phase_detected": "Test"},
        {"phase_detected": "UAT"},
        {"phase_detected": "Production"},
    ]
    # Pre-UAT count = 6, Total = 8 -> 6/8 = 75.0%
    dre = calculate_dre(sample_defects)
    assert dre == 75.0

    # 100% pre-UAT detection
    all_pre_uat = [{"phase_detected": "Test"}, {"phase_detected": "Code"}]
    assert calculate_dre(all_pre_uat) == 100.0

    # Empty list
    assert calculate_dre([]) == 100.0


# Test 6: CAPA ranking order by severity-weighted score
def test_capa_ranking_order_by_severity_weighted_score(admin_token):
    headers = {"Authorization": f"Bearer {admin_token}"}
    res = client.get("/api/defects/capa-ranking?project_id=1", headers=headers)
    assert res.status_code == 200
    rankings = res.json()
    assert len(rankings) > 0

    # Check descending order of weighted_points
    points = [r["weighted_points"] for r in rankings]
    assert points == sorted(points, reverse=True), f"Rankings not ordered descending: {points}"

    # Verify ranking items contain required fields
    for r in rankings:
        assert "sub_type" in r
        assert "category" in r
        assert "weighted_points" in r
        assert "typical_root_cause" in r
        assert "corrective_action" in r
        assert "preventive_action" in r


# Test 7: Suggestion helper returns expected sub-type for keywords
@pytest.mark.parametrize("query,expected_code", [
    ("duplicate payment charged twice on webhook", "TXN-DUP"),
    ("gateway timeout order not created", "TXN-FAIL"),
    ("tax calculation mismatch and coupon discount wrong", "TXN-AMT"),
    ("stuck in pending state transition out of order", "TXN-STATE"),
    ("inventory oversell out of stock race condition", "TXN-INV"),
    ("product description out of sync catalog cache", "DAT-PROD"),
    ("carrier tracking status sync delay", "DLV"),
])
def test_suggest_category_keywords(admin_token, query, expected_code):
    headers = {"Authorization": f"Bearer {admin_token}"}
    res = client.get(f"/api/defects/suggest?text={query}", headers=headers)
    assert res.status_code == 200
    data = res.json()
    assert "suggestions" in data
    codes = [s["sub_type"] for s in data["suggestions"]]
    assert expected_code in codes, f"Expected {expected_code} in suggestions for '{query}', got: {codes}"
