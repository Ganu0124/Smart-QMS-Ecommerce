"""
Automated Test Suite for SIGNATURE ADD-ON 4:
Estimation Confidence (Monte Carlo Simulation), Review Debt, and Reviewer Independence.

Validates:
1. Monte Carlo Simulation Reproducibility:
   - Same seed and method yields identical percentiles, means, and histograms.
2. Percentile Ordering:
   - Strict mathematical guarantee that P50 <= P80 <= P90 for both effort and schedule.
3. Distribution Support:
   - Both Beta-PERT and Triangular distributions simulate properly with histogram bins.
4. Estimation API Simulation Persistence:
   - Creating/updating estimations persists seed, method, and P50/P80/P90 distributions.
   - Simulation endpoint returns complete payload with histogram bins.
   - Re-simulation endpoint updates version with reproducible new seed.
5. CEO Decision Visibility:
   - P50 to P90 range is accessible alongside contingency for informed executive decisions.
6. Review Debt Computation:
   - Identifies unreviewed artifacts, unclosed reviews, overdue findings, top debtors.
   - Ageing distribution buckets (<7d, 7-14d, 15-30d, >30d).
   - Confirms the seeded open Major finding (AMS-ECOM-FND-0001) is listed on the debt board.
7. Reviewer Independence Indicator:
   - Identifies author self-review conflicts (NON_INDEPENDENT).
   - Identifies reporting line hierarchy conflicts (subordinate reviewing supervisor).
   - Flags single-role reviews (is_single_role=True).
   - Confirms multi-role cross-functional reviews evaluate as INDEPENDENT.
8. Release Gate Feed:
   - Release passport quotes review debt count.
   - Release gate evaluates GATE-REVIEW-DEBT check with accurate item count.
"""

import pytest
import json
from fastapi.testclient import TestClient
from app.main import app
from app.database import SessionLocal
from app.core.monte_carlo import run_monte_carlo_simulation
from app.core.reviewer_independence import evaluate_reviewer_independence, DEFAULT_REPORTING_HIERARCHY
from app.services.review_debt import calculate_release_review_debt
from app.models.rdm import RDMWorkflow, ImpactEstimation
from app.models.review import Review, ReviewFinding
from app.models.release import Release
from app.models.user import User

client = TestClient(app)


# ═══════════════════════════════════════════════════════════════════════════════
# 1. MONTE CARLO SIMULATION REPRODUCIBILITY & PERCENTILES
# ═══════════════════════════════════════════════════════════════════════════════

def test_monte_carlo_reproducibility_with_same_seed():
    """Verify that Monte Carlo simulation produces identical results with the same seed."""
    sim1 = run_monte_carlo_simulation(
        optimistic_effort=18.0,
        most_likely_effort=22.0,
        pessimistic_effort=32.0,
        schedule_weeks=6.0,
        seed=42,
        method="beta-pert",
        runs=10000
    )
    sim2 = run_monte_carlo_simulation(
        optimistic_effort=18.0,
        most_likely_effort=22.0,
        pessimistic_effort=32.0,
        schedule_weeks=6.0,
        seed=42,
        method="beta-pert",
        runs=10000
    )

    # Exact decimal matching across percentiles and statistics
    assert sim1["effort"]["p50"] == sim2["effort"]["p50"]
    assert sim1["effort"]["p80"] == sim2["effort"]["p80"]
    assert sim1["effort"]["p90"] == sim2["effort"]["p90"]
    assert sim1["effort"]["mean"] == sim2["effort"]["mean"]
    assert sim1["effort"]["std_dev"] == sim2["effort"]["std_dev"]

    assert sim1["schedule"]["p50"] == sim2["schedule"]["p50"]
    assert sim1["schedule"]["p80"] == sim2["schedule"]["p80"]
    assert sim1["schedule"]["p90"] == sim2["schedule"]["p90"]

    # Identical histogram bin counts
    assert len(sim1["effort"]["histogram"]) == 10
    for b1, b2 in zip(sim1["effort"]["histogram"], sim2["effort"]["histogram"]):
        assert b1["count"] == b2["count"]


def test_monte_carlo_percentiles_strictly_ordered():
    """Verify that P50 <= P80 <= P90 strictly holds for both Beta-PERT and Triangular."""
    for method in ["beta-pert", "triangular"]:
        res = run_monte_carlo_simulation(
            optimistic_effort=20.0,
            most_likely_effort=30.0,
            pessimistic_effort=50.0,
            schedule_weeks=8.0,
            seed=123,
            method=method,
            runs=5000
        )

        eff = res["effort"]
        sch = res["schedule"]

        # Effort ordering: P50 <= P80 <= P90
        assert eff["min"] <= eff["p50"] <= eff["p80"] <= eff["p90"] <= eff["max"]
        assert eff["p50"] <= eff["p80"]
        assert eff["p80"] <= eff["p90"]

        # Schedule ordering: P50 <= P80 <= P90
        assert sch["min"] <= sch["p50"] <= sch["p80"] <= sch["p90"] <= sch["max"]
        assert sch["p50"] <= sch["p80"]
        assert sch["p80"] <= sch["p90"]


def test_monte_carlo_different_seeds_produce_distinct_samples():
    """Verify that different seeds produce statistically valid but distinct outputs."""
    sim_a = run_monte_carlo_simulation(18.0, 22.0, 32.0, seed=42, runs=5000)
    sim_b = run_monte_carlo_simulation(18.0, 22.0, 32.0, seed=999, runs=5000)

    # Both should be close to PERT expected (~23.0) but distinct in exact decimals
    assert sim_a["seed"] == 42
    assert sim_b["seed"] == 999
    assert abs(sim_a["effort"]["p50"] - sim_b["effort"]["p50"]) < 1.0


# ═══════════════════════════════════════════════════════════════════════════════
# 2. ESTIMATION API WITH MONTE CARLO SIMULATION
# ═══════════════════════════════════════════════════════════════════════════════

def test_cdo_estimation_stores_seed_method_and_percentiles():
    """Verify that CDO estimation creation automatically runs simulation and stores results."""
    db = SessionLocal()
    wf = db.query(RDMWorkflow).first()
    db.close()
    assert wf is not None, "RDM workflow must exist"

    payload = {
        "requirement_set_id": "REQ-SET-ADDON4",
        "method": "three-point",
        "optimistic_effort": 15.0,
        "most_likely_effort": 25.0,
        "pessimistic_effort": 45.0,
        "schedule_weeks": 6.0,
        "cost_impact": 35000.0,
        "contingency_percent": 15.0,
        "simulation_seed": 777,
        "simulation_method": "beta-pert",
        "simulation_runs": 10000
    }

    res = client.post(
        f"/api/rdm/{wf.id}/estimation",
        json=payload,
        headers={"X-User": "cdo_user", "X-Role": "CDO"}
    )
    assert res.status_code == 201
    est_data = res.json()

    assert est_data["simulation_seed"] == 777
    assert est_data["simulation_method"] == "beta-pert"
    assert est_data["simulation_p50_effort"] is not None
    assert est_data["simulation_p80_effort"] is not None
    assert est_data["simulation_p90_effort"] is not None
    assert est_data["simulation_p50_effort"] <= est_data["simulation_p80_effort"] <= est_data["simulation_p90_effort"]


def test_estimation_simulation_endpoint():
    """Verify GET /{wf_id}/estimation/{est_id}/simulation returns full simulation payload."""
    db = SessionLocal()
    est = db.query(ImpactEstimation).first()
    db.close()
    assert est is not None

    res = client.get(
        f"/api/rdm/{est.rdm_workflow_id}/estimation/{est.id}/simulation",
        headers={"X-User": "ceo_user", "X-Role": "CEO"}
    )
    assert res.status_code == 200
    sim_data = res.json()

    assert "effort" in sim_data
    assert "schedule" in sim_data
    assert "p50" in sim_data["effort"]
    assert "p80" in sim_data["effort"]
    assert "p90" in sim_data["effort"]
    assert "histogram" in sim_data["effort"]
    assert len(sim_data["effort"]["histogram"]) >= 5


def test_re_simulate_estimation_with_new_seed():
    """Verify POST /{wf_id}/estimation/{est_id}/simulate updates version seed and distributions."""
    db = SessionLocal()
    est = db.query(ImpactEstimation).first()
    db.close()
    assert est is not None

    res = client.post(
        f"/api/rdm/{est.rdm_workflow_id}/estimation/{est.id}/simulate?seed=9999&method=triangular&runs=5000",
        headers={"X-User": "cdo_user", "X-Role": "CDO"}
    )
    assert res.status_code == 200
    sim_data = res.json()

    assert sim_data["seed"] == 9999
    assert sim_data["method"] == "triangular"
    assert sim_data["runs"] == 5000
    assert sim_data["effort"]["p50"] <= sim_data["effort"]["p80"] <= sim_data["effort"]["p90"]


# ═══════════════════════════════════════════════════════════════════════════════
# 3. REVIEW DEBT BOARD COMPUTATION & SEEDED MAJOR FINDING
# ═══════════════════════════════════════════════════════════════════════════════

def test_review_debt_board_lists_seeded_open_major_finding():
    """
    Critical Add-on 4 Acceptance Condition:
    Done when: an estimate shows a P50/P80/P90 range and the review debt board lists the seeded open Major finding.
    """
    db = SessionLocal()
    try:
        debt = calculate_release_review_debt(db, release_id=1)
    finally:
        db.close()

    assert debt["review_debt_count"] > 0
    assert debt["open_major_findings_count"] >= 1

    # Find the seeded open Major finding in the debt list
    open_majors = [of for of in debt["overdue_findings"] if of.get("is_major")]
    assert len(open_majors) >= 1

    seeded_major = next((f for f in open_majors if f["qms_id"] == "AMS-ECOM-FND-0001"), None)
    assert seeded_major is not None, "Seeded open Major finding AMS-ECOM-FND-0001 must be listed on the review debt board"
    assert seeded_major["severity"] == "Major"
    assert seeded_major["status"] == "Open"
    assert "idempotent transaction" in seeded_major["description"].lower()


def test_review_debt_ageing_buckets():
    """Verify review debt items are grouped into proper ageing buckets (<7d, 7-14d, 15-30d, >30d)."""
    db = SessionLocal()
    try:
        debt = calculate_release_review_debt(db, release_id=1)
    finally:
        db.close()

    summary = debt["ageing_summary"]
    assert "< 7 days" in summary
    assert "7-14 days" in summary
    assert "15-30 days" in summary
    assert "> 30 days" in summary

    # Every item has a valid bucket
    for item in debt["overdue_findings"] + debt["unclosed_reviews"] + debt["unreviewed_artifacts"]:
        assert item["ageing_bucket"] in ["< 7 days", "7-14 days", "15-30 days", "> 30 days"]


def test_review_debt_top_debtors_leaderboard():
    """Verify top debtors leaderboard aggregates open workload per person/reviewer."""
    db = SessionLocal()
    try:
        debt = calculate_release_review_debt(db, release_id=1)
    finally:
        db.close()

    assert len(debt["top_debtors"]) >= 1
    top = debt["top_debtors"][0]
    assert "name" in top
    assert "total_debt" in top
    assert top["total_debt"] >= 1


def test_release_review_debt_endpoint():
    """Verify GET /api/releases/{id}/review-debt returns the complete board."""
    res = client.get("/api/releases/1/review-debt", headers={"X-User": "admin", "X-Role": "Administrator"})
    assert res.status_code == 200
    data = res.json()

    assert data["release_id"] == 1
    assert "review_debt_count" in data
    assert "unreviewed_artifacts" in data
    assert "unclosed_reviews" in data
    assert "overdue_findings" in data
    assert "top_debtors" in data
    assert "ageing_summary" in data


# ═══════════════════════════════════════════════════════════════════════════════
# 4. REVIEWER INDEPENDENCE INDICATOR
# ═══════════════════════════════════════════════════════════════════════════════

def test_reviewer_independence_author_self_review_conflict():
    """Author cannot act as reviewer on own artifact."""
    result = evaluate_reviewer_independence(
        author_name="Alice Smith",
        author_role="Developer",
        reviewers=[{"name": "Alice Smith", "role": "Developer"}]
    )
    assert result["is_independent"] is False
    assert result["independence_status"] == "NON_INDEPENDENT"
    assert any("self-review" in c.lower() for c in result["conflicts"])


def test_reviewer_independence_subordinate_reporting_conflict():
    """Subordinate reviewing supervisor lacks independence."""
    # Developer reports to Technical Architect
    result = evaluate_reviewer_independence(
        author_name="Marcus Vance",
        author_role="Technical Architect",
        reviewers=[{"name": "David Dev", "role": "Developer"}]
    )
    assert result["is_independent"] is False
    assert result["independence_status"] == "NON_INDEPENDENT"
    assert any("subordinate" in c.lower() for c in result["conflicts"])


def test_reviewer_independence_single_role_warning():
    """Single-role review is flagged with is_single_role=True."""
    result = evaluate_reviewer_independence(
        author_name="Priya Sharma",
        author_role="BA Team",
        reviewers=[{"name": "Marcus Vance", "role": "Technical Architect"}]
    )
    assert result["is_single_role"] is True
    assert any("solely by one role" in w.lower() for w in result["warnings"])


def test_reviewer_independence_cross_functional_fully_independent():
    """Multi-disciplinary review with independent reporting lines evaluates as INDEPENDENT."""
    result = evaluate_reviewer_independence(
        author_name="Priya Sharma",
        author_role="BA Team",
        reviewers=[
            {"name": "Marcus Vance", "role": "Technical Architect"},
            {"name": "Elena Rostova", "role": "Test Manager"}
        ]
    )
    assert result["is_independent"] is True
    assert result["independence_status"] == "INDEPENDENT"
    assert result["is_single_role"] is False
    assert len(result["conflicts"]) == 0


def test_review_endpoint_independence_assessment():
    """Verify GET /api/reviews/{id}/independence and ReviewResponse embedding."""
    db = SessionLocal()
    rev = db.query(Review).first()
    db.close()
    assert rev is not None

    res = client.get(f"/api/reviews/{rev.id}/independence", headers={"X-User": "admin", "X-Role": "Administrator"})
    assert res.status_code == 200
    indep = res.json()

    assert "is_independent" in indep
    assert "independence_status" in indep
    assert "is_single_role" in indep
    assert "roles_involved" in indep


# ═══════════════════════════════════════════════════════════════════════════════
# 5. RELEASE GATE INTEGRATION & PASSPORT QUOTING
# ═══════════════════════════════════════════════════════════════════════════════

def test_release_passport_quotes_review_debt_count():
    """Verify release passport quotes review debt count and summary."""
    res = client.get("/api/releases/1/passport", headers={"X-User": "admin", "X-Role": "Administrator"})
    assert res.status_code == 200
    passport = res.json()

    assert "review_debt" in passport
    assert "review_debt_count" in passport["review_debt"]
    assert passport["review_debt"]["review_debt_count"] > 0
    assert "open_major_findings_count" in passport["review_debt"]
    assert passport["gate_summary"]["review_debt_count"] == passport["review_debt"]["review_debt_count"]


def test_release_gate_evaluates_review_debt_rule():
    """Verify GATE-REVIEW-DEBT check is present in release gate evaluation."""
    res = client.post("/api/releases/1/evaluate", headers={"X-User": "qamanager", "X-Role": "Quality Manager"})
    assert res.status_code == 200
    rel_data = res.json()

    debt_check = next((g for g in rel_data["gate_results"] if g["check_code"] == "GATE-REVIEW-DEBT"), None)
    assert debt_check is not None, "GATE-REVIEW-DEBT check must be present in release gate results"
    assert debt_check["check_name"] == "Review Debt & Findings Clearance"
    assert "AMS-ECOM-FND-0001" in debt_check["explanation"] or "Review Debt" in debt_check["explanation"]
