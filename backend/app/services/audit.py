import hashlib
import json
from datetime import datetime, timezone
from typing import Optional, List, Dict, Any
from sqlalchemy.orm import Session
from app.models.audit import AuditLog
from app.models.user import User
from app.core.id_generation import generate_qms_id

GENESIS_HASH = "0000000000000000000000000000000000000000000000000000000000000000"

def utc_now() -> datetime:
    return datetime.now(timezone.utc)

def format_canonical_timestamp(ts: Any) -> str:
    """
    Standardizes timestamp to deterministic ISO format (YYYY-MM-DDTHH:MM:SS.mmmmmm)
    avoiding SQLite timezone-stripping discrepancies.
    """
    if ts is None:
        return ""
    if isinstance(ts, str):
        cleaned = ts.replace(" ", "T")
        if "+" in cleaned:
            cleaned = cleaned.split("+")[0]
        if cleaned.endswith("Z"):
            cleaned = cleaned[:-1]
        return cleaned
    if hasattr(ts, "strftime"):
        return ts.strftime("%Y-%m-%dT%H:%M:%S.%f")
    return str(ts)

def compute_canonical_json(
    qms_id: Optional[str],
    actor: str,
    role: str,
    action: str,
    entity: str,
    entity_id: str,
    before_after_summary: Optional[str],
    timestamp_iso: Any,
) -> str:
    """
    Produces deterministic, canonical JSON representation of audit entry fields.
    Keys are strictly sorted with compact delimiters (no arbitrary whitespace).
    """
    payload = {
        "action": str(action or "").strip(),
        "actor": str(actor or "").strip(),
        "before_after_summary": str(before_after_summary or "").strip(),
        "entity": str(entity or "").strip(),
        "entity_id": str(entity_id or "").strip(),
        "qms_id": str(qms_id or "").strip(),
        "role": str(role or "").strip(),
        "timestamp": format_canonical_timestamp(timestamp_iso),
    }
    return json.dumps(payload, sort_keys=True, separators=(",", ":"))

def compute_entry_hash(prev_hash: str, canonical_json: str) -> str:
    """
    Computes entry_hash = SHA-256(prev_hash + canonical_json).
    """
    content = (prev_hash + canonical_json).encode("utf-8")
    return hashlib.sha256(content).hexdigest()

def get_ledger_head_hash(db: Session) -> str:
    """
    Returns the most recent entry_hash from the evidence ledger, or GENESIS_HASH if empty.
    """
    last_entry = db.query(AuditLog).order_by(AuditLog.id.desc()).first()
    if last_entry and last_entry.entry_hash:
        return last_entry.entry_hash
    return GENESIS_HASH

def log_audit(
    db: Session,
    user: Optional[User],
    action: str,
    entity_type: str,
    entity_id: str,
    change_details: Optional[str] = None,
    role: Optional[str] = None,
    actor: Optional[str] = None,
    project_code: str = "ECOM",
) -> AuditLog:
    """
    Append-only evidence ledger entry creator.
    Computes prev_hash and entry_hash = SHA-256(prev_hash + canonical JSON of the entry).
    The first entry chains from GENESIS_HASH.
    """
    assigned_actor = actor or (user.username if user else "SYSTEM")
    assigned_role = role or (user.role if user else "SYSTEM")

    # Generate canonical QMS ID for the audit entry (e.g. AMS-ECOM-AUD-0001)
    try:
        qms_aud_id = generate_qms_id(db, project_code, "AUD")
    except Exception:
        qms_aud_id = None

    # Fetch previous entry to obtain prev_hash
    last_entry = db.query(AuditLog).order_by(AuditLog.id.desc()).first()
    prev_hash = last_entry.entry_hash if (last_entry and last_entry.entry_hash) else GENESIS_HASH

    entry_time = utc_now()

    canonical_json = compute_canonical_json(
        qms_id=qms_aud_id,
        actor=assigned_actor,
        role=assigned_role,
        action=action,
        entity=entity_type,
        entity_id=str(entity_id),
        before_after_summary=change_details,
        timestamp_iso=entry_time,
    )
    entry_hash = compute_entry_hash(prev_hash, canonical_json)

    audit_entry = AuditLog(
        qms_id=qms_aud_id,
        user_id=user.id if user else None,
        username=assigned_actor,
        role=assigned_role,
        action=action,
        entity_type=entity_type,
        entity_id=str(entity_id),
        change_details=change_details,
        prev_hash=prev_hash,
        entry_hash=entry_hash,
        timestamp=entry_time,
    )
    db.add(audit_entry)
    db.commit()
    db.refresh(audit_entry)
    return audit_entry

def verify_ledger_chain(db: Session) -> Dict[str, Any]:
    """
    Recomputes the entire evidence ledger hash chain from genesis to head.
    Returns: {valid, entries_checked, first_broken_entry_id, head_hash, failure_reason}
    """
    entries = db.query(AuditLog).order_by(AuditLog.id.asc()).all()
    return verify_in_memory_chain(entries)

def verify_in_memory_chain(entries: List[Any]) -> Dict[str, Any]:
    """
    Recomputes the hash chain for a given list of entry objects or dictionaries.
    """
    if not entries:
        return {
            "valid": True,
            "entries_checked": 0,
            "first_broken_entry_id": None,
            "head_hash": GENESIS_HASH,
            "failure_reason": None,
        }

    expected_prev = GENESIS_HASH
    for idx, item in enumerate(entries):
        # Support both SQLAlchemy AuditLog objects and plain dicts
        if isinstance(item, dict):
            entry_id = item.get("id")
            qms_id = item.get("qms_id")
            actor = item.get("username") or item.get("actor") or "SYSTEM"
            role = item.get("role") or "SYSTEM"
            action = item.get("action") or ""
            entity = item.get("entity_type") or item.get("entity") or ""
            entity_id = item.get("entity_id") or ""
            change_details = item.get("change_details") or item.get("before_after_summary") or ""
            prev_hash = item.get("prev_hash")
            entry_hash = item.get("entry_hash")
            ts = item.get("timestamp") or item.get("time")
        else:
            entry_id = item.id
            qms_id = item.qms_id
            actor = item.username
            role = item.role or "SYSTEM"
            action = item.action
            entity = item.entity_type
            entity_id = item.entity_id
            change_details = item.change_details or ""
            prev_hash = item.prev_hash
            entry_hash = item.entry_hash
            ts = item.timestamp

        display_id = qms_id or f"AUD-{entry_id}"

        # 1. Check backward link
        if prev_hash != expected_prev:
            return {
                "valid": False,
                "entries_checked": idx,
                "first_broken_entry_id": display_id,
                "head_hash": expected_prev,
                "failure_reason": f"Broken chain link at {display_id}: expected prev_hash '{expected_prev}', found '{prev_hash}'",
            }

        # 2. Recompute canonical JSON and SHA-256
        ts_str = ts.isoformat() if hasattr(ts, "isoformat") else str(ts)
        canonical_json = compute_canonical_json(
            qms_id=qms_id,
            actor=actor,
            role=role,
            action=action,
            entity=entity,
            entity_id=str(entity_id),
            before_after_summary=change_details,
            timestamp_iso=ts_str,
        )
        recalculated_hash = compute_entry_hash(prev_hash, canonical_json)

        if entry_hash != recalculated_hash:
            return {
                "valid": False,
                "entries_checked": idx,
                "first_broken_entry_id": display_id,
                "head_hash": expected_prev,
                "failure_reason": f"Corrupted content at {display_id}: stored hash '{entry_hash}' does not match computed '{recalculated_hash}'",
            }

        expected_prev = entry_hash

    return {
        "valid": True,
        "entries_checked": len(entries),
        "first_broken_entry_id": None,
        "head_hash": expected_prev,
        "failure_reason": None,
    }
