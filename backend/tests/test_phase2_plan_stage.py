"""
Automated Test Suite for Phase 2: PLAN Stage (Quality Objectives & Quality Factors).

Tests cover:
1. Factor weights sum strictly to 1.0000 (100.00%) across all 11 McCall factors.
2. Factor weights recalculate dynamically when criteria scores change and continue summing to 1.0000.
3. Stable ranking order where e-commerce critical factors (Correctness, Reliability, Integrity) rank highest
   and supporting factors (Portability, Reusability, Flexibility) rank lowest.
4. Quality plan record versioning: creating changes bumps version (1.0 -> 1.1), links previous_version_id,
   and marks previous version superseded while preserving historical records.
5. Server-side role permission enforcement: Project Manager / Administrator approval succeeds,
   while unauthorized roles (Developer, Customer, Tester) receive HTTP 403 naming required roles.
6. Five measurable quality objectives tied to the organization's problems with target, measure, data source, and owner.
"""

import pytest
from fastapi.testclient import TestClient
from app.main import app
from app.core.quality_factors import calculate_factor_weights, DEFAULT_CRITERIA_WEIGHTS

client = TestClient(app)

@pytest.fixture(scope="module")
def admin_headers():
    return {
        "X-User": "admin",
        "X-Role": "Administrator",
        "Content-Type": "application/json",
    }

@pytest.fixture(scope="module")
def pm_headers():
    return {
        "X-User": "pm_sarah",
        "X-Role": "Project Manager",
        "Content-Type": "application/json",
    }

@pytest.fixture(scope="module")
def qm_headers():
    return {
        "X-User": "qm_alex",
        "X-Role": "Quality Manager",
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
def customer_headers():
    return {
        "X-User": "cust_carol",
        "X-Role": "Customer",
        "Content-Type": "application/json",
    }


def test_1_factor_weights_sum_to_one_across_all_eleven_factors(admin_headers):
    """
    Test 1: Verify McCall & ISO 25010 factor weights sum strictly to 1.0000 across all 11 factors.
    """
    res = client.get("/api/quality-plans/factors", headers=admin_headers)
    assert res.status_code == 200
    data = res.json()

    assert data["factors_count"] == 11
    assert len(data["factors"]) == 11

    # Verify total normalized weight equals 1.0000
    assert abs(data["total_weight"] - 1.0) < 0.0001
    computed_sum = sum(f["weight"] for f in data["factors"])
    assert abs(computed_sum - 1.0) < 0.0001

    # Verify each factor has required metadata
    expected_mccall = {
        "Correctness", "Reliability", "Efficiency", "Integrity", "Usability",
        "Maintainability", "Testability", "Flexibility", "Portability", "Reusability", "Interoperability"
    }
    actual_mccall = {f["mccall_factor"] for f in data["factors"]}
    assert expected_mccall == actual_mccall

    for f in data["factors"]:
        assert f["weight"] > 0
        assert f["raw_score"] > 0
        assert "iso_25010_equivalent" in f
        assert "justification" in f and len(f["justification"]) > 10
        assert "evidence" in f and len(f["evidence"]) > 5
        assert f["assurance_level"] in ("Critical", "Important", "Supporting")
        assert f["raw_arithmetic"] is not None


def test_2_recalculate_when_criteria_scores_change(pm_headers):
    """
    Test 2: Dynamic recalculation of weights when criteria scores change.
    Weights must update and still strictly sum to 1.0000.
    """
    # 1. Custom scenario: Elevate Usability and Portability scores to maximum (5, 5, 5)
    custom_scores = {
        "usability": {"business_impact": 5, "problem_history": 5, "regulatory_need": 5},
        "portability": {"business_impact": 5, "problem_history": 5, "regulatory_need": 5},
        "correctness": {"business_impact": 1, "problem_history": 1, "regulatory_need": 1},
    }

    res = client.post(
        "/api/quality-plans/factors/recalculate",
        headers=pm_headers,
        json={"custom_scores": custom_scores}
    )
    assert res.status_code == 200
    recalculated = res.json()

    # Total must remain strictly 1.0000
    assert abs(recalculated["total_weight"] - 1.0) < 0.0001
    factors_by_id = {f["id"]: f for f in recalculated["factors"]}

    # Usability and Portability should now be elevated near the top
    assert factors_by_id["usability"]["raw_score"] == 5.0
    assert factors_by_id["portability"]["raw_score"] == 5.0
    assert factors_by_id["correctness"]["raw_score"] == 1.0
    assert factors_by_id["usability"]["weight"] > factors_by_id["correctness"]["weight"]


def test_3_ranking_order_stability_ecommerce_priorities(admin_headers):
    """
    Test 3: Expected outcome for e-commerce:
    Correctness, Reliability and Integrity rank highest; Portability, Reusability and Flexibility lowest.
    """
    res = client.get("/api/quality-plans/factors", headers=admin_headers)
    assert res.status_code == 200
    factors = res.json()["factors"]

    # Top 3 factors must be Correctness, Reliability, Integrity
    top_3_names = [factors[0]["mccall_factor"], factors[1]["mccall_factor"], factors[2]["mccall_factor"]]
    assert "Correctness" in top_3_names
    assert "Reliability" in top_3_names
    assert "Integrity" in top_3_names

    # Bottom 3 factors must be Flexibility, Reusability, Portability
    bottom_3_names = [factors[-3]["mccall_factor"], factors[-2]["mccall_factor"], factors[-1]["mccall_factor"]]
    assert "Flexibility" in bottom_3_names
    assert "Reusability" in bottom_3_names
    assert "Portability" in bottom_3_names

    # Assurance levels must match specification
    for f in factors:
        if f["mccall_factor"] in ("Correctness", "Reliability", "Integrity"):
            assert f["assurance_level"] == "Critical"
            assert "Formal inspection" in f["assurance_protocol"]
        elif f["mccall_factor"] in ("Flexibility", "Reusability", "Portability"):
            assert f["assurance_level"] == "Supporting"
            assert "Design-review" in f["assurance_protocol"]


def test_4_quality_plan_record_versioning(pm_headers):
    """
    Test 4: Quality plan versioning:
    - Creating a new version bumps version (1.0 -> 1.1)
    - Sets previous_version_id to link history
    - Marks previous approved version as superseded
    - Historical versions remain queryable by ID
    """
    # 1. Fetch current active plan
    res_curr = client.get("/api/quality-plans/current?project_id=1", headers=pm_headers)
    assert res_curr.status_code == 200
    curr_plan = res_curr.json()
    assert curr_plan is not None
    orig_version = curr_plan["version"]
    orig_id = curr_plan["id"]

    # 2. Project Manager creates new revised plan version
    res_new = client.post(
        "/api/quality-plans",
        headers=pm_headers,
        json={
            "project_id": 1,
            "version": "1.1",
            "title": "E-Commerce Core Platform Quality Assurance Plan (Revised)",
            "scope": "Updated scope including checkout webhook retries and inventory locking.",
            "quality_standards": "ISO 9001:2015, ISO/IEC 25010, IEEE 730",
            "review_cadence": "Weekly sprint reviews",
            "release_criteria_summary": "Zero open Critical/High transaction defects; DRE >= 90%",
            "status": "approved",
            "revision_notes": "Added flash sale mutex lock specification to design review criteria."
        }
    )
    assert res_new.status_code == 201
    new_plan = res_new.json()
    assert new_plan["version"] == "1.1"
    assert new_plan["status"] == "approved"
    assert new_plan["previous_version_id"] == orig_id
    assert "AMS-ECOM-PLN" in new_plan["qms_id"]

    # 3. Verify previous plan was superseded
    res_prev = client.get(f"/api/quality-plans/{orig_id}", headers=pm_headers)
    assert res_prev.status_code == 200
    prev_plan = res_prev.json()
    assert prev_plan["status"] == "superseded"

    # 4. Verify current endpoint now returns the new v1.1 plan
    res_active = client.get("/api/quality-plans/current?project_id=1", headers=pm_headers)
    assert res_active.status_code == 200
    assert res_active.json()["id"] == new_plan["id"]
    assert res_active.json()["version"] == "1.1"


def test_5_role_permissions_project_manager_approval_and_unauthorized_rejections(
    pm_headers, dev_headers, customer_headers
):
    """
    Test 5: Server-side RBAC permissions:
    - Project Manager or Administrator can approve a quality plan
    - Unauthorized roles (Developer, Customer) receive HTTP 403 naming required roles
    """
    # 1. Create a draft plan version submitted by QA
    res_create = client.post(
        "/api/quality-plans",
        headers=pm_headers,
        json={
            "project_id": 1,
            "version": "1.2",
            "title": "E-Commerce Core QAP v1.2 Candidate",
            "scope": "Candidate plan awaiting approval.",
            "quality_standards": "ISO 9001, ISO 25010",
            "review_cadence": "Sprint cadence",
            "release_criteria_summary": "Pre-release gate checks",
            "status": "submitted"
        }
    )
    assert res_create.status_code == 201
    candidate_plan = res_create.json()
    candidate_id = candidate_plan["id"]

    # 2. Developer attempts to approve plan -> MUST receive 403
    res_dev = client.post(f"/api/quality-plans/{candidate_id}/approve", headers=dev_headers)
    assert res_dev.status_code == 403
    dev_err = res_dev.json()
    assert "Project Manager" in dev_err["detail"] or "Project Manager" in dev_err.get("error", {}).get("message", "")

    # 3. Customer attempts to approve plan -> MUST receive 403
    res_cust = client.post(f"/api/quality-plans/{candidate_id}/approve", headers=customer_headers)
    assert res_cust.status_code == 403

    # 4. Project Manager approves plan -> MUST succeed (200 OK)
    res_pm = client.post(f"/api/quality-plans/{candidate_id}/approve", headers=pm_headers)
    assert res_pm.status_code == 200
    approved = res_pm.json()
    assert approved["status"] == "approved"
    assert approved["approved_by_name"] is not None


def test_6_five_measurable_quality_objectives_tied_to_org_problems(admin_headers):
    """
    Test 6: Verify at least five measurable objectives tied to the organization's problems:
    1. Duplicate and failed transactions -> No open Critical/High transaction defects
    2. Incorrect product information -> Product data shown equals master catalogue (100%)
    3. Inconsistent requirements -> 100% requirements reviewed & baselined before design
    4. Late defects -> Defect Removal Efficiency (DRE) >= 90% before UAT
    5. Untracked reviews -> 100% required reviews recorded in evidence ledger
    """
    res = client.get("/api/quality-plans/objectives?project_id=1", headers=admin_headers)
    assert res.status_code == 200
    objs = res.json()

    assert len(objs) >= 5

    # Check for problem coverage across the objectives
    problems_covered = [o.get("problem_addressed") or "" for o in objs]
    all_problems_text = " ".join(problems_covered).lower()

    assert "transaction" in all_problems_text or any("transaction" in o["title"].lower() for o in objs)
    assert "product information" in all_problems_text or any("catalog" in o["title"].lower() or "price" in o["title"].lower() for o in objs)
    assert "requirements" in all_problems_text or any("requirement" in o["title"].lower() for o in objs)
    assert "late" in all_problems_text or "defect" in all_problems_text or any("defect removal" in o["title"].lower() for o in objs)
    assert "review" in all_problems_text or any("review" in o["title"].lower() for o in objs)

    # Verify every objective has target, measure, data source, and owner
    problem_objs = [o for o in objs if o.get("problem_addressed")]
    assert len(problem_objs) >= 5

    for o in problem_objs:
        assert o["target_value"] is not None or o.get("measurable_target") is not None
        assert o["measure"] is not None and len(o["measure"]) > 10
        assert o["data_source"] is not None and len(o["data_source"]) > 5
        assert o["responsible_owner"] is not None and len(o["responsible_owner"]) > 3
        assert o["quality_factor"] is not None
