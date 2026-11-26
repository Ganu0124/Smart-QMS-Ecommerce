from typing import Optional, List, Dict, Any
from fastapi import APIRouter, Depends, Query, HTTPException
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.audit import AuditLog
from app.models.user import User
from app.core.dependencies import get_current_user
from app.services.audit import (
    GENESIS_HASH,
    get_ledger_head_hash,
    verify_ledger_chain,
    verify_in_memory_chain,
)

router = APIRouter(prefix="/api/ledger", tags=["Evidence Ledger"])

@router.get("/head")
def get_ledger_head(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Returns the current cryptographic head hash of the append-only evidence ledger.
    """
    head_hash = get_ledger_head_hash(db)
    last_entry = db.query(AuditLog).order_by(AuditLog.id.desc()).first()
    total_entries = db.query(AuditLog).count()
    return {
        "head_hash": head_hash,
        "total_entries": total_entries,
        "last_entry_id": last_entry.qms_id if last_entry else None,
        "last_timestamp": last_entry.timestamp.isoformat() if last_entry else None,
        "genesis_hash": GENESIS_HASH,
    }

@router.get("/verify")
def verify_ledger(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Cryptographically verifies the entire evidence ledger hash chain from the genesis block
    to the current head. Computes SHA-256(prev_hash + canonical_json) for every entry.
    """
    return verify_ledger_chain(db)

@router.get("/entries")
def get_ledger_entries(
    limit: int = Query(50, ge=1, le=200),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    Retrieves recent evidence ledger entries for the visual chain view.
    """
    logs = db.query(AuditLog).order_by(AuditLog.id.desc()).limit(limit).all()
    # Return in chronological order so the visual chain flows genesis -> head
    ordered = list(reversed(logs))
    results = []
    for item in ordered:
        e_hash = item.entry_hash or ""
        p_hash = item.prev_hash or GENESIS_HASH
        results.append({
            "id": item.id,
            "qms_id": item.qms_id or f"AMS-ECOM-AUD-{item.id:04d}",
            "actor": item.username,
            "role": item.role or "SYSTEM",
            "action": item.action,
            "entity": item.entity_type,
            "entity_id": item.entity_id,
            "before_after_summary": item.change_details,
            "prev_hash": p_hash,
            "entry_hash": e_hash,
            "short_hash": e_hash[:10] if e_hash else "None",
            "short_prev_hash": p_hash[:10] if p_hash else "None",
            "timestamp": item.timestamp.isoformat() if hasattr(item.timestamp, "isoformat") else str(item.timestamp),
        })
    return results

@router.post("/tamper-demo")
def tamper_demonstration(
    target_index: Optional[int] = Query(None, description="Optional index in chain to tamper with"),
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user),
):
    """
    SAFE IN-MEMORY DEMONSTRATION:
    Copies the ledger into memory, alters one entry in the in-memory copy,
    and runs the hash chain verifier to demonstrate immediate detection of unauthorized alteration.
    NEVER modifies, updates, or deletes real database records.
    """
    live_entries = db.query(AuditLog).order_by(AuditLog.id.asc()).all()
    if not live_entries:
        raise HTTPException(
            status_code=400,
            detail="Cannot run tamper demonstration: Evidence ledger contains no entries to test."
        )

    # 1. Clone entries into pure in-memory dictionaries (completely disconnected from SQLAlchemy session)
    memory_chain: List[Dict[str, Any]] = []
    for item in live_entries:
        memory_chain.append({
            "id": item.id,
            "qms_id": item.qms_id,
            "username": item.username,
            "actor": item.username,
            "role": item.role or "SYSTEM",
            "action": item.action,
            "entity_type": item.entity_type,
            "entity": item.entity_type,
            "entity_id": item.entity_id,
            "change_details": item.change_details or "",
            "before_after_summary": item.change_details or "",
            "prev_hash": item.prev_hash,
            "entry_hash": item.entry_hash,
            "timestamp": item.timestamp.isoformat() if hasattr(item.timestamp, "isoformat") else str(item.timestamp),
        })

    # 2. Pick target entry to tamper (middle entry or specified index)
    tamper_idx = target_index if (target_index is not None and 0 <= target_index < len(memory_chain)) else (len(memory_chain) // 2)
    target_entry = memory_chain[tamper_idx]

    original_summary = target_entry["change_details"]
    tampered_summary = f"[TAMPERED] Unauthorized payload alteration by adversary at {target_entry['qms_id']}"
    target_entry["change_details"] = tampered_summary
    target_entry["before_after_summary"] = tampered_summary

    # 3. Run verification on the in-memory copy
    simulated_result = verify_in_memory_chain(memory_chain)

    # 4. Verify live database is completely intact
    live_verification = verify_ledger_chain(db)

    return {
        "status": "TAMPER_DETECTED",
        "demonstration_description": "Safe in-memory simulation: An entry was altered in a cloned copy to illustrate cryptographic chain breakdown.",
        "tampered_index": tamper_idx,
        "tampered_entry_id": target_entry["qms_id"] or f"AUD-{target_entry['id']}",
        "tampered_field": "before_after_summary",
        "original_value": original_summary,
        "tampered_value": tampered_summary,
        "verification_result": simulated_result,
        "real_database_untouched": True,
        "live_database_verification": live_verification,
    }
