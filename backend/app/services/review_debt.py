"""
Review Debt Service for ShopAssure QMS.
Calculates review debt per release/project:
- Artifacts that need a review but have none
- Reviews not closed
- Findings overdue with SLA ageing
- Reviewers with the most open items
- Ageing distribution and total review debt count for the Release Gate.
"""

from datetime import datetime, timezone
from typing import Dict, Any, List, Optional
from sqlalchemy.orm import Session

from app.models.release import Release
from app.models.review import Review, ReviewFinding
from app.models.requirement import Requirement
from app.models.task import DevTask
from app.models.rdm import StageCDocument, ImpactEstimation


def _get_utc_now() -> datetime:
    return datetime.now(timezone.utc)


def _calculate_age_days(created_dt: Optional[datetime], now_dt: datetime) -> int:
    if not created_dt:
        return 0
    if created_dt.tzinfo is None:
        created_dt = created_dt.replace(tzinfo=timezone.utc)
    delta = now_dt - created_dt
    return max(0, int(delta.total_seconds() / 86400.0))


def _assign_ageing_bucket(age_days: int) -> str:
    if age_days < 7:
        return "< 7 days"
    elif age_days <= 14:
        return "7-14 days"
    elif age_days <= 30:
        return "15-30 days"
    else:
        return "> 30 days"


def calculate_release_review_debt(db: Session, release_id: int) -> Dict[str, Any]:
    """
    Computes comprehensive review debt for a specific release candidate.
    """
    now = _get_utc_now()
    release = db.query(Release).filter(Release.id == release_id).first()
    if not release:
        return {
            "release_id": release_id,
            "release_code": "UNKNOWN",
            "review_debt_count": 0,
            "unreviewed_artifacts": [],
            "unclosed_reviews": [],
            "overdue_findings": [],
            "top_debtors": [],
            "ageing_summary": {"< 7 days": 0, "7-14 days": 0, "15-30 days": 0, "> 30 days": 0},
            "summary": "Release not found."
        }

    project_id = release.project_id

    # 1. Unreviewed Artifacts
    unreviewed_artifacts: List[Dict[str, Any]] = []

    # Requirements needing review
    reqs = db.query(Requirement).filter(
        Requirement.project_id == project_id,
        Requirement.is_mandatory == True
    ).all()

    for r in reqs:
        # Check if an accepted/passed review exists
        has_passed_review = db.query(Review).filter(
            Review.project_id == project_id,
            (Review.requirement_id == r.id) | (Review.artifact_id == r.req_code),
            (Review.decision.in_(["Accepted", "Accepted with actions"])) | (Review.outcome == "passed")
        ).first()

        if not has_passed_review:
            age_days = _calculate_age_days(r.created_at, now)
            unreviewed_artifacts.append({
                "artifact_type": "Requirement",
                "artifact_code": r.req_code,
                "qms_id": getattr(r, "qms_id", None) or r.req_code,
                "title": r.title,
                "severity": "High" if r.is_mandatory else "Medium",
                "owner": "Lead BA",
                "age_days": age_days,
                "ageing_bucket": _assign_ageing_bucket(age_days),
                "reason": "Mandatory requirement lacks an Accepted review."
            })

    # Stage C Documents needing review
    from app.models.rdm import RDMWorkflow
    wf = db.query(RDMWorkflow).filter(RDMWorkflow.project_id == project_id).first()
    stage_c_docs = []
    if wf:
        stage_c_docs = db.query(StageCDocument).filter(
            StageCDocument.rdm_workflow_id == wf.id
        ).all()
    for doc in stage_c_docs:
        has_doc_review = db.query(Review).filter(
            Review.project_id == project_id,
            Review.artifact_id == doc.qms_id,
            (Review.decision.in_(["Accepted", "Accepted with actions"])) | (Review.outcome == "passed")
        ).first()
        if not has_doc_review:
            doc_date = getattr(doc, "attached_at", None) or getattr(doc, "created_at", None)
            age_days = _calculate_age_days(doc_date, now)
            unreviewed_artifacts.append({
                "artifact_type": "Design Document",
                "artifact_code": doc.document_code or doc.qms_id if hasattr(doc, "document_code") else doc.qms_id,
                "qms_id": doc.qms_id,
                "title": doc.title,
                "severity": "High",
                "owner": doc.owner_name or "Technical Architect",
                "age_days": age_days,
                "ageing_bucket": _assign_ageing_bucket(age_days),
                "reason": f"Stage C {doc.doc_type} lacks formal peer review."
            })

    # Dev Tasks completed without code review
    completed_tasks = db.query(DevTask).filter(
        DevTask.project_id == project_id,
        DevTask.status.in_(["done", "completed", "in_progress"])
    ).all()
    for task in completed_tasks:
        has_code_review = db.query(Review).filter(
            Review.project_id == project_id,
            Review.task_id == task.id,
            Review.review_type == "code",
            (Review.decision.in_(["Accepted", "Accepted with actions"])) | (Review.outcome == "passed")
        ).first()
        if not has_code_review and task.rework_status != "passed":
            age_days = _calculate_age_days(task.created_at, now)
            unreviewed_artifacts.append({
                "artifact_type": "Code Task",
                "artifact_code": task.task_code,
                "qms_id": getattr(task, "qms_id", None) or task.task_code,
                "title": task.title,
                "severity": "Medium",
                "owner": (task.developer.full_name or task.developer.username) if getattr(task, "developer", None) else "Developer",
                "age_days": age_days,
                "ageing_bucket": _assign_ageing_bucket(age_days),
                "reason": "Development task lacks approved peer code review."
            })

    # 2. Reviews Not Closed
    unclosed_reviews: List[Dict[str, Any]] = []
    reviews = db.query(Review).filter(
        Review.project_id == project_id
    ).all()

    for rev in reviews:
        if not rev.is_closed and rev.status not in ["passed", "closed"]:
            age_days = _calculate_age_days(rev.created_at, now)
            unclosed_reviews.append({
                "review_id": rev.id,
                "review_code": rev.review_code,
                "qms_id": rev.qms_id or rev.review_code,
                "review_type": rev.review_type,
                "artifact_type": rev.artifact_type or rev.review_type,
                "artifact_id": rev.artifact_id or rev.target_ref or "N/A",
                "title": rev.title or f"{rev.review_type.capitalize()} Review",
                "author_name": rev.author_name or "N/A",
                "moderator_name": rev.moderator_name or (rev.reviewer.username if rev.reviewer else "N/A"),
                "status": rev.status,
                "decision": rev.decision or "Pending",
                "age_days": age_days,
                "ageing_bucket": _assign_ageing_bucket(age_days),
                "open_findings_count": len([f for f in rev.findings if f.status not in ["Verified", "Closed", "Rejected"]])
            })

    # 3. Overdue Findings
    # SLA thresholds in days: Major: 3, Minor: 7, Observation: 14
    sla_map = {"Major": 3, "critical": 3, "high": 3, "Minor": 7, "medium": 7, "Observation": 14, "low": 14}
    overdue_findings: List[Dict[str, Any]] = []

    findings = db.query(ReviewFinding).join(Review).filter(
        Review.project_id == project_id
    ).all()

    for fnd in findings:
        if fnd.status in ["Open", "Fixed"]:
            age_days = _calculate_age_days(fnd.created_at, now)
            sev = fnd.severity or "Minor"
            sla = sla_map.get(sev, 7)

            # Check due date or SLA
            is_overdue = False
            overdue_by_days = 0

            if fnd.review and fnd.review.rework_due_date:
                due_dt = fnd.review.rework_due_date
                if due_dt.tzinfo is None:
                    due_dt = due_dt.replace(tzinfo=timezone.utc)
                if due_dt < now:
                    is_overdue = True
                    overdue_by_days = int((now - due_dt).total_seconds() / 86400.0)
            
            # If not overdue by explicit date, check SLA threshold or if Major
            if not is_overdue:
                if age_days >= sla or sev == "Major":
                    is_overdue = True
                    overdue_by_days = max(1, age_days - sla)

            if is_overdue:
                overdue_findings.append({
                    "finding_id": fnd.id,
                    "qms_id": fnd.qms_id or fnd.finding_code or f"FND-{fnd.id:04d}",
                    "review_code": fnd.review.review_code if fnd.review else "N/A",
                    "location": fnd.location,
                    "description": fnd.description,
                    "severity": sev,
                    "category": fnd.category,
                    "owner": fnd.owner or (fnd.owner_user.username if fnd.owner_user else "Unassigned"),
                    "status": fnd.status,
                    "age_days": age_days,
                    "overdue_by_days": overdue_by_days,
                    "ageing_bucket": _assign_ageing_bucket(age_days),
                    "is_major": (sev == "Major")
                })

    # 4. Reviewers / Owners with Most Open Items (Top Debtors)
    debtor_map: Dict[str, Dict[str, Any]] = {}

    for of in overdue_findings:
        owner = of["owner"]
        if owner not in debtor_map:
            debtor_map[owner] = {
                "name": owner,
                "role": "Owner / Assignee",
                "open_findings_count": 0,
                "unclosed_reviews_count": 0,
                "total_debt": 0,
                "oldest_age_days": 0
            }
        debtor_map[owner]["open_findings_count"] += 1
        debtor_map[owner]["total_debt"] += 1
        debtor_map[owner]["oldest_age_days"] = max(debtor_map[owner]["oldest_age_days"], of["age_days"])

    for ur in unclosed_reviews:
        mod = ur["moderator_name"]
        if mod != "N/A":
            if mod not in debtor_map:
                debtor_map[mod] = {
                    "name": mod,
                    "role": "Review Moderator",
                    "open_findings_count": 0,
                    "unclosed_reviews_count": 0,
                    "total_debt": 0,
                    "oldest_age_days": 0
                }
            debtor_map[mod]["unclosed_reviews_count"] += 1
            debtor_map[mod]["total_debt"] += 1
            debtor_map[mod]["oldest_age_days"] = max(debtor_map[mod]["oldest_age_days"], ur["age_days"])

    top_debtors = sorted(list(debtor_map.values()), key=lambda d: d["total_debt"], reverse=True)

    # 5. Ageing summary across all debt items
    all_debt_items = unreviewed_artifacts + unclosed_reviews + overdue_findings
    ageing_summary = {"< 7 days": 0, "7-14 days": 0, "15-30 days": 0, "> 30 days": 0}
    for item in all_debt_items:
        bucket = item.get("ageing_bucket", "< 7 days")
        ageing_summary[bucket] = ageing_summary.get(bucket, 0) + 1

    total_debt_count = len(unreviewed_artifacts) + len(unclosed_reviews) + len(overdue_findings)
    open_majors = [of for of in overdue_findings if of.get("is_major")]

    return {
        "release_id": release.id,
        "release_code": release.release_code,
        "version_name": release.version_name,
        "review_debt_count": total_debt_count,
        "unreviewed_artifacts_count": len(unreviewed_artifacts),
        "unclosed_reviews_count": len(unclosed_reviews),
        "overdue_findings_count": len(overdue_findings),
        "open_major_findings_count": len(open_majors),
        "unreviewed_artifacts": unreviewed_artifacts,
        "unclosed_reviews": unclosed_reviews,
        "overdue_findings": overdue_findings,
        "top_debtors": top_debtors,
        "ageing_summary": ageing_summary,
        "summary": (
            f"Total Review Debt: {total_debt_count} items "
            f"({len(unreviewed_artifacts)} unreviewed artifacts, "
            f"{len(unclosed_reviews)} unclosed reviews, "
            f"{len(overdue_findings)} overdue findings, "
            f"{len(open_majors)} open major findings)."
        )
    }
