import json
from datetime import datetime, timezone
from typing import List, Optional, Dict
from fastapi import APIRouter, Depends, HTTPException, Query, Request, status
from sqlalchemy.orm import Session
from app.database.connection import get_db
from app.models.review import Review, ReviewChecklistItem, ReviewFinding
from app.models.task import DevTask
from app.models.requirement import Requirement
from app.models.defect import Defect
from app.models.user import User
from app.schemas.all_schemas import (
    ReviewCreate, ReviewUpdate, ReviewResponse, ChecklistItemUpdate, ChecklistItemResponse,
    ReviewFindingCreate, ReviewFindingUpdate, ReviewFindingVerify, ReviewFindingResponse,
    ReviewProcedureMetricsResponse
)
from app.core.dependencies import get_current_user, require_roles
from app.core.id_generation import generate_qms_id
from app.services.audit import log_audit

router = APIRouter(prefix="/api/reviews", tags=["Design & Code Reviews"])

def utc_now():
    return datetime.now(timezone.utc)

# 1. 10-Point Requirements Review Checklist
DEFAULT_REQUIREMENT_CHECKLIST = [
    ("clarity", "Clarity and Unambiguity", "The requirement is stated clearly without ambiguity or contradictory terminology.", True),
    ("completeness", "Requirement Completeness", "All functional flows, boundary values, and system states are specified completely.", True),
    ("testability", "Measurable Acceptance Criteria", "Acceptance criteria are testable, measurable, and provable through automated testing.", True),
    ("consistency", "Cross-Requirement Consistency", "The requirement is fully consistent with existing system policies, rules, and architecture.", True),
    ("security", "Security and Privacy Implications", "Security implications, PCI-DSS compliance, and privacy constraints are addressed.", True),
    ("error_handling", "Error Handling & Recovery Conditions", "Failure modes, edge cases, timeouts, and recovery procedures are clearly specified.", True),
    ("dependencies", "Documented Dependencies", "External service and internal module dependencies are documented and verified.", True),
    ("feasibility", "Technical Feasibility", "The requirement is achievable within target technology stack, SLAs, and performance envelopes.", True),
    ("identifier", "Unique Identifier Enforcement", "Requirement has a unique code, proper classification, and versioning controls.", True),
    ("traceability", "Traceability to Planned Tests", "Requirement directly maps to planned test scenarios and verification cases.", True),
]

# 2. 10-Point Architecture & Design Review Checklist (Strict E-commerce Baseline Standards)
DEFAULT_DESIGN_CHECKLIST = [
    ("architecture", "Traceability & Component Architecture", "Traceability to baselined requirements, microservice boundaries, interface contracts, and event contracts.", True),
    ("database", "Order & Payment State Machine (Prevents TXN-STATE)", "Strict formal state transition definitions and lifecycle validation ensuring orders cannot be shipped while payment is pending.", True),
    ("transaction", "Atomic Payment-and-Order Handling (Prevents TXN-FAIL)", "Atomic multi-step transaction boundaries, compensation actions, audit trail for money movement, and daily payment-to-order reconciliation.", True),
    ("payment_idempotency", "Idempotency & Duplicate Payment Prevention (Prevents TXN-DUP)", "Unique transaction idempotency keys, atomic webhook ingestion, and distributed locks preventing duplicate charge submission.", True),
    ("inventory", "Inventory Reservation & Cart Concurrency (Prevents TXN-INV)", "Row-level locking and concurrency control during stock reservation to prevent overselling and cart state loss.", True),
    ("interface_contracts", "Interface Contracts & API Schemas", "Strict OpenAPI schema contracts, versioned payloads, and backward compatibility for all external integration boundaries.", True),
    ("security", "Threat Model & Security Controls", "Threat model analysis, PCI-DSS compliance, tokenized payment credentials, zero plaintext secrets, and role-based access control.", True),
    ("performance", "Performance Budget & Latency SLAs", "Performance budget with staging checkout latency SLA (p95 <= 1200ms), database query indexing, and connection pooling.", True),
    ("audit_trail", "Audit Trail for Money Movement", "Immutable tamper-proof cryptographic audit trail recording all financial transactions, refunds, cancellations, and state mutations.", True),
    ("maintainability", "Test Hooks & Observability Interfaces", "Dedicated test hooks, payment sandbox simulation modes (timeout, retry, duplicate submit, webhook replay), and distributed tracing.", True),
]

# 3. 10-Point Code Review Checklist
DEFAULT_CODE_CHECKLIST = [
    ("correctness", "Correctness of Implementation", "Implementation accurately fulfills requirement logic, specifications, and business rules.", True),
    ("consistency", "Consistency with Approved Requirements", "Code strictly adheres to the approved requirement scope without extraneous modifications.", True),
    ("error_handling", "Defensive Error Handling", "Exceptions are caught cleanly, logged contextually, and fail safely without crashing.", True),
    ("security", "Security & Authorization Controls", "Authentication and role checks are validated on backend endpoints; no hardcoded secrets.", True),
    ("transaction", "Transaction & Data Integrity", "Database transactions commit atomically; row locks and constraint checks prevent race conditions.", True),
    ("duplicate_prevention", "Duplicate Operation Prevention", "Idempotency keys and distributed locking prevent duplicate submissions and processing.", True),
    ("readability", "Readability & Maintainability", "Clean code structure, meaningful variable naming, and adherence to clean architecture principles.", True),
    ("test_coverage", "Automated Test Coverage", "Unit and integration tests cover happy paths, boundary conditions, and failure scenarios.", True),
    ("logging", "Logging & Exception Handling", "Audit and diagnostic logs record structured event details without leaking sensitive PII.", True),
    ("regression", "Regression Risk & Backward Compatibility", "No breaking changes to existing database schemas or API contracts.", True),
]

# 4. 8-Point Estimation Review Checklist
DEFAULT_ESTIMATION_CHECKLIST = [
    ("scope_coverage", "Scope Coverage", "Estimation accounts for all approved functional and non-functional requirements.", True),
    ("methodology", "Method Applicability", "Chosen estimation method (analogy, expert judgment, three-point, WBS) is appropriate.", True),
    ("activity_decomposition", "Activity Decomposition", "Effort is broken down across requirements, design, dev, test, review, management.", True),
    ("three_point_validity", "Three-Point Validity", "Optimistic, most likely, and pessimistic bounds reflect historical data and realistic variance.", True),
    ("contingency", "Contingency & Reserve", "Contingency buffer is mathematically derived and commensurate with technical risk.", True),
    ("resources", "Resource Availability", "Key engineering, QA, and architecture personnel are available and committed without conflict.", True),
    ("commitments", "Commitment & Dependency Impact", "Critical path and external commitments do not produce unmitigated schedule conflicts.", True),
    ("deliverables", "Milestone Alignment", "Estimation milestones align with organizational release cadence and customer deliverables.", True),
]

# 5. 5-Point Milestone Review Checklist
DEFAULT_MILESTONE_CHECKLIST = [
    ("deliverables", "Deliverables Complete", "All scheduled milestone deliverables have been completed, reviewed, and signed off.", True),
    ("traceability", "RTM Completeness", "Forward and backward traceability chains are 100% complete without orphan components.", True),
    ("gates", "Quality Gates Satisfied", "All stage exit criteria, quality factors, and threshold metrics are fulfilled.", True),
    ("defects", "Open Defects Clearance", "No open Critical, High, or transaction-related defects remain unresolved.", True),
    ("risks", "Risk Mitigation", "Project risks and open action items are tracked with active mitigation owners.", True),
]

def generate_review_code(db: Session, project_id: int, review_type: str) -> str:
    if review_type == "design":
        prefix = "DR"
    elif review_type == "requirement":
        prefix = "RR"
    elif review_type == "estimation":
        prefix = "ER"
    elif review_type == "milestone":
        prefix = "MR"
    else:
        prefix = "CR"
    count = db.query(Review).filter(Review.project_id == project_id, Review.review_type == review_type).count() + 1
    return f"{prefix}-{project_id:02d}-{count:03d}"

@router.get("", response_model=List[ReviewResponse])
def get_reviews(
    project_id: Optional[int] = Query(None),
    review_type: Optional[str] = Query(None),
    requirement_id: Optional[int] = Query(None),
    task_id: Optional[int] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = db.query(Review)
    if project_id:
        query = query.filter(Review.project_id == project_id)
    if review_type:
        query = query.filter(Review.review_type == review_type)
    if requirement_id:
        query = query.filter(Review.requirement_id == requirement_id)
    if task_id:
        query = query.filter(Review.task_id == task_id)
    return query.order_by(Review.id.desc()).all()

@router.get("/procedure-metrics", response_model=ReviewProcedureMetricsResponse)
@router.get("/metrics", response_model=ReviewProcedureMetricsResponse)
def get_review_procedure_metrics(
    project_id: Optional[int] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """Calculates findings per artifact, review effectiveness, completion %, average days to close findings."""
    rev_q = db.query(Review)
    fnd_q = db.query(ReviewFinding)
    def_q = db.query(Defect)
    if project_id:
        rev_q = rev_q.filter(Review.project_id == project_id)
        fnd_q = fnd_q.join(Review).filter(Review.project_id == project_id)
        def_q = def_q.filter(Defect.project_id == project_id)

    reviews = rev_q.all()
    findings = fnd_q.all()
    defects = def_q.all()

    total_reviews = len(reviews)
    closed_reviews = sum(1 for r in reviews if r.is_closed or r.status in ["passed", "failed", "closed"])
    completion_percent = round((closed_reviews / total_reviews * 100.0), 1) if total_reviews > 0 else 100.0

    # Findings per artifact type
    artifact_counts: Dict[str, List[int]] = {}
    for r in reviews:
        atype = r.artifact_type or r.review_type or "unknown"
        if atype not in artifact_counts:
            artifact_counts[atype] = []
        artifact_counts[atype].append(len(r.findings))

    findings_per_artifact = {
        atype: round(sum(counts) / len(counts), 1) if counts else 0.0
        for atype, counts in artifact_counts.items()
    }

    # Review effectiveness: findings in review vs (findings + defects found later)
    total_findings = len(findings)
    total_defects = len(defects)
    total_issues = total_findings + total_defects
    review_effectiveness = round((total_findings / total_issues * 100.0), 1) if total_issues > 0 else 100.0

    # Average days to close findings
    closed_durations: List[float] = []
    for f in findings:
        if f.closed_at and f.created_at:
            delta = (f.closed_at - f.created_at).total_seconds() / 86400.0
            closed_durations.append(max(0.0, delta))
    avg_days_to_close = round(sum(closed_durations) / len(closed_durations), 1) if closed_durations else 0.0

    # Severities and categories breakdown
    severities = {"Major": 0, "Minor": 0, "Observation": 0}
    categories = {"omission": 0, "ambiguity": 0, "conflict": 0, "not testable": 0, "not traceable": 0, "standard violation": 0}
    open_majors = 0
    for f in findings:
        sev = f.severity or "Minor"
        severities[sev] = severities.get(sev, 0) + 1
        cat = f.category or "ambiguity"
        categories[cat] = categories.get(cat, 0) + 1
        if sev == "Major" and f.status not in ["Verified", "Closed", "Rejected"]:
            open_majors += 1

    return {
        "total_reviews": total_reviews,
        "findings_per_artifact": findings_per_artifact,
        "review_effectiveness": review_effectiveness,
        "completion_percent": completion_percent,
        "average_days_to_close_findings": avg_days_to_close,
        "open_major_findings_count": open_majors,
        "total_findings_count": total_findings,
        "findings_by_severity": severities,
        "findings_by_category": categories
    }

@router.get("/review-debt")
def get_global_review_debt(
    project_id: Optional[int] = Query(None),
    release_id: Optional[int] = Query(None),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Returns the comprehensive Review Debt Board:
    - unreviewed artifacts
    - unclosed reviews
    - overdue findings with SLA ageing
    - top debtors leaderboard
    - ageing distribution (<7d, 7-14d, 15-30d, >30d)
    """
    from app.services.review_debt import calculate_release_review_debt
    from app.models.release import Release

    target_rel_id = release_id
    if not target_rel_id:
        rel_q = db.query(Release)
        if project_id:
            rel_q = rel_q.filter(Release.project_id == project_id)
        first_rel = rel_q.first()
        if first_rel:
            target_rel_id = first_rel.id

    if target_rel_id:
        return calculate_release_review_debt(db, target_rel_id)

    return {
        "review_debt_count": 0,
        "unreviewed_artifacts": [],
        "unclosed_reviews": [],
        "overdue_findings": [],
        "top_debtors": [],
        "ageing_summary": {"< 7 days": 0, "7-14 days": 0, "15-30 days": 0, "> 30 days": 0},
        "summary": "No releases found."
    }

@router.get("/{review_id}", response_model=ReviewResponse)
def get_review(review_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    rev = db.query(Review).filter(Review.id == review_id).first()
    if not rev:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Review not found")
    return rev

@router.get("/{review_id}/independence")
def get_review_independence_assessment(
    review_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Returns the reviewer independence indicator for a given review:
    Evaluates author independence, reporting line conflicts, and single-role review warnings.
    """
    rev = db.query(Review).filter(Review.id == review_id).first()
    if not rev:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Review not found")
    return rev.independence_assessment

@router.post("", response_model=ReviewResponse, status_code=status.HTTP_201_CREATED)
def create_review(
    data: ReviewCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["Administrator", "Quality Manager", "Reviewer", "Developer", "Project Manager", "Technical Architect", "Test Manager", "BA Team", "admin", "quality_manager", "reviewer", "developer"]))
):
    code = generate_review_code(db, data.project_id, data.review_type)
    type_tag = "DES" if data.review_type == "design" else "CODE" if data.review_type == "code" else "RVW"
    qms_id = generate_qms_id(db, "ECOM", type_tag)
    rev = Review(
        review_code=code,
        qms_id=qms_id,
        project_id=data.project_id,
        review_type=data.review_type,
        artifact_type=data.artifact_type or data.review_type,
        artifact_id=data.artifact_id,
        artifact_version=data.artifact_version or "v1.0",
        title=data.title,
        target_ref=data.target_ref,
        requirement_id=data.requirement_id,
        task_id=data.task_id,
        moderator_id=current_user.id,
        moderator_name=data.moderator_name or current_user.full_name or current_user.username,
        author_id=data.author_id,
        author_name=data.author_name,
        reviewers_list=data.reviewers_list,
        planned_date=data.planned_date,
        entry_criteria_checked=data.entry_criteria_checked or False,
        entry_criteria_notes=data.entry_criteria_notes,
        exit_criteria=data.exit_criteria,
        reviewer_id=current_user.id,
        status="in_progress",
        is_baselined=False,
        is_closed=False,
        created_at=utc_now()
    )
    db.add(rev)
    db.flush()

    # Populate checklists
    if data.checklist_items:
        for item in data.checklist_items:
            ci = ReviewChecklistItem(
                review_id=rev.id,
                category=item.category,
                checklist_description=item.description or item.item_name,
                is_mandatory=item.is_mandatory,
                review_result=item.result,
                comments=item.comments
            )
            db.add(ci)
    elif data.review_type == "design":
        for cat, name, desc, mand in DEFAULT_DESIGN_CHECKLIST:
            ci = ReviewChecklistItem(
                review_id=rev.id,
                category=cat,
                checklist_description=f"{name}: {desc}",
                is_mandatory=mand,
                review_result="pending"
            )
            db.add(ci)
    elif data.review_type == "requirement":
        for cat, name, desc, mand in DEFAULT_REQUIREMENT_CHECKLIST:
            ci = ReviewChecklistItem(
                review_id=rev.id,
                category=cat,
                checklist_description=f"{name}: {desc}",
                is_mandatory=mand,
                review_result="pending"
            )
            db.add(ci)
    elif data.review_type == "code":
        for cat, name, desc, mand in DEFAULT_CODE_CHECKLIST:
            ci = ReviewChecklistItem(
                review_id=rev.id,
                category=cat,
                checklist_description=f"{name}: {desc}",
                is_mandatory=mand,
                review_result="pending"
            )
            db.add(ci)
    elif data.review_type == "estimation":
        for cat, name, desc, mand in DEFAULT_ESTIMATION_CHECKLIST:
            ci = ReviewChecklistItem(
                review_id=rev.id,
                category=cat,
                checklist_description=f"{name}: {desc}",
                is_mandatory=mand,
                review_result="pending"
            )
            db.add(ci)
    elif data.review_type == "milestone":
        for cat, name, desc, mand in DEFAULT_MILESTONE_CHECKLIST:
            ci = ReviewChecklistItem(
                review_id=rev.id,
                category=cat,
                checklist_description=f"{name}: {desc}",
                is_mandatory=mand,
                review_result="pending"
            )
            db.add(ci)

    # Link to task if applicable
    if data.task_id:
        task = db.query(DevTask).filter(DevTask.id == data.task_id).first()
        if task:
            task.review_id = rev.id
            task.status = "code_review"
            task.review_status = "needed"
            
    db.commit()
    db.refresh(rev)
    log_audit(db, current_user, "CREATE", "Review", rev.qms_id or rev.review_code, f"Created {rev.review_type} review: {rev.title}")
    return rev

@router.put("/checklist-items/{item_id}", response_model=ChecklistItemResponse)
def update_checklist_item(
    item_id: int,
    data: ChecklistItemUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["Administrator", "Quality Manager", "Reviewer", "Project Manager", "Technical Architect", "Test Manager", "BA Team", "admin", "quality_manager", "reviewer"]))
):
    item = db.query(ReviewChecklistItem).filter(ReviewChecklistItem.id == item_id).first()
    if not item:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Checklist item not found")
        
    normalized_result = data.result.lower()
    if normalized_result in ["fail", "not_applicable", "not applicable", "n/a"]:
        if not data.comments or len(data.comments.strip()) < 3:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"An explanatory comment (minimum 3 characters) is required when marking a checklist item as {data.result}."
            )

    item.review_result = normalized_result
    if data.comments is not None:
        item.comments = data.comments.strip()
    item.reviewer_id = current_user.id
        
    db.commit()
    db.refresh(item)
    log_audit(db, current_user, "UPDATE_CHECKLIST", "ReviewChecklistItem", str(item.id), f"Item set to {item.review_result}")
    return item

@router.put("/{review_id}", response_model=ReviewResponse)
def update_review_status(
    review_id: int,
    data: ReviewUpdate,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["Administrator", "Quality Manager", "Reviewer", "Developer", "Project Manager", "Technical Architect", "Test Manager", "BA Team", "admin", "quality_manager", "reviewer", "developer"]))
):
    rev = db.query(Review).filter(Review.id == review_id).first()
    if not rev:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Review not found")

    # 1. Closed reviews are immutable
    if rev.is_closed:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Closed reviews are immutable. Corrections must be recorded as a new review record."
        )

    target_status = (data.status or "").lower()
    target_outcome = (data.outcome or "").lower()
    target_decision = data.decision or ""
    is_approving = (
        target_status in ["passed", "approved", "closed"] or
        target_outcome in ["passed", "approved"] or
        target_decision in ["Accepted", "Accepted with actions"] or
        data.is_baselined is True
    )

    # 2. Prevention of Self-Approval Rule / Author Cannot Be Sole Reviewer
    x_user = (request.headers.get("x-user") or "").strip().lower()
    is_author = False
    if rev.author_id and current_user.id == rev.author_id:
        is_author = True
    if rev.author_name and (current_user.username == rev.author_name or current_user.full_name == rev.author_name):
        is_author = True
    if x_user and rev.author_name and x_user == rev.author_name.lower():
        is_author = True
    if rev.requirement and rev.requirement.created_by == current_user.id:
        is_author = True
    if rev.task and rev.task.developer_id == current_user.id:
        is_author = True

    if is_approving or target_decision in ["Accepted", "Accepted with actions"]:
        if is_author:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Separation of Duties Violation: Author cannot be the sole reviewer or approve their own artifact. Developers and authors are strictly prohibited from self-approval."
            )
        if rev.review_type == "code" and current_user.role in ["Developer", "developer"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Only authorized reviewers may approve code reviews. Developers are strictly prohibited from self-approval."
            )

    # 3. Mandatory Checklist Enforcement Rule
    if is_approving:
        unresolved_mandatory = [
            i for i in rev.checklist_items 
            if i.is_mandatory and (i.review_result not in ["pass", "not_applicable", "not applicable"])
        ]
        if len(unresolved_mandatory) > 0:
            names = ", ".join([i.checklist_description.split(':')[0] for i in unresolved_mandatory[:3]])
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot approve or baseline review: Mandatory checklist items remain unresolved or failed ({names})."
            )

    # 4. Cannot close a review with open Major findings
    if is_approving or target_decision in ["Accepted", "Accepted with actions"] or data.is_closed is True or target_status == "closed":
        open_majors = [
            f for f in rev.findings 
            if f.severity == "Major" and f.status not in ["Verified", "Closed", "Rejected"]
        ]
        if open_majors:
            fnd_codes = ", ".join([f.qms_id or f.finding_code or f"FND-{f.id}" for f in open_majors])
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail=f"Cannot close review: {len(open_majors)} open Major finding(s) must be resolved and verified first ({fnd_codes})."
            )

    # Update metadata fields
    if data.entry_criteria_checked is not None:
        rev.entry_criteria_checked = data.entry_criteria_checked
    if data.entry_criteria_notes is not None:
        rev.entry_criteria_notes = data.entry_criteria_notes
    if data.exit_criteria is not None:
        rev.exit_criteria = data.exit_criteria
    if data.exit_criteria_met is not None:
        rev.exit_criteria_met = data.exit_criteria_met
    if data.rework_owner is not None:
        rev.rework_owner = data.rework_owner
    if data.rework_due_date is not None:
        rev.rework_due_date = data.rework_due_date
    if data.checklist_results is not None:
        rev.checklist_results = data.checklist_results

    # 5. Re-review required creates the next review automatically
    if target_decision == "Re-review required" or target_status in ["rework_required", "rework"]:
        rev.decision = "Re-review required"
        rev.status = "rework_required"
        rev.outcome = "rework_required"
        rev.is_closed = True
        rev.completion_time = utc_now()
        rev.reviewer_id = current_user.id
        if data.comments:
            rev.comments = data.comments

        # Automatic generation of next review cycle
        next_code = generate_review_code(db, rev.project_id, rev.review_type)
        next_qms_id = generate_qms_id(db, "ECOM", "RVW")
        next_rev = Review(
            review_code=f"{rev.review_code}-R{rev.version + 1}",
            qms_id=next_qms_id,
            project_id=rev.project_id,
            review_type=rev.review_type,
            artifact_type=rev.artifact_type or rev.review_type,
            artifact_id=rev.artifact_id,
            artifact_version=f"v{rev.version + 1}.0",
            title=f"{rev.title} (Re-review Cycle {rev.version + 1})",
            target_ref=rev.target_ref,
            requirement_id=rev.requirement_id,
            task_id=rev.task_id,
            moderator_id=rev.moderator_id,
            moderator_name=rev.moderator_name,
            author_id=rev.author_id,
            author_name=rev.author_name,
            reviewers_list=rev.reviewers_list,
            planned_date=data.rework_due_date or rev.planned_date,
            version=rev.version + 1,
            parent_review_id=rev.id,
            status="in_progress",
            is_closed=False,
            created_at=utc_now()
        )
        db.add(next_rev)
        db.flush()

        # Carry forward checklist items
        for item in rev.checklist_items:
            db.add(ReviewChecklistItem(
                review_id=next_rev.id,
                category=item.category,
                checklist_description=item.checklist_description,
                is_mandatory=item.is_mandatory,
                review_result="pending" if item.review_result == "fail" else item.review_result,
                comments=f"Carried forward from cycle {rev.version}: {item.comments}" if item.comments else None
            ))

        db.commit()
        db.refresh(rev)
        log_audit(db, current_user, "RE_REVIEW_AUTOMATED", "Review", rev.qms_id or rev.review_code,
                  f"Review decision 'Re-review required'. Automatically created next review cycle {next_rev.review_code} ({next_qms_id})")
        return rev

    # Normal decisions
    if target_decision in ["Accepted", "Accepted with actions"]:
        rev.decision = target_decision
        rev.status = "passed"
        rev.outcome = "approved"
        rev.is_closed = True
        rev.completion_time = utc_now()
    elif target_decision == "Rejected":
        rev.decision = "Rejected"
        rev.status = "failed"
        rev.outcome = "rejected"
        rev.is_closed = True
        rev.completion_time = utc_now()
    elif is_approving:
        rev.status = "passed"
        rev.outcome = "approved"
        rev.decision = "Accepted"
        rev.is_closed = True
        rev.completion_time = utc_now()
    elif target_status in ["failed", "rejected"]:
        rev.outcome = "rejected"
        rev.status = "failed"
        rev.is_closed = True
        rev.completion_time = utc_now()
    elif data.status:
        rev.status = target_status

    if data.outcome is not None:
        rev.outcome = data.outcome

    if data.outcome_notes is not None:
        rev.comments = data.outcome_notes
    if data.comments is not None:
        rev.comments = data.comments
    if data.is_baselined is not None:
        rev.is_baselined = data.is_baselined
    if data.is_closed is not None:
        rev.is_closed = data.is_closed

    rev.reviewer_id = current_user.id
    if not rev.completion_time and rev.is_closed:
        rev.completion_time = utc_now()

    # Cascade to linked entities
    if rev.review_type == "code" and rev.task:
        if is_approving:
            rev.task.status = "approved"
            rev.task.review_status = "passed"
        elif target_status in ["failed", "rejected"] or target_decision == "Rejected":
            rev.task.status = "rework"
            rev.task.review_status = "failed"

    if rev.review_type == "requirement" and rev.requirement:
        if is_approving:
            rev.requirement.approval_status = "approved"
            rev.requirement.review_status = "passed"
        elif target_status in ["failed", "rejected"] or target_decision == "Rejected":
            rev.requirement.approval_status = "rejected"
            rev.requirement.review_status = "failed"

    db.commit()
    db.refresh(rev)
    if data.is_baselined is True:
        log_audit(db, current_user, "BASELINED", "Review", rev.qms_id or rev.review_code, f"Review baselined: '{rev.title}'")
    else:
        log_audit(db, current_user, "REVIEW_DECISION", "Review", rev.qms_id or rev.review_code, f"Review decision '{rev.decision or rev.status}' (closed={rev.is_closed})")
    return rev


# ═══════════════════════════════════════════════════════════════════════════
# Review Findings Endpoints (Phase 4)
# ═══════════════════════════════════════════════════════════════════════════

@router.get("/{review_id}/findings", response_model=List[ReviewFindingResponse])
def list_review_findings(
    review_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    rev = db.query(Review).filter(Review.id == review_id).first()
    if not rev:
        raise HTTPException(status_code=404, detail="Review not found")
    return db.query(ReviewFinding).filter(ReviewFinding.review_id == review_id).order_by(ReviewFinding.id.asc()).all()


@router.post("/{review_id}/findings", response_model=ReviewFindingResponse, status_code=status.HTTP_201_CREATED)
def create_review_finding(
    review_id: int,
    data: ReviewFindingCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    rev = db.query(Review).filter(Review.id == review_id).first()
    if not rev:
        raise HTTPException(status_code=404, detail="Review not found")
    if rev.is_closed:
        raise HTTPException(status_code=400, detail="Cannot add findings to a closed review.")

    qms_id = generate_qms_id(db, "ECOM", "FND")
    count = db.query(ReviewFinding).filter(ReviewFinding.review_id == review_id).count() + 1
    fnd_code = f"FND-{rev.id}-{count:03d}"

    finding = ReviewFinding(
        qms_id=qms_id,
        review_id=review_id,
        finding_code=fnd_code,
        location=data.location,
        description=data.description,
        severity=data.severity,
        category=data.category,
        owner=data.owner,
        status=data.status or "Open",
        created_by_id=current_user.id,
        created_by_name=current_user.full_name or current_user.username,
        created_at=utc_now(),
        updated_at=utc_now()
    )
    db.add(finding)
    db.commit()
    db.refresh(finding)
    log_audit(db, current_user, "CREATE_FINDING", "ReviewFinding", qms_id,
              f"Added {data.severity} finding to {rev.review_code}: {data.description[:60]}")
    return finding


@router.put("/findings/{finding_id}", response_model=ReviewFindingResponse)
def update_review_finding(
    finding_id: int,
    data: ReviewFindingUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    fnd = db.query(ReviewFinding).filter(ReviewFinding.id == finding_id).first()
    if not fnd:
        raise HTTPException(status_code=404, detail="Review finding not found")
    if fnd.review and fnd.review.is_closed:
        raise HTTPException(status_code=400, detail="Cannot modify finding on a closed review.")

    for k, v in data.model_dump(exclude_none=True).items():
        if k != "version":
            setattr(fnd, k, v)
    fnd.version += 1
    fnd.updated_at = utc_now()
    db.commit()
    db.refresh(fnd)
    log_audit(db, current_user, "UPDATE_FINDING", "ReviewFinding", fnd.qms_id or str(fnd.id), f"Updated finding #{fnd.id}")
    return fnd


@router.post("/findings/{finding_id}/verify", response_model=ReviewFindingResponse)
def verify_review_finding(
    finding_id: int,
    data: ReviewFindingVerify,
    request: Request,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    fnd = db.query(ReviewFinding).filter(ReviewFinding.id == finding_id).first()
    if not fnd:
        raise HTTPException(status_code=404, detail="Review finding not found")

    x_user = (request.headers.get("x-user") or "").strip().lower()

    # Separation of duties: verified by someone other than the author or owner
    is_author = (current_user.id == fnd.created_by_id) or (current_user.username == fnd.created_by_name)
    if x_user and fnd.created_by_name and x_user == fnd.created_by_name.lower():
        is_author = True

    is_owner = (current_user.username == fnd.owner) or (fnd.owner_id and current_user.id == fnd.owner_id)
    if x_user and fnd.owner and x_user == fnd.owner.lower():
        is_owner = True

    if is_author or is_owner:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Separation of Duties Violation: Finding must be verified by someone other than the author or rework owner."
        )

    fnd.status = data.status
    fnd.verified_by_id = current_user.id
    fnd.verified_by_name = current_user.full_name or current_user.username
    fnd.verified_at = utc_now()
    if data.verification_notes:
        fnd.verification_notes = data.verification_notes
    if data.status in ["Verified", "Closed"]:
        fnd.closed_at = utc_now()
    fnd.version += 1
    fnd.updated_at = utc_now()
    db.commit()
    db.refresh(fnd)
    log_audit(db, current_user, "VERIFY_FINDING", "ReviewFinding", fnd.qms_id or str(fnd.id),
              f"Finding verified as {fnd.status} by {current_user.username}")
    return fnd


@router.get("/{review_id}/effectiveness")
def get_review_effectiveness(
    review_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Computes Review Effectiveness:
    Review Effectiveness % = (Findings caught in review) / (Caught + Escaped defects missed by this review) * 100
    """
    review = db.query(Review).filter(Review.id == review_id).first()
    if not review:
        raise HTTPException(status_code=404, detail="Review not found")

    findings_count = len(review.findings)
    escaped_defects = db.query(Defect).filter(Defect.review_missed_id == review_id).all()
    escaped_count = len(escaped_defects)
    total_relevant = findings_count + escaped_count

    effectiveness_pct = round((findings_count / total_relevant * 100.0), 1) if total_relevant > 0 else 100.0

    return {
        "review_id": review.id,
        "review_code": review.review_code,
        "review_title": review.title,
        "review_type": review.review_type,
        "findings_caught_in_review": findings_count,
        "defects_missed_escaped": escaped_count,
        "escaped_defects": [{"id": d.id, "code": d.defect_code, "title": d.title, "severity": d.severity} for d in escaped_defects],
        "review_effectiveness_percentage": effectiveness_pct,
        "status": "effective" if effectiveness_pct >= 80.0 else "needs_improvement"
    }




