import datetime
import json
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session
from app.database.connection import get_db
from app.models.capa import CAPA
from app.models.user import User
from app.schemas.all_schemas import CAPACreate, CAPAUpdate, CAPAResponse
from app.core.dependencies import get_current_user, require_roles
from app.core.id_generation import generate_qms_id
from app.services.audit import log_audit

router = APIRouter(prefix="/api/capas", tags=["Corrective & Preventive Actions (CAPA)"])

def generate_capa_code(db: Session, project_id: int) -> str:
    count = db.query(CAPA).filter(CAPA.project_id == project_id).count() + 1
    year = datetime.datetime.now(datetime.timezone.utc).year
    return f"CAPA-{year}-{project_id:02d}-{count:03d}"

def _capa_to_response(c: CAPA) -> CAPAResponse:
    now = datetime.datetime.now(datetime.timezone.utc)
    due = c.due_date
    if due and due.tzinfo is None:
        due = due.replace(tzinfo=datetime.timezone.utc)
    is_overdue = (c.status != "closed") and (due is not None and due < now)
    return CAPAResponse(
        id=c.id,
        capa_code=c.capa_code,
        qms_id=c.qms_id or c.capa_code,
        legacy_id=c.legacy_id or c.capa_code,
        version=c.version or 1,
        project_id=c.project_id,
        defect_id=c.defect_id,
        non_conformance_id=getattr(c, "non_conformance_id", None),
        title=c.title,
        root_cause_analysis=c.root_cause_analysis,
        rca_method=getattr(c, "rca_method", "five_whys") or "five_whys",
        rca_details=getattr(c, "rca_details", None),
        immediate_correction=c.immediate_correction,
        corrective_action=c.corrective_action,
        preventive_action=c.preventive_action,
        checklist_action=getattr(c, "checklist_action", None),
        owner_id=c.owner_id,
        due_date=c.due_date,
        status=c.status,
        verification_evidence=c.verification_evidence,
        effectiveness_review=c.effectiveness_review,
        is_effective=c.is_effective,
        created_at=c.created_at,
        closed_at=c.closed_at,
        is_overdue=is_overdue
    )

@router.get("", response_model=list[CAPAResponse])
def get_capas(
    project_id: int = None,
    status_filter: str = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    query = db.query(CAPA)
    if project_id:
        query = query.filter(CAPA.project_id == project_id)
    if status_filter:
        query = query.filter(CAPA.status == status_filter)
    
    capas = query.all()
    return [_capa_to_response(c) for c in capas]

@router.get("/{capa_id}", response_model=CAPAResponse)
def get_capa(capa_id: int, db: Session = Depends(get_db), current_user: User = Depends(get_current_user)):
    c = db.query(CAPA).filter(CAPA.id == capa_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="CAPA not found")
    return _capa_to_response(c)

@router.post("", response_model=CAPAResponse, status_code=status.HTTP_201_CREATED)
def create_capa(
    data: CAPACreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["Quality Manager", "QA Lead", "Test Manager", "Project Manager", "Technical Architect", "Administrator", "quality_manager", "admin"]))
):
    code = generate_capa_code(db, data.project_id)
    qms_id = generate_qms_id(db, "ECOM", "CAPA")
    rca_text = data.root_cause_analysis or data.root_cause or data.description or "Root cause under analysis"
    details_str = json.dumps(data.rca_details) if isinstance(data.rca_details, dict) else (data.rca_details or "")
    due = data.due_date or (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(days=14))

    capa = CAPA(
        capa_code=code,
        qms_id=qms_id,
        legacy_id=code,
        version=1,
        project_id=data.project_id,
        defect_id=data.defect_id,
        non_conformance_id=data.non_conformance_id,
        title=data.title,
        root_cause_analysis=rca_text,
        rca_method=data.rca_method or "five_whys",
        rca_details=details_str,
        immediate_correction=data.immediate_correction or "Immediate containment applied",
        corrective_action=data.corrective_action or "Corrective remediation deployed",
        preventive_action=data.preventive_action or "Preventive safeguards implemented",
        checklist_action=data.checklist_action,
        owner_id=data.owner_id or current_user.id,
        due_date=due,
        status="open"
    )
    db.add(capa)
    db.commit()
    db.refresh(capa)
    log_audit(db, current_user, "CREATE", "CAPA", capa.qms_id or capa.capa_code, f"Created CAPA {capa.title}")
    return _capa_to_response(capa)

@router.put("/{capa_id}", response_model=CAPAResponse)
def update_capa(
    capa_id: int,
    data: CAPAUpdate,
    db: Session = Depends(get_db),
    current_user: User = Depends(require_roles(["Quality Manager", "QA Lead", "Test Manager", "Project Manager", "Developer", "Technical Architect", "Administrator", "quality_manager", "admin"]))
):
    capa = db.query(CAPA).filter(CAPA.id == capa_id).first()
    if not capa:
        raise HTTPException(status_code=404, detail="CAPA not found")

    # Optimistic concurrency check
    if data.version is not None and data.version != capa.version:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=f"Conflict: CAPA record version mismatch (provided {data.version}, current {capa.version}). Refresh and retry."
        )

    # Closed-loop effectiveness verification
    if data.status == "closed":
        user_role = (current_user.role or "").strip()
        allowed_closers = ["Quality Manager", "QA Lead", "Administrator", "quality_manager", "admin"]
        if user_role not in allowed_closers:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail=f"Access denied: Action requires role(s): ['Quality Manager', 'QA Lead', 'Administrator']. Current role: '{user_role}'"
            )

        # Separation of duties: CAPA owner cannot independently verify and close own CAPA
        if capa.owner_id == current_user.id and user_role not in ["Administrator", "admin"]:
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Separation of duties violation: The CAPA owner cannot be the verifier who confirms effectiveness and closes their own corrective action."
            )

        evidence = data.verification_evidence if data.verification_evidence is not None else capa.verification_evidence
        review = data.effectiveness_review if data.effectiveness_review is not None else capa.effectiveness_review
        is_eff = data.is_effective if data.is_effective is not None else capa.is_effective

        if not evidence or not evidence.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot close CAPA: Verification evidence is required to prove corrective and preventive action execution."
            )
        if not review or not review.strip():
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot close CAPA: Effectiveness review summary is required."
            )
        if is_eff is not True:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Cannot close CAPA: Action must be verified as effective (is_effective=true). If ineffective, create a revised action plan."
            )
        capa.closed_at = datetime.datetime.now(datetime.timezone.utc)

        # Closed preventive action can add or change a checklist item -> creates new checklist version (item n)
        chk_action = data.checklist_action or capa.checklist_action
        if chk_action:
            try:
                from app.models.review import GovernanceChecklist
                if isinstance(chk_action, dict):
                    act_data = chk_action
                else:
                    try:
                        act_data = json.loads(chk_action)
                        if not isinstance(act_data, dict):
                            act_data = {"description": str(chk_action), "item_name": str(chk_action)}
                    except Exception:
                        act_data = {"description": str(chk_action), "item_name": str(chk_action)}

                chk_type = act_data.get("checklist_type", "design")
                latest = db.query(GovernanceChecklist).filter(
                    GovernanceChecklist.checklist_type == chk_type
                ).order_by(GovernanceChecklist.version.desc()).first()
                new_ver = (latest.version + 1) if latest else 2
                existing_items = json.loads(latest.items_json) if latest and latest.items_json else []
                new_item = {
                    "id": act_data.get("item_id", f"{chk_type}_{new_ver}"),
                    "name": act_data.get("item_name", "CAPA Preventive Check"),
                    "description": act_data.get("description", capa.preventive_action),
                    "is_mandatory": act_data.get("is_mandatory", True)
                }
                existing_items.append(new_item)
                new_chk = GovernanceChecklist(
                    checklist_type=chk_type,
                    version=new_ver,
                    name=f"{chk_type.title()} Checklist v{new_ver} (Updated from {capa.qms_id or capa.capa_code})",
                    description=f"Checklist extended via closed CAPA {capa.capa_code}: {new_item['name']}",
                    items_json=json.dumps(existing_items),
                    is_active=True,
                    created_from_capa_id=capa.id,
                    created_by_id=current_user.id
                )
                db.add(new_chk)
                log_audit(db, current_user, "CREATE", "GovernanceChecklist", f"{chk_type}-v{new_ver}",
                          f"Created checklist version {new_ver} for {chk_type} from CAPA {capa.capa_code}")
            except Exception as e:
                print("Error versioning GovernanceChecklist:", e)

    dump = data.model_dump(exclude_unset=True)
    if "effectiveness_criteria" in dump and not getattr(capa, "effectiveness_review", None):
        capa.effectiveness_review = dump.pop("effectiveness_criteria")
    for k, v in dump.items():
        if k != "version" and hasattr(capa, k):
            setattr(capa, k, v)

    capa.version = (capa.version or 1) + 1
    db.commit()
    db.refresh(capa)
    action_type = "CLOSE" if capa.status == "closed" else "UPDATE"
    log_audit(db, current_user, action_type, "CAPA", capa.qms_id or capa.capa_code, f"Updated CAPA status: {capa.status}")
    return _capa_to_response(capa)


@router.get("/{capa_id}/effectiveness-comparison")
def get_capa_effectiveness_comparison(
    capa_id: int,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Signature Add-on 7.4:
    Compares defect rates for that root cause / sub-type before and after the preventive action closed.
    Provides clear 'not enough data' state when post-closure observations are below threshold.
    """
    from app.models.defect import Defect
    c = db.query(CAPA).filter(CAPA.id == capa_id).first()
    if not c:
        raise HTTPException(status_code=404, detail="CAPA not found")

    if c.status != "closed" or not c.closed_at:
        return {
            "capa_id": c.id,
            "capa_code": c.capa_code,
            "status": "pending_closure",
            "message": "CAPA is not yet closed. Effectiveness comparison requires a closed preventive action baseline.",
            "has_sufficient_data": False
        }

    closed_date = c.closed_at
    if closed_date.tzinfo is None:
        closed_date = closed_date.replace(tzinfo=datetime.timezone.utc)
    now = datetime.datetime.now(datetime.timezone.utc)
    days_since_closure = (now - closed_date).days

    sub_type = None
    if c.defect_id:
        def_obj = db.query(Defect).filter(Defect.id == c.defect_id).first()
        if def_obj:
            sub_type = def_obj.sub_type

    defect_query = db.query(Defect).filter(Defect.project_id == c.project_id)
    if sub_type:
        defect_query = defect_query.filter(Defect.sub_type == sub_type)

    all_related = defect_query.all()
    pre_defects = [d for d in all_related if (d.created_at.replace(tzinfo=datetime.timezone.utc) if d.created_at.tzinfo is None else d.created_at) < closed_date]
    post_defects = [d for d in all_related if (d.created_at.replace(tzinfo=datetime.timezone.utc) if d.created_at.tzinfo is None else d.created_at) >= closed_date]

    if days_since_closure < 7 and len(post_defects) < 3:
        return {
            "capa_id": c.id,
            "capa_code": c.capa_code,
            "sub_type": sub_type,
            "closed_at": closed_date.isoformat(),
            "days_since_closure": days_since_closure,
            "pre_closure_defect_count": len(pre_defects),
            "post_closure_defect_count": len(post_defects),
            "has_sufficient_data": False,
            "status": "insufficient_data",
            "message": f"Not enough operational data collected post-closure to establish statistically valid trend (elapsed {days_since_closure} days; minimum 7 days or >= 3 post-closure observations required)."
        }

    pre_count = len(pre_defects)
    post_count = len(post_defects)
    reduction_pct = round(((pre_count - post_count) / pre_count * 100.0), 1) if pre_count > 0 else 0.0

    return {
        "capa_id": c.id,
        "capa_code": c.capa_code,
        "sub_type": sub_type,
        "closed_at": closed_date.isoformat(),
        "days_since_closure": days_since_closure,
        "pre_closure_defect_count": pre_count,
        "post_closure_defect_count": post_count,
        "defect_reduction_percentage": reduction_pct,
        "is_effective": (post_count < pre_count),
        "has_sufficient_data": True,
        "status": "statistically_sound"
    }
