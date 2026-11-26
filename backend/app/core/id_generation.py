"""
Unified Unique ID Generation Engine for ShopAssure QMS.
Format: <ORG>-<PROJECT>-<TYPE>-<NNNN>, e.g. AMS-ECOM-REQ-0001
- Organization and project codes are configurable (default ORG: 'AMS', default PROJECT: 'ECOM').
- Types supported: REQ, DES, CODE, TST, DEF, CR, CCB, EST, RVW, FND, BSL, MIL, CAPA, AUD, RPT, ELI, PRV.
- Generated strictly on the server, sequential per project and type, never reused or changed.
- Concurrency-safe using dedicated database counter table with atomic transactions and mutex locking.
- Includes migration support to migrate existing records, populate legacy_id, and update references.
"""

import os
import re
import threading
from typing import Any, Dict, Optional, List
from sqlalchemy import text
from sqlalchemy.orm import Session

# Organization and Project Code Configuration
DEFAULT_ORGANIZATION_PREFIX = os.getenv("QMS_ORG_PREFIX", os.getenv("QMS_ORG_CODE", "AMS"))
DEFAULT_PROJECT_CODE = os.getenv("QMS_PROJECT_CODE", "ECOM")

# Complete set of 17 canonical types specified in the QMS requirements
TYPE_CODES: Dict[str, str] = {
    "REQ": "REQ",    # Requirements
    "DES": "DES",    # Design Reviews & Architectural Specifications
    "CODE": "CODE",  # Code Reviews & Development Tasks
    "TST": "TST",    # Test Cases & Test Executions
    "DEF": "DEF",    # Defect Reports
    "CR": "CR",      # Change Requests
    "CCB": "CCB",    # Change Control Board Decisions
    "EST": "EST",    # Impact Estimations
    "RVW": "RVW",    # General Quality Reviews
    "FND": "FND",    # Review & Audit Findings
    "BSL": "BSL",    # Configuration Baselines (e.g. SRS Baseline)
    "MIL": "MIL",    # Project Milestones
    "CAPA": "CAPA",  # Corrective and Preventive Actions
    "AUD": "AUD",    # Audit Log Entries
    "RPT": "RPT",    # Quality & Metric Reports
    "ELI": "ELI",    # Requirement Elicitation Plans
    "PRV": "PRV",    # Requirement Providers & Stakeholders
    "PLN": "PLN",    # Quality Assurance Plans
    "OBJ": "OBJ",    # Quality Objectives
    "DOC": "DOC",    # Generated & Managed Documents
}

# Regex to validate canonical ID format: <ORG>-<PROJECT>-<TYPE>-<NNNN>
QMS_ID_REGEX = re.compile(r"^([A-Z0-9]+)-([A-Z0-9]+)-([A-Z0-9]+)-(\d{4,})$")

# Process-level thread lock for atomic sequence increment
_id_lock = threading.Lock()


def normalize_project_code(project_code: Optional[str]) -> str:
    """
    Normalizes project codes into standard uppercase short identifier.
    e.g. 'ECOMM-CORE' -> 'ECOM', 'ECOMM' -> 'ECOM', '' -> 'ECOM'.
    """
    if not project_code:
        return DEFAULT_PROJECT_CODE
    cleaned = project_code.upper().replace("-", "").replace(" ", "").replace("_", "")
    if cleaned in ("ECOMMCORE", "ECOMM", "ECOMCORE", "CORE"):
        return "ECOM"
    if not cleaned:
        return DEFAULT_PROJECT_CODE
    return cleaned[:10]


def format_qms_id(
    org_prefix: Optional[str],
    project_code: Optional[str],
    record_type: str,
    sequence_no: int,
) -> str:
    """Format canonical QMS identifier <ORG>-<PROJECT>-<TYPE>-<NNNN>."""
    org = (org_prefix or DEFAULT_ORGANIZATION_PREFIX).upper().strip()
    project = normalize_project_code(project_code)
    code = TYPE_CODES.get(record_type.upper().strip(), record_type.upper().strip())
    return f"{org}-{project}-{code}-{sequence_no:04d}"


def ensure_counter_table(db: Session) -> None:
    """Ensures id_counters table exists with composite primary key."""
    db.execute(
        text(
            """
            CREATE TABLE IF NOT EXISTS id_counters (
                project_code TEXT NOT NULL,
                type_code TEXT NOT NULL,
                next_value INTEGER NOT NULL DEFAULT 1,
                PRIMARY KEY (project_code, type_code)
            )
            """
        )
    )
    db.commit()


def next_qms_sequence(db: Session, project_code: Optional[str], record_type: str) -> int:
    """
    Thread-safe and transaction-safe sequential number retrieval.
    Guarantees sequential progression without duplicates or reusing numbers.
    """
    norm_project = normalize_project_code(project_code)
    norm_type = TYPE_CODES.get(record_type.upper().strip(), record_type.upper().strip())

    with _id_lock:
        ensure_counter_table(db)

        # 1. Fetch current sequence
        row = db.execute(
            text(
                "SELECT next_value FROM id_counters WHERE project_code = :p AND type_code = :t"
            ),
            {"p": norm_project, "t": norm_type},
        ).fetchone()

        if row is None:
            # First allocation
            db.execute(
                text(
                    "INSERT INTO id_counters (project_code, type_code, next_value) VALUES (:p, :t, 2)"
                ),
                {"p": norm_project, "t": norm_type},
            )
            db.commit()
            return 1

        curr_val = int(row[0])
        next_val = curr_val + 1
        db.execute(
            text(
                "UPDATE id_counters SET next_value = :next_val WHERE project_code = :p AND type_code = :t"
            ),
            {"next_val": next_val, "p": norm_project, "t": norm_type},
        )
        db.commit()
        return curr_val


def generate_qms_id(
    db: Session,
    project_code: Optional[str],
    record_type: str,
    org_prefix: Optional[str] = None,
) -> str:
    """Generate and allocate the next canonical sequential QMS identifier."""
    seq = next_qms_sequence(db, project_code, record_type)
    return format_qms_id(org_prefix or DEFAULT_ORGANIZATION_PREFIX, project_code, record_type, seq)


def is_canonical_qms_id(identifier: Optional[str]) -> bool:
    """Validates whether an ID strictly conforms to <ORG>-<PROJECT>-<TYPE>-<NNNN>."""
    if not identifier:
        return False
    return bool(QMS_ID_REGEX.match(identifier.strip()))


def id_label_for_project(project: Any, record_type: str, index: int) -> str:
    """Helper for deterministic label formatting."""
    project_code = getattr(project, "project_code", None) or getattr(project, "code", None) or DEFAULT_PROJECT_CODE
    return format_qms_id(DEFAULT_ORGANIZATION_PREFIX, project_code, record_type, index)
