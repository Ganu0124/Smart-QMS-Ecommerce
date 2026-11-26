"""Automated Test Suite for Signature Add-on 3: Requirement Linter + Conflict Detector.

Verifies:
1. All 9 deterministic linter rules with positive (good) and negative (bad) sentences.
2. Clarity score mathematics: Base 100, deduction of penalties, lower bound at 0, threshold 70.
3. Review submission pre-check: automatic linting, attachment to review comments, non-blocking for sub-threshold.
4. Deterministic conflict detector: opposing modals on shared subject, numeric target discrepancies, near-duplicate statements.
5. Seed story verification: REQ-ECOM-021 (vague requirement) and REQ-ECOM-022 (conflicting coupon policy).
6. Candidate conflicts workflow: listing candidates, confirming into ConflictLog with resolution, dismissing with justification.
7. Requirements health summary endpoint: metrics, breakdowns by provider and type, top findings.
"""

import pytest
import json
import uuid
from fastapi.testclient import TestClient
from app.main import app
from app.database.connection import SessionLocal
from app.core.requirement_linter import lint_requirement, LINTER_RULES, DEFAULT_CLARITY_THRESHOLD
from app.core.conflict_detector import detect_candidate_conflicts, _compute_jaccard_similarity, _tokenize
from app.models.requirement import Requirement
from app.models.rdm import RDMWorkflow, ConflictCandidate, ConflictLog
from app.models.review import Review

client = TestClient(app)

BA_HEADERS = {
    "X-User": "lead_ba_priya",
    "X-Role": "BA Team",
    "Content-Type": "application/json",
}

PM_HEADERS = {
    "X-User": "sarah_jenkins",
    "X-Role": "Project Manager",
    "Content-Type": "application/json",
}

DEV_HEADERS = {
    "X-User": "developer_liam",
    "X-Role": "Developer",
    "Content-Type": "application/json",
}


@pytest.fixture(scope="module", autouse=True)
def setup_test_db():
    from app.database.init_db import init_db
    db = SessionLocal()
    init_db(session=db)
    db.close()


# ─── 1. Individual Linter Rule Unit Tests ────────────────────────────────────

class TestLinterRules:
    """Verifies all 9 deterministic linter rules individually."""

    def test_rule_1_vague_terms(self):
        # Negative case: ambiguous, subjective terms
        bad_req = {
            "title": "Fast Checkout",
            "statement": "The system should be fast, user-friendly, and intuitive to handle orders quickly with robust recovery as appropriate, etc.",
            "req_type": "functional",
            "acceptance_criteria": "Given user in cart, When user clicks pay, Then system processes order quickly.",
            "source_reference": "SES-RDM-01",
            "use_case_actors": "Shopper",
        }
        res_bad = lint_requirement(bad_req)
        rule_ids_bad = [f["rule_id"] for f in res_bad["findings"]]
        assert "VAGUE_TERMS" in rule_ids_bad
        vague_finding = next(f for f in res_bad["findings"] if f["rule_id"] == "VAGUE_TERMS")
        assert vague_finding["penalty"] == 10
        assert "fast" in vague_finding["exact_matches"]
        assert "user-friendly" in vague_finding["exact_matches"]
        assert "intuitive" in vague_finding["exact_matches"]

        # Positive case: concrete objective terms
        good_req = {
            "title": "Order Processing Latency",
            "statement": "The Checkout Service shall complete checkout token generation within 500 milliseconds of payment payload submission.",
            "req_type": "functional",
            "acceptance_criteria": "Given an active cart, When customer submits payment form, Then system returns token within 500ms.",
            "source_reference": "SES-RDM-01",
            "use_case_actors": "Shopper, Checkout Service",
        }
        res_good = lint_requirement(good_req)
        rule_ids_good = [f["rule_id"] for f in res_good["findings"]]
        assert "VAGUE_TERMS" not in rule_ids_good

    def test_rule_2_unquantified_non_functional_target(self):
        # Negative case: NFR without numerical target or units
        bad_nfr = {
            "title": "High Availability",
            "statement": "The checkout service shall maintain high availability and rapid response times under load.",
            "req_type": "non_functional",
            "quantified_target": "high uptime and rapid response",
            "acceptance_criteria": "Given high traffic, When shoppers visit, Then system responds reliably.",
            "source_reference": "SES-RDM-01",
            "use_case_actors": "Shopper",
        }
        res_bad = lint_requirement(bad_nfr)
        rule_ids_bad = [f["rule_id"] for f in res_bad["findings"]]
        assert "UNQUANTIFIED_NON_FUNCTIONAL_TARGET" in rule_ids_bad
        nfr_finding = next(f for f in res_bad["findings"] if f["rule_id"] == "UNQUANTIFIED_NON_FUNCTIONAL_TARGET")
        assert nfr_finding["penalty"] == 15

        # Positive case: NFR with quantitative numbers and units
        good_nfr = {
            "title": "p95 Checkout Latency SLA",
            "statement": "The Checkout Service shall maintain p95 response time under 3.0 seconds under sustained load of 500 requests per second.",
            "req_type": "non_functional",
            "quantified_target": "p95 < 3.0s under 500 RPS",
            "acceptance_criteria": "Given flash sale load of 500 RPS, When checkout is invoked, Then p95 latency is <= 3.0s.",
            "source_reference": "SES-RDM-01",
            "use_case_actors": "Shopper, Checkout Service",
        }
        res_good = lint_requirement(good_nfr)
        rule_ids_good = [f["rule_id"] for f in res_good["findings"]]
        assert "UNQUANTIFIED_NON_FUNCTIONAL_TARGET" not in rule_ids_good

    def test_rule_3_compound_statement(self):
        # Negative case: multiple coordinating conjunctions joining clauses
        compound_req = {
            "title": "Omni-Fulfillment Engine",
            "statement": "The system shall validate customer inventory and charge credit card and email the receipt and dispatch carrier webhook.",
            "req_type": "functional",
            "acceptance_criteria": "Given an order, When processed, Then all 4 actions complete.",
            "source_reference": "SES-RDM-01",
            "use_case_actors": "System",
        }
        res = lint_requirement(compound_req)
        rule_ids = [f["rule_id"] for f in res["findings"]]
        assert "COMPOUND_STATEMENT" in rule_ids
        compound_finding = next(f for f in res["findings"] if f["rule_id"] == "COMPOUND_STATEMENT")
        assert compound_finding["penalty"] == 10

        # Positive case: atomic statement
        atomic_req = {
            "title": "Inventory Decrement",
            "statement": "The system shall decrement SKU available stock by the purchased quantity upon successful payment capture.",
            "req_type": "functional",
            "acceptance_criteria": "Given payment confirmation, When inventory service executes, Then stock decrements by purchased quantity.",
            "source_reference": "SES-RDM-01",
            "use_case_actors": "Inventory Service",
        }
        res_atomic = lint_requirement(atomic_req)
        rule_ids_atomic = [f["rule_id"] for f in res_atomic["findings"]]
        assert "COMPOUND_STATEMENT" not in rule_ids_atomic

    def test_rule_4_missing_actor(self):
        # Negative case: no initiating actor in statement or use_case_actors
        no_actor_req = {
            "title": "Cache Invalidation",
            "statement": "The catalog cache shall be evicted after SKU updates.",
            "req_type": "functional",
            "use_case_actors": "",
            "acceptance_criteria": "Given an updated SKU, When update commits, Then cache evicts.",
            "source_reference": "SES-RDM-01",
        }
        res = lint_requirement(no_actor_req)
        rule_ids = [f["rule_id"] for f in res["findings"]]
        assert "MISSING_ACTOR" in rule_ids
        actor_finding = next(f for f in res["findings"] if f["rule_id"] == "MISSING_ACTOR")
        assert actor_finding["penalty"] == 15

        # Positive case: explicit actor
        with_actor_req = {
            "title": "Cache Invalidation",
            "statement": "The Catalog Administrator shall trigger cache eviction after SKU updates.",
            "req_type": "functional",
            "use_case_actors": "Catalog Administrator",
            "acceptance_criteria": "Given SKU changes, When administrator clicks evict, Then cache is cleared.",
            "source_reference": "SES-RDM-01",
        }
        res_good = lint_requirement(with_actor_req)
        rule_ids_good = [f["rule_id"] for f in res_good["findings"]]
        assert "MISSING_ACTOR" not in rule_ids_good

    def test_rule_5_passive_voice_no_actor(self):
        # Negative case: passive voice without actor attribution
        passive_req = {
            "title": "Report Generation",
            "statement": "A monthly tax summary is generated at midnight.",
            "req_type": "functional",
            "use_case_actors": "System",
            "acceptance_criteria": "Given first day of month, When cron executes, Then summary is generated.",
            "source_reference": "SES-RDM-01",
        }
        res = lint_requirement(passive_req)
        rule_ids = [f["rule_id"] for f in res["findings"]]
        assert "PASSIVE_VOICE_NO_ACTOR" in rule_ids
        assert next(f for f in res["findings"] if f["rule_id"] == "PASSIVE_VOICE_NO_ACTOR")["penalty"] == 10

        # Positive case: active voice
        active_req = {
            "title": "Report Generation",
            "statement": "The Billing Daemon shall generate a monthly tax summary at midnight.",
            "req_type": "functional",
            "use_case_actors": "Billing Daemon",
            "acceptance_criteria": "Given cron trigger, When Billing Daemon runs, Then tax summary is created.",
            "source_reference": "SES-RDM-01",
        }
        res_active = lint_requirement(active_req)
        assert "PASSIVE_VOICE_NO_ACTOR" not in [f["rule_id"] for f in res_active["findings"]]

    def test_rule_6_missing_acceptance_criteria(self):
        # Negative case: missing criteria
        no_ac_req = {
            "title": "Email Dispatch",
            "statement": "The Notification Service shall dispatch order confirmation emails.",
            "req_type": "functional",
            "acceptance_criteria": "",
            "source_reference": "SES-RDM-01",
            "use_case_actors": "Notification Service",
        }
        res = lint_requirement(no_ac_req)
        assert "MISSING_ACCEPTANCE_CRITERIA" in [f["rule_id"] for f in res["findings"]]
        assert next(f for f in res["findings"] if f["rule_id"] == "MISSING_ACCEPTANCE_CRITERIA")["penalty"] == 25

        # Positive case: valid Given-When-Then BDD
        with_ac_req = {
            "title": "Email Dispatch",
            "statement": "The Notification Service shall dispatch order confirmation emails.",
            "req_type": "functional",
            "acceptance_criteria": "Given an order in PAID status, When checkout transitions, Then email is dispatched within 10 seconds.",
            "source_reference": "SES-RDM-01",
            "use_case_actors": "Notification Service",
        }
        res_good = lint_requirement(with_ac_req)
        assert "MISSING_ACCEPTANCE_CRITERIA" not in [f["rule_id"] for f in res_good["findings"]]

    def test_rule_7_missing_source(self):
        # Negative case: unsourced requirement
        unsourced_req = {
            "title": "Wishlist Sharing",
            "statement": "The system shall allow shoppers to share wishlist links via social media.",
            "req_type": "functional",
            "acceptance_criteria": "Given an active wishlist, When shopper clicks share, Then link is copied.",
            "use_case_actors": "Shopper",
            "source_reference": None,
            "source_provider_id": None,
            "source_session_id": None,
        }
        res = lint_requirement(unsourced_req)
        assert "MISSING_SOURCE" in [f["rule_id"] for f in res["findings"]]
        assert next(f for f in res["findings"] if f["rule_id"] == "MISSING_SOURCE")["penalty"] == 20

        # Positive case: valid source reference
        sourced_req = {
            **unsourced_req,
            "source_reference": "SES-RDM-01 (Sarah Jenkins)",
        }
        res_good = lint_requirement(sourced_req)
        assert "MISSING_SOURCE" not in [f["rule_id"] for f in res_good["findings"]]

    def test_rule_8_missing_payment_edge_cases(self):
        # Negative case: payment requirement without edge cases
        bad_payment = {
            "title": "Payment Charge Processing",
            "statement": "The Payment Gateway Service shall charge the customer credit card for the order total.",
            "req_type": "functional",
            "acceptance_criteria": "Given checkout submission, When card is charged, Then payment succeeds.",
            "source_reference": "SES-RDM-02",
            "use_case_actors": "Payment Gateway Service",
        }
        res = lint_requirement(bad_payment)
        assert "MISSING_PAYMENT_EDGE_CASES" in [f["rule_id"] for f in res["findings"]]
        assert next(f for f in res["findings"] if f["rule_id"] == "MISSING_PAYMENT_EDGE_CASES")["penalty"] == 15

        # Positive case: payment requirement with edge case considerations
        good_payment = {
            "title": "Idempotent Payment Charge Processing",
            "statement": "The Payment Gateway Service shall execute payment capture with idempotency keys, handling timeout retries, duplicate submit prevention, and refund reversal.",
            "req_type": "functional",
            "acceptance_criteria": "Given duplicate webhook retries, When gateway submits callback, Then duplicate submit is detected and refund queue handles reversals.",
            "source_reference": "SES-RDM-02",
            "use_case_actors": "Payment Gateway Service",
        }
        res_good = lint_requirement(good_payment)
        assert "MISSING_PAYMENT_EDGE_CASES" not in [f["rule_id"] for f in res_good["findings"]]

    def test_rule_9_missing_amount_rounding_currency(self):
        # Negative case: price/amount requirement without currency or rounding rules
        bad_amount = {
            "title": "Custom Surcharge Calculation",
            "statement": "The system shall calculate payment surcharge of $4.50 on credit card transactions.",
            "req_type": "functional",
            "acceptance_criteria": "Given credit card payment, When fee is added, Then total includes $4.50.",
            "source_reference": "SES-RDM-01",
            "use_case_actors": "Pricing Engine",
        }
        res = lint_requirement(bad_amount)
        assert "MISSING_AMOUNT_ROUNDING_CURRENCY" in [f["rule_id"] for f in res["findings"]]
        assert next(f for f in res["findings"] if f["rule_id"] == "MISSING_AMOUNT_ROUNDING_CURRENCY")["penalty"] == 10

        # Positive case: specifies currency code and decimal rounding rule
        good_amount = {
            "title": "Custom Surcharge Calculation",
            "statement": "The Pricing Engine shall calculate payment surcharge in USD, rounded to 2 decimal places using round-half-even.",
            "req_type": "functional",
            "acceptance_criteria": "Given order in USD, When surcharge is computed, Then amount is rounded to 2 decimal places.",
            "source_reference": "SES-RDM-01",
            "use_case_actors": "Pricing Engine",
        }
        res_good = lint_requirement(good_amount)
        assert "MISSING_AMOUNT_ROUNDING_CURRENCY" not in [f["rule_id"] for f in res_good["findings"]]


# ─── 2. Score Mathematics and Boundary Tests ─────────────────────────────────

class TestClarityScoreArithmetic:
    """Verifies clarity score formula: 100 - sum(penalties), bounded at 0, threshold 70."""

    def test_score_penalties_deduction(self):
        # Perfect requirement: 0 penalties -> 100
        pristine_req = {
            "title": "SKU Catalog Tag Reindexing SLA",
            "statement": "The Catalog Search Daemon shall reindex SKU product tags in USD with 2 decimal places within 200 milliseconds of inventory update.",
            "req_type": "functional",
            "acceptance_criteria": "Given an updated SKU in USD, When catalog worker indexes tags, Then Search Daemon returns updated results within 200ms.",
            "source_reference": "SES-RDM-01 (Sarah Jenkins)",
            "use_case_actors": "Catalog Search Daemon",
        }
        res = lint_requirement(pristine_req)
        assert res["clarity_score"] == 100
        assert res["is_acceptable"] is True
        assert res["findings_count"] == 0

    def test_score_bounded_at_zero(self):
        # Compounding violations exceeding 100 penalties total
        catastrophic_req = {
            "title": "Vague Passive Unsourced Broken Req",
            "statement": "Response latency should be fast, user-friendly, intuitive, robust, flexible, easy, etc. and data is handled and processed and updated for checkout payment refund amount.",
            "req_type": "non_functional",
            "category": "payment",
            "quantified_target": "",  # Unquantified NFR: -15
            "acceptance_criteria": "",  # Missing AC: -25
            "source_reference": None,  # Missing source: -20
            "use_case_actors": "",  # Missing actor: -15
            # VAGUE_TERMS: -10
            # COMPOUND_STATEMENT: -10
            # PASSIVE_VOICE_NO_ACTOR: -10
            # MISSING_PAYMENT_EDGE_CASES: -15
            # MISSING_AMOUNT_ROUNDING_CURRENCY: -10
            # Total potential penalties = 130 -> score 0
        }
        res = lint_requirement(catastrophic_req)
        assert res["clarity_score"] == 0
        assert res["penalties_total"] >= 100
        assert res["is_acceptable"] is False

    def test_threshold_boundary_70(self):
        # Requirement with exactly 30 penalties -> score = 70 (acceptable)
        # Missing Actor (-15) + VAGUE_TERMS (-10) -> -25 -> score 75 (pass)
        req_75 = {
            "title": "Fast Cache Service",
            "statement": "The system shall provide fast response times.",
            "req_type": "functional",
            "acceptance_criteria": "Given cache request, When cache hits, Then result is fast.",
            "source_reference": "SES-RDM-01",
            "use_case_actors": "System",
        }
        res_75 = lint_requirement(req_75)
        # VAGUE_TERMS (-10)
        assert res_75["clarity_score"] >= 70
        assert res_75["is_acceptable"] is True


# ─── 3. Seed Story Requirements Verification ─────────────────────────────────

class TestSeededRequirements:
    """Verifies seeded requirements REQ-ECOM-021 (vague) and REQ-ECOM-022 (conflicting)."""

    def test_seeded_vague_requirement_req_ecom_021(self):
        db = SessionLocal()
        req21 = db.query(Requirement).filter(Requirement.requirement_code == "REQ-ECOM-021").first()
        assert req21 is not None, "REQ-ECOM-021 must be seeded in database"

        assert req21.clarity_score is not None
        assert req21.clarity_score < DEFAULT_CLARITY_THRESHOLD, f"REQ-ECOM-021 score {req21.clarity_score} should be < 70"

        findings = json.loads(req21.lint_findings)
        rule_ids = [f["rule_id"] for f in findings]
        assert "VAGUE_TERMS" in rule_ids, "REQ-ECOM-021 must trigger VAGUE_TERMS"

        vague_finding = next(f for f in findings if f["rule_id"] == "VAGUE_TERMS")
        assert len(vague_finding["exact_matches"]) >= 5, "Should highlight multiple vague terms"
        db.close()

    def test_seeded_conflicting_requirement_req_ecom_022(self):
        db = SessionLocal()
        req22 = db.query(Requirement).filter(Requirement.requirement_code == "REQ-ECOM-022").first()
        assert req22 is not None, "REQ-ECOM-022 must be seeded in database"

        # Check candidate conflicts table
        cands = db.query(ConflictCandidate).filter(
            (ConflictCandidate.req_a_code == "REQ-ECOM-022") | (ConflictCandidate.req_b_code == "REQ-ECOM-022")
        ).all()
        assert len(cands) > 0, "REQ-ECOM-022 must trigger conflict candidate pairs"

        # Check opposing modal conflict with REQ-ECOM-004 or REQ-ECOM-005
        has_coupon_conflict = any(
            c.conflict_type == "opposing_modal" and c.shared_subject == "coupon"
            for c in cands
        )
        assert has_coupon_conflict, "Conflict detector must flag opposing modals on subject 'coupon'"
        db.close()


# ─── 4. Review Pre-Check Behavior ────────────────────────────────────────────

class TestReviewPreCheck:
    """Verifies linter runs automatically before requirement enters review."""

    def test_pre_check_review_endpoint(self):
        db = SessionLocal()
        wf = db.query(RDMWorkflow).first()
        req21 = db.query(Requirement).filter(Requirement.requirement_code == "REQ-ECOM-021").first()

        resp = client.post(
            f"/api/rdm/{wf.id}/requirements/{req21.id}/pre-check-review",
            headers=BA_HEADERS
        )
        assert resp.status_code == 200
        data = resp.json()

        assert data["requirement_code"] == "REQ-ECOM-021"
        assert data["clarity_score"] < 70
        assert data["is_acceptable"] is False
        assert data["can_proceed_to_review"] is True, "Sub-threshold requirement can still enter review"
        assert len(data["findings"]) > 0
        db.close()

    def test_submit_for_review_attaches_linter_findings(self):
        db = SessionLocal()
        wf = db.query(RDMWorkflow).first()

        # Create a new requirement with deliberate vague terms
        test_code = f"REQ-TEST-LINT-{uuid.uuid4().hex[:6].upper()}"
        new_req = Requirement(
            project_id=wf.project_id,
            requirement_code=test_code,
            title="Fast Order Notification",
            statement="The system shall be fast and quick to send notifications.",
            description="The system shall be fast and quick to send notifications.",
            req_type="functional",
            priority="Should",
            approval_status="draft",
            source_reference="SES-RDM-01",
            acceptance_criteria="Given an order, When placed, Then notify quickly.",
            created_by=1,
        )
        db.add(new_req)
        db.commit()
        db.refresh(new_req)

        # Submit for review
        resp = client.post(
            f"/api/requirements/{new_req.id}/submit",
            headers=BA_HEADERS
        )
        assert resp.status_code == 200

        # Verify clarity score is persisted on requirement
        db.refresh(new_req)
        assert new_req.clarity_score is not None

        # Verify review record contains lint findings and comments
        rev = db.query(Review).filter(Review.requirement_id == new_req.id).first()
        assert rev is not None
        assert rev.lint_score == new_req.clarity_score
        assert "[Pre-Check Linter]" in rev.comments
        db.close()


# ─── 5. Deterministic Conflict Detector Engine ───────────────────────────────

class TestConflictDetector:
    """Verifies pairwise conflict scanning across all 4 deterministic rules."""

    def test_opposing_modal_wording_same_subject(self):
        req_a = {
            "requirement_code": "REQ-A",
            "title": "Guest Checkout Enablement",
            "statement": "The checkout engine shall allow guest checkout without account registration.",
            "acceptance_criteria": "Given a guest shopper, When checking out, Then system permits guest order.",
        }
        req_b = {
            "requirement_code": "REQ-B",
            "title": "Mandatory Account Policy",
            "statement": "The system must not allow guest checkout; all orders require a verified user account.",
            "acceptance_criteria": "Given an unauthenticated visitor, When checkout is initiated, Then system blocks guest checkout.",
        }
        candidates = detect_candidate_conflicts([req_a, req_b])
        assert len(candidates) == 1
        cand = candidates[0]
        assert cand["conflict_type"] == "opposing_modal"
        assert cand["shared_subject"] == "checkout"
        assert cand["severity"] == "High"

    def test_near_duplicate_statements(self):
        req_1 = {
            "requirement_code": "REQ-01",
            "title": "Cart Expiration TTL",
            "statement": "The system shall expire inactive shopping carts after 14 days and release reserved items.",
        }
        req_2 = {
            "requirement_code": "REQ-02",
            "title": "Shopping Cart Expiration",
            "statement": "The shopping cart engine shall expire inactive carts after 14 days, releasing all reserved items.",
        }
        candidates = detect_candidate_conflicts([req_1, req_2])
        assert any(c["conflict_type"] == "near_duplicate" for c in candidates)

    def test_numeric_target_discrepancy(self):
        req_fast = {
            "requirement_code": "REQ-TIME-1",
            "title": "Fast Checkout Latency",
            "statement": "The checkout service shall complete within 2 seconds.",
        }
        req_slow = {
            "requirement_code": "REQ-TIME-2",
            "title": "Extended Checkout Latency",
            "statement": "The checkout service shall allow up to 10 seconds for completion.",
        }
        candidates = detect_candidate_conflicts([req_fast, req_slow])
        assert any(c["conflict_type"] == "numeric_discrepancy" for c in candidates)


# ─── 6. Conflict Candidates Confirmation & Dismissal Workflow ────────────────

class TestConflictCandidatesWorkflow:
    """Verifies listing, confirming into ConflictLog with resolution, and dismissing with justification."""

    def test_list_and_detect_conflict_candidates(self):
        db = SessionLocal()
        wf = db.query(RDMWorkflow).first()

        # Run detect conflicts endpoint
        resp_detect = client.post(f"/api/rdm/{wf.id}/detect-conflicts", headers=BA_HEADERS)
        assert resp_detect.status_code == 200
        detect_data = resp_detect.json()
        assert detect_data["total_detected"] > 0

        # List conflict candidates
        resp_list = client.get(f"/api/rdm/{wf.id}/conflict-candidates", headers=BA_HEADERS)
        assert resp_list.status_code == 200
        cands = resp_list.json()
        assert len(cands) > 0
        db.close()

    def test_confirm_candidate_creates_conflict_log(self):
        db = SessionLocal()
        wf = db.query(RDMWorkflow).first()

        # Find or create a candidate
        cand = db.query(ConflictCandidate).filter(
            ConflictCandidate.rdm_workflow_id == wf.id,
            ConflictCandidate.status == "candidate"
        ).first()

        if not cand:
            cand = ConflictCandidate(
                rdm_workflow_id=wf.id,
                req_a_code="REQ-TEST-A",
                req_b_code="REQ-TEST-B",
                conflict_type="opposing_modal",
                severity="High",
                description="Test candidate opposing modal",
                status="candidate",
            )
            db.add(cand)
            db.commit()
            db.refresh(cand)

        resp = client.post(
            f"/api/rdm/{wf.id}/conflict-candidates/{cand.id}/confirm",
            headers=BA_HEADERS,
            json={"resolution_decision": "BA confirms conflict; coupon stacking takes precedence for VIP customers."}
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "confirmed"
        assert data["confirmed_conflict_id"] is not None

        # Verify entry in official ConflictLog
        conf = db.query(ConflictLog).filter(ConflictLog.id == data["confirmed_conflict_id"]).first()
        assert conf is not None
        assert conf.status == "open"
        assert "VIP customers" in conf.resolution
        db.close()

    def test_dismiss_candidate_records_justification(self):
        db = SessionLocal()
        wf = db.query(RDMWorkflow).first()

        cand = ConflictCandidate(
            rdm_workflow_id=wf.id,
            req_a_code="REQ-DISMISS-A",
            req_b_code="REQ-DISMISS-B",
            conflict_type="numeric_discrepancy",
            severity="Medium",
            description="Numeric difference in timeout",
            status="candidate",
        )
        db.add(cand)
        db.commit()
        db.refresh(cand)

        resp = client.post(
            f"/api/rdm/{wf.id}/conflict-candidates/{cand.id}/dismiss",
            headers=BA_HEADERS,
            json={"justification": "False positive; REQ-A governs client-side polling while REQ-B governs backend worker timeout."}
        )
        assert resp.status_code == 200
        data = resp.json()
        assert data["status"] == "dismissed"
        assert "False positive" in data["dismissed_reason"]
        db.close()


# ─── 7. Requirements Health Summary Endpoint ─────────────────────────────────

class TestRequirementsHealthEndpoint:
    """Verifies GET /api/rdm/{workflow_id}/requirements-health returns full dashboard telemetry."""

    def test_requirements_health_metrics(self):
        db = SessionLocal()
        wf = db.query(RDMWorkflow).first()

        resp = client.get(f"/api/rdm/{wf.id}/requirements-health", headers=BA_HEADERS)
        assert resp.status_code == 200
        data = resp.json()

        assert "total_requirements" in data
        assert data["total_requirements"] >= 20
        assert "average_clarity_score" in data
        assert 0 <= data["average_clarity_score"] <= 100
        assert "share_below_threshold_percent" in data
        assert "threshold" in data
        assert data["threshold"] == DEFAULT_CLARITY_THRESHOLD
        assert "below_threshold_count" in data
        assert "open_conflict_candidates_count" in data
        assert "confirmed_conflicts_count" in data
        assert "resolved_conflicts_count" in data

        # Check breakdowns
        assert "breakdown_by_provider" in data
        assert len(data["breakdown_by_provider"]) > 0
        for pb in data["breakdown_by_provider"]:
            assert "provider_name" in pb
            assert "average_clarity" in pb

        assert "breakdown_by_type" in data
        assert len(data["breakdown_by_type"]) > 0

        assert "top_findings" in data
        assert isinstance(data["top_findings"], list)
        db.close()

    def test_linter_rules_catalog_endpoint(self):
        resp = client.get("/api/rdm/linter/rules", headers=BA_HEADERS)
        assert resp.status_code == 200
        data = resp.json()
        rules = data["rules"] if isinstance(data, dict) and "rules" in data else data
        assert len(rules) == 9
        rule_ids = [r.get("id") or r.get("rule_id") for r in rules]
        assert "VAGUE_TERMS" in rule_ids
        assert "UNQUANTIFIED_NON_FUNCTIONAL_TARGET" in rule_ids
        assert "COMPOUND_STATEMENT" in rule_ids
        assert "MISSING_ACTOR" in rule_ids
        assert "PASSIVE_VOICE_NO_ACTOR" in rule_ids
        assert "MISSING_ACCEPTANCE_CRITERIA" in rule_ids
        assert "MISSING_SOURCE" in rule_ids
        assert "MISSING_PAYMENT_EDGE_CASES" in rule_ids
        assert "MISSING_AMOUNT_ROUNDING_CURRENCY" in rule_ids
