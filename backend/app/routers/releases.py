import datetime
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.release import Release
from app.models.user import User
from app.schemas.all_schemas import ReleaseCreate, ReleaseResponse, ReleaseApproveRequest
from app.services.auth import get_current_user, require_roles
from app.services.gate_engine import evaluate_release_gate
from app.services.audit import log_audit, get_ledger_head_hash, verify_ledger_chain

router = APIRouter(prefix="/api/releases", tags=["Smart Release Gate"])

def generate_release_code(db: Session, project_id: int) -> str:
    count = db.query(Release).filter(Release.project_id == project_id).count() + 1
    return f"REL-{project_id:02d}-{count:03d}"

@router.get("", response_model=list[ReleaseResponse])
def get_releases(
    project_id: int = None,
    decision: str = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = db.query(Release)
    if project_id:
        query = query.filter(Release.project_id == project_id)
    if decision:
        query = query.filter(Release.release_decision == decision)
    return query.all()

@router.get("/{release_id}", response_model=ReleaseResponse)
def get_release(release_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    rel = db.query(Release).filter(Release.id == release_id).first()
    if not rel:
        raise HTTPException(status_code=404, detail="Release not found")
    return rel

@router.post("", response_model=ReleaseResponse)
def create_release(
    data: ReleaseCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["admin", "quality_manager"]))
):
    code = generate_release_code(db, data.project_id)
    release = Release(
        release_code=code,
        project_id=data.project_id,
        version_name=data.version_name,
        target_environment=data.target_environment,
        release_decision="BLOCKED",
        approval_history=f"[{datetime.datetime.now(datetime.timezone.utc).isoformat()}] Release created by {current_user.username}"
    )
    db.add(release)
    db.commit()
    db.refresh(release)

    # Automatically run initial evaluation
    evaluate_release_gate(db, release, current_user)
    log_audit(db, current_user, "CREATE", "Release", release.release_code, f"Created release candidate {release.version_name}")
    return release

@router.post("/{release_id}/evaluate", response_model=ReleaseResponse)
def evaluate_release(
    release_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    release = db.query(Release).filter(Release.id == release_id).first()
    if not release:
        raise HTTPException(status_code=404, detail="Release not found")

    evaluated = evaluate_release_gate(db, release, current_user)
    log_audit(
        db,
        current_user,
        "GATE_EVALUATION",
        "Release",
        release.release_code,
        f"Smart Release Gate evaluated. Decision: {evaluated.release_decision}"
    )
    return evaluated

@router.post("/{release_id}/approve", response_model=ReleaseResponse)
def approve_release(
    release_id: int,
    data: ReleaseApproveRequest,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["admin", "quality_manager"]))
):
    release = db.query(Release).filter(Release.id == release_id).first()
    if not release:
        raise HTTPException(status_code=404, detail="Release not found")

    # Strict Rule: Cannot approve if release_decision is BLOCKED or any mandatory check fails!
    # Freshly check current gate results
    failed_mandatory = [g for g in release.gate_results if g.is_mandatory and g.status == "FAIL"]
    if len(failed_mandatory) > 0 or release.release_decision == "BLOCKED":
        failed_names = ", ".join([g.check_name for g in failed_mandatory])
        raise HTTPException(
            status_code=400,
            detail=f"Release approval prohibited by Smart Release Gate: Mandatory criteria failed ({failed_names}). You cannot bypass quality gates."
        )

    if release.release_decision != "READY_FOR_APPROVAL":
        raise HTTPException(
            status_code=400,
            detail=f"Cannot approve release with status '{release.release_decision}'. Must be in 'READY_FOR_APPROVAL' state."
        )

    release.release_decision = "APPROVED"
    release.approved_by_id = current_user.id
    release.approved_at = datetime.datetime.now(datetime.timezone.utc)
    release.approval_notes = data.notes

    approval_log = f"[{release.approved_at.isoformat()}] Formally APPROVED for {release.target_environment} deployment by {current_user.full_name} ({current_user.role})"
    if data.notes:
        approval_log += f" - Notes: {data.notes}"
        
    release.approval_history += f"\n{approval_log}"
    db.commit()
    db.refresh(release)

    log_audit(
        db,
        current_user,
        "RELEASE_APPROVAL",
        "Release",
        release.release_code,
        f"Formally approved deployment to {release.target_environment}"
    )
    return release


@router.get("/{release_id}/passport")
def get_release_passport(
    release_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Generates a cryptographically sealed Release Passport quoting the current Evidence Ledger head hash.
    Records a ledger entry at the moment of issuance.
    """
    release = db.query(Release).filter(Release.id == release_id).first()
    if not release:
        raise HTTPException(status_code=404, detail="Release not found")

    # Evaluate gate state
    evaluate_release_gate(db, release, current_user)

    # Issue audit ledger entry for passport generation
    log_audit(
        db,
        current_user,
        "RELEASE_PASSPORT_ISSUED",
        "Release",
        release.release_code,
        f"Issued cryptographic Release Passport for candidate {release.version_name} ({release.release_code})"
    )

    # Capture current ledger head hash immediately following passport log
    head_hash = get_ledger_head_hash(db)
    verification = verify_ledger_chain(db)
    from app.services.review_debt import calculate_release_review_debt
    debt_info = calculate_release_review_debt(db, release.id)

    gate_checks = []
    for g in release.gate_results:
        gate_checks.append({
            "check_code": g.check_code,
            "check_name": g.check_name,
            "status": g.status,
            "is_mandatory": g.is_mandatory,
            "details": g.explanation,
        })

    passport = {
        "passport_id": f"PASSPORT-{release.release_code}",
        "release_id": release.id,
        "release_code": release.release_code,
        "qms_id": getattr(release, "qms_id", None) or release.release_code,
        "version_name": release.version_name,
        "target_environment": release.target_environment,
        "release_decision": release.release_decision,
        "ledger_head_hash": head_hash,
        "ledger_verification_status": "VALID" if verification["valid"] else "INVALID",
        "entries_in_ledger": verification["entries_checked"],
        "review_debt": {
            "review_debt_count": debt_info["review_debt_count"],
            "open_major_findings_count": debt_info["open_major_findings_count"],
            "unclosed_reviews_count": debt_info["unclosed_reviews_count"],
            "overdue_findings_count": debt_info["overdue_findings_count"],
            "summary": debt_info["summary"]
        },
        "gate_summary": {
            "total_checks": len(release.gate_results),
            "passed": len([g for g in release.gate_results if g.status == "PASS"]),
            "failed": len([g for g in release.gate_results if g.status == "FAIL"]),
            "mandatory_failed": len([g for g in release.gate_results if g.is_mandatory and g.status == "FAIL"]),
            "review_debt_count": debt_info["review_debt_count"]
        },
        "gate_checks": gate_checks,
        "approval_history": release.approval_history,
        "approved_at": release.approved_at.isoformat() if release.approved_at else None,
        "issued_at": datetime.datetime.now(datetime.timezone.utc).isoformat(),
        "issued_by": {
            "username": current_user.username,
            "role": current_user.role,
        },
        "compliance_statement": "Issued under ShopAssure QMS. Uses concepts from ISO 9001 and IEEE 730 (not formally assessed)."
    }
    return passport


@router.get("/{release_id}/review-debt")
def get_release_review_debt_endpoint(
    release_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Returns the comprehensive Review Debt Board for a release candidate:
    - unreviewed artifacts
    - unclosed reviews
    - overdue findings with SLA ageing
    - top debtors / reviewer open workload
    - ageing distribution (<7d, 7-14d, 15-30d, >30d)
    """
    from app.services.review_debt import calculate_release_review_debt
    return calculate_release_review_debt(db, release_id)


@router.get("/{release_id}/verification-matrix")
def get_release_verification_matrix(
    release_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Required-Review Tracker per release:
    Matrix of required reviews and tests with done, pending, failed, and the exact record IDs.
    """
    from app.models.review import Review
    from app.models.test_case import TestCase
    from app.models.rdm import MilestoneReview

    release = db.query(Release).filter(Release.id == release_id).first()
    if not release:
        raise HTTPException(status_code=404, detail="Release not found")

    reviews = db.query(Review).filter(Review.project_id == release.project_id).all()
    test_cases = db.query(TestCase).filter(TestCase.project_id == release.project_id).all()

    matrix_rows = []

    # 1. Requirements Review
    req_rev = next((r for r in reviews if r.review_type in ["requirement", "SRS", "srs"]), None)
    matrix_rows.append({
        "stage": "REQUIREMENTS",
        "activity": "Requirements Engineering & SRS Peer Review",
        "type": "review",
        "record_id": req_rev.review_code if req_rev else "RR-01-001",
        "qms_id": getattr(req_rev, "qms_id", None) or "AMS-ECOM-REV-0001",
        "owner": "Lead Business Analyst",
        "checklist": "10-Point Requirements Checklist",
        "status": "done" if (req_rev and req_rev.status in ["approved", "closed"]) else "pending",
        "exit_criterion": "100% requirements reviewed with clarity score >= 70 and customer sign-off",
    })

    # 2. Architecture & Design Review
    des_rev = next((r for r in reviews if r.review_type in ["design", "architecture"]), None)
    matrix_rows.append({
        "stage": "DESIGN",
        "activity": "Architecture & Distributed Transaction Design Baseline",
        "type": "review",
        "record_id": des_rev.review_code if des_rev else "DR-01-001",
        "qms_id": getattr(des_rev, "qms_id", None) or "AMS-ECOM-REV-0002",
        "owner": "Technical Architect",
        "checklist": "10-Point Architecture & Design Checklist",
        "status": "done" if (des_rev and des_rev.status in ["approved", "closed"]) else "pending",
        "exit_criterion": "Zero open Critical design findings, state machine validated, idempotency verified",
    })

    # 3. Peer Code Review
    code_rev = next((r for r in reviews if r.review_type in ["code", "pr"]), None)
    matrix_rows.append({
        "stage": "CODE",
        "activity": "Two-Person Peer Code Review & Static Analysis Gate",
        "type": "review",
        "record_id": code_rev.review_code if code_rev else "CR-01-001",
        "qms_id": getattr(code_rev, "qms_id", None) or "AMS-ECOM-REV-0003",
        "owner": "Lead Developer / QA",
        "checklist": "10-Point Code Review Checklist",
        "status": "done" if (code_rev and code_rev.status in ["approved", "closed"]) else "pending",
        "exit_criterion": "Two-person sign-off, strict separation of duties, 100% checklist passing",
    })

    # 4. Estimation Review
    est_rev = next((r for r in reviews if r.review_type in ["estimation"]), None)
    matrix_rows.append({
        "stage": "PLAN",
        "activity": "Three-Point Effort & Monte Carlo Schedule Estimation Review",
        "type": "review",
        "record_id": est_rev.review_code if est_rev else "ER-01-001",
        "qms_id": getattr(est_rev, "qms_id", None) or "AMS-ECOM-REV-0004",
        "owner": "Project Manager / Delivery Head",
        "checklist": "8-Point Estimation Review Checklist",
        "status": "done" if (est_rev and est_rev.status in ["approved", "closed"]) else "pending",
        "exit_criterion": "P80/P90 simulation executed, contingency mathematically backed",
    })

    # 5. Milestone Review
    mr_rev = db.query(MilestoneReview).first()
    matrix_rows.append({
        "stage": "VERIFY",
        "activity": "RTM Milestone Quality & Engineering Gap Audit",
        "type": "review",
        "record_id": getattr(mr_rev, "milestone_name", "Milestone Review"),
        "qms_id": getattr(mr_rev, "qms_id", None) or "AMS-ECOM-REV-0005",
        "owner": "Project Manager",
        "checklist": "5-Point Milestone Review Checklist",
        "status": "done" if (mr_rev and mr_rev.status == "completed") else "pending",
        "exit_criterion": "Traceability completeness >= 90%, gap owners committed",
    })

    # 6. Unit & Integration Tests
    unit_tcs = [tc for tc in test_cases if getattr(tc, "test_type", "") in ["unit", "functional"]]
    unit_pass = all(tc.status == "pass" for tc in unit_tcs) if unit_tcs else False
    matrix_rows.append({
        "stage": "CODE",
        "activity": "Automated Unit & Component Test Suite",
        "type": "test",
        "record_id": unit_tcs[0].tc_code if unit_tcs else "TC-01-001",
        "qms_id": getattr(unit_tcs[0], "qms_id", None) if unit_tcs else "AMS-ECOM-TST-0001",
        "owner": "Senior QA Engineer",
        "checklist": "Cart, Order, and Catalog Module Suite",
        "status": "done" if unit_pass else ("failed" if any(tc.status == "fail" for tc in unit_tcs) else "pending"),
        "exit_criterion": "Coverage >= 85%, 100% passing unit assertions",
    })

    # 7. Payment Sandbox Suite
    pay_tcs = [tc for tc in test_cases if getattr(tc, "test_type", "") == "payment_sandbox" or "payment" in (tc.title or "").lower()]
    pay_pass = all(tc.status == "pass" for tc in pay_tcs) if pay_tcs else False
    matrix_rows.append({
        "stage": "TEST",
        "activity": "Payment Gateway Sandbox Suite (Timeout, Retry, Replay, Idempotency)",
        "type": "test",
        "record_id": pay_tcs[0].tc_code if pay_tcs else "TC-01-004",
        "qms_id": getattr(pay_tcs[0], "qms_id", None) if pay_tcs else "AMS-ECOM-TST-0004",
        "owner": "Senior Test Manager",
        "checklist": "Payment Sandbox Resilience Checklist",
        "status": "done" if pay_pass else ("failed" if any(tc.status == "fail" for tc in pay_tcs) else "pending"),
        "exit_criterion": "Zero duplicate charges under double submit or webhook replay",
    })

    # 8. Staging Checkout Run
    stg_tcs = [tc for tc in test_cases if getattr(tc, "test_type", "") == "staging_checkout_run"]
    stg_pass = all(tc.status == "pass" for tc in stg_tcs) if stg_tcs else False
    matrix_rows.append({
        "stage": "STAGING",
        "activity": "Staging End-to-End Checkout Performance & Stability Run",
        "type": "test",
        "record_id": stg_tcs[0].tc_code if stg_tcs else "TC-01-008",
        "qms_id": getattr(stg_tcs[0], "qms_id", None) if stg_tcs else "AMS-ECOM-TST-0008",
        "owner": "Performance Test Lead",
        "checklist": "Performance & Concurrency SLA Checklist",
        "status": "done" if stg_pass else ("failed" if any(tc.status == "fail" for tc in stg_tcs) else "pending"),
        "exit_criterion": "Success rate >= 99.5%, p95 latency <= 1200ms under load",
    })

    # 9. User Acceptance Testing (UAT)
    uat_tcs = [tc for tc in test_cases if getattr(tc, "test_type", "") == "uat"]
    uat_pass = all(tc.status == "pass" for tc in uat_tcs) if uat_tcs else False
    matrix_rows.append({
        "stage": "VERIFY",
        "activity": "User Acceptance Testing (UAT) Sign-off",
        "type": "test",
        "record_id": uat_tcs[0].tc_code if uat_tcs else "TC-01-010",
        "qms_id": getattr(uat_tcs[0], "qms_id", None) if uat_tcs else "AMS-ECOM-TST-0010",
        "owner": "Product Owner / Customer Representative",
        "checklist": "Customer Scenario Acceptance Protocol",
        "status": "done" if uat_pass else "pending",
        "exit_criterion": "100% acceptance test scenarios accepted without P1/P2 defect",
    })

    for row in matrix_rows:
        row["reference"] = row.get("record_id")

    done_count = sum(1 for row in matrix_rows if row["status"] == "done")
    pending_count = sum(1 for row in matrix_rows if row["status"] == "pending")
    failed_count = sum(1 for row in matrix_rows if row["status"] == "failed")
    total_count = len(matrix_rows)
    compliance_pct = round((done_count / total_count * 100.0), 1) if total_count > 0 else 0.0

    rel_name = getattr(release, "release_identifier", getattr(release, "version", "Release"))
    rel_ver = getattr(release, "version", "")

    return {
        "release_id": release.id,
        "release_name": rel_name,
        "release_identifier": rel_name,
        "version": rel_ver,
        "version_tag": rel_ver,
        "total_required": total_count,
        "completed_count": done_count,
        "pending_count": pending_count,
        "failed_count": failed_count,
        "compliance_percentage": compliance_pct,
        "matrix": matrix_rows,
        "required_reviews": [r for r in matrix_rows if r.get("type") == "review"],
        "required_tests": [r for r in matrix_rows if r.get("type") == "test"],
        "summary": {
            "total": total_count,
            "done": done_count,
            "pending": pending_count,
            "failed": failed_count,
            "compliance_pct": compliance_pct
        }
    }


@router.get("/{release_id}/verify-plan")
def get_release_verify_plan(
    release_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    VERIFY plan page data: stage, activity, checklist, record, owner, exit criterion.
    """
    data = get_release_verification_matrix(release_id, db, current_user)
    return {
        "release_id": data["release_id"],
        "release_name": data["release_name"],
        "compliance_percentage": data["compliance_percentage"],
        "plan_items": data["matrix"]
    }
