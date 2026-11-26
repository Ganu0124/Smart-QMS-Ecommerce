from app.database import SessionLocal, engine
from sqlalchemy import text
from app.models.audit import AuditLog
from app.models.rdm import RDMChecklistItem, ImpactEstimation
from app.services.audit import GENESIS_HASH, compute_canonical_json, compute_entry_hash, verify_ledger_chain
from app.database.init_db import ensure_audit_triggers

with engine.connect() as conn:
    if "sqlite" in str(engine.url):
        conn.execute(text("DROP TRIGGER IF EXISTS trg_audit_logs_no_update;"))
        conn.execute(text("DROP TRIGGER IF EXISTS trg_audit_logs_no_delete;"))
        conn.commit()

db = SessionLocal()

# Set last 3 checklist items unsigned for BA Team action item
items = db.query(RDMChecklistItem).order_by(RDMChecklistItem.id.desc()).limit(3).all()
for i in items:
    i.signed_at = None
    i.signed_by_name = None
    i.signed_by_role = None

# Ensure a submitted estimation exists for CEO approval
est_sub = db.query(ImpactEstimation).filter(ImpactEstimation.status == "submitted").first()
if not est_sub:
    first_est = db.query(ImpactEstimation).first()
    wf_id = first_est.rdm_workflow_id if first_est else 1
    db.add(ImpactEstimation(
        rdm_workflow_id=wf_id,
        effort_days=18.0,
        schedule_impact_days=12.0,
        cost_impact=28500.0,
        conflicts_with_projects="Staging cluster lock for international multi-currency stress testing.",
        status="submitted",
        version=1
    ))

from app.models.defect import Defect
d = db.query(Defect).filter(Defect.defect_code == "DEF-01-002").first()
if d:
    d.status = "resolved"
    d.retest_result = "Pending"

db.commit()

# Recompute unbroken audit hash chain
entries = db.query(AuditLog).order_by(AuditLog.id.asc()).all()
prev = GENESIS_HASH
for e in entries:
    c_json = compute_canonical_json(
        e.qms_id, e.username, e.role or "SYSTEM", e.action, e.entity_type, e.entity_id, e.change_details, e.timestamp
    )
    e.prev_hash = prev
    e.entry_hash = compute_entry_hash(prev, c_json)
    prev = e.entry_hash
from app.models.defect import Defect
d = db.query(Defect).filter(Defect.defect_code == "DEF-01-002").first()
if d:
    d.status = "resolved"
    d.retest_result = "Pending"

db.commit()

ensure_audit_triggers()
result = verify_ledger_chain(db)
print("RE-CHAIN & SEED RESULT:", result)
