from typing import List, Optional
from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.requirement import Requirement
from app.models.defect import Defect
from app.models.review import Review
from app.models.task import DevTask
from app.models.test_case import TestCase
from app.models.capa import CAPA
from app.models.release import Release
from app.models.audit import AuditLog
from app.models.rdm import ChangeRequest
from app.core.dependencies import get_current_user
from app.models.user import User
from pydantic import BaseModel

router = APIRouter(prefix="/api/system", tags=["System Search"])

class SearchResultItem(BaseModel):
    id: int
    qms_id: str
    legacy_id: Optional[str] = None
    type: str
    type_name: str
    title: str
    status: Optional[str] = None
    route: str

@router.get("/search", response_model=List[SearchResultItem])
def search_by_id(
    query: str = Query(..., min_length=1, description="Search term for QMS ID, legacy code, or title"),
    limit: int = Query(20, ge=1, le=100),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
):
    """
    Global search by canonical QMS ID (<ORG>-<PROJECT>-<TYPE>-<NNNN>), legacy ID, or keyword.
    Searches across Requirements, Defects, Reviews, Tasks, Tests, CAPAs, Releases, and CRs.
    """
    results: List[SearchResultItem] = []
    term = f"%{query.strip()}%"

    # 1. Requirements
    reqs = db.query(Requirement).filter(
        (Requirement.qms_id.ilike(term))
        | (Requirement.requirement_code.ilike(term))
        | (Requirement.legacy_id.ilike(term))
        | (Requirement.title.ilike(term))
    ).limit(limit).all()
    for r in reqs:
        q_id = getattr(r, "qms_id", None) or r.requirement_code
        results.append(SearchResultItem(
            id=r.id,
            qms_id=q_id,
            legacy_id=getattr(r, "legacy_id", None) or r.requirement_code,
            type="REQ",
            type_name="Requirement",
            title=r.title,
            status=r.approval_status,
            route="/requirements"
        ))

    # 2. Defects
    defs = db.query(Defect).filter(
        (Defect.qms_id.ilike(term))
        | (Defect.defect_identifier.ilike(term))
        | (Defect.legacy_id.ilike(term))
        | (Defect.title.ilike(term))
    ).limit(limit).all()
    for d in defs:
        q_id = getattr(d, "qms_id", None) or d.defect_code
        results.append(SearchResultItem(
            id=d.id,
            qms_id=q_id,
            legacy_id=getattr(d, "legacy_id", None) or d.defect_code,
            type="DEF",
            type_name="Defect",
            title=d.title,
            status=d.status,
            route="/defects"
        ))

    # 3. Reviews
    revs = db.query(Review).filter(
        (Review.qms_id.ilike(term))
        | (Review.review_code.ilike(term))
        | (Review.legacy_id.ilike(term))
        | (Review.title.ilike(term))
    ).limit(limit).all()
    for rv in revs:
        q_id = getattr(rv, "qms_id", None) or rv.review_code
        r_type = "DES" if rv.review_type == "design" else "CODE"
        results.append(SearchResultItem(
            id=rv.id,
            qms_id=q_id,
            legacy_id=getattr(rv, "legacy_id", None) or rv.review_code,
            type=r_type,
            type_name=f"{rv.review_type.title()} Review",
            title=rv.title or rv.review_code,
            status=rv.status,
            route="/reviews"
        ))

    # 4. Tasks
    tasks = db.query(DevTask).filter(
        (DevTask.qms_id.ilike(term))
        | (DevTask.task_code.ilike(term))
        | (DevTask.legacy_id.ilike(term))
        | (DevTask.title.ilike(term))
    ).limit(limit).all()
    for t in tasks:
        q_id = getattr(t, "qms_id", None) or t.task_code
        results.append(SearchResultItem(
            id=t.id,
            qms_id=q_id,
            legacy_id=getattr(t, "legacy_id", None) or t.task_code,
            type="CODE",
            type_name="Dev Task",
            title=t.title,
            status=t.status,
            route="/tasks"
        ))

    # 5. Test Cases
    tcs = db.query(TestCase).filter(
        (TestCase.qms_id.ilike(term))
        | (TestCase.tc_code.ilike(term))
        | (TestCase.legacy_id.ilike(term))
        | (TestCase.title.ilike(term))
    ).limit(limit).all()
    for tc in tcs:
        q_id = getattr(tc, "qms_id", None) or tc.tc_code
        results.append(SearchResultItem(
            id=tc.id,
            qms_id=q_id,
            legacy_id=getattr(tc, "legacy_id", None) or tc.tc_code,
            type="TST",
            type_name="Test Case",
            title=tc.title,
            status=tc.status,
            route="/tests"
        ))

    # 6. CAPA
    capas = db.query(CAPA).filter(
        (CAPA.qms_id.ilike(term))
        | (CAPA.capa_code.ilike(term))
        | (CAPA.legacy_id.ilike(term))
        | (CAPA.title.ilike(term))
    ).limit(limit).all()
    for c in capas:
        q_id = getattr(c, "qms_id", None) or c.capa_code
        results.append(SearchResultItem(
            id=c.id,
            qms_id=q_id,
            legacy_id=getattr(c, "legacy_id", None) or c.capa_code,
            type="CAPA",
            type_name="CAPA",
            title=c.title,
            status=c.status,
            route="/capa"
        ))

    # 7. Releases
    rels = db.query(Release).filter(
        (Release.qms_id.ilike(term))
        | (Release.release_identifier.ilike(term))
        | (Release.legacy_id.ilike(term))
        | (Release.version.ilike(term))
    ).limit(limit).all()
    for rel in rels:
        q_id = getattr(rel, "qms_id", None) or rel.release_code
        results.append(SearchResultItem(
            id=rel.id,
            qms_id=q_id,
            legacy_id=getattr(rel, "legacy_id", None) or rel.release_code,
            type="MIL",
            type_name="Release Gate",
            title=f"Release {rel.version}",
            status=rel.status,
            route="/release-gate"
        ))

    return results[:limit]
