"""
Central Defect Taxonomy and Engineering Configuration for ShopAssure QMS.
Defines two-level classification for transaction defects, e-commerce severity criteria,
lifecycle phases, suggest helpers, CAPA definitions, and DRE calculations.
"""

from typing import Optional, Dict, Any, List

CATEGORIES = [
    "transaction",
    "functional",
    "security",
    "performance",
    "data_integrity",
    "usability",
    "requirements",
    "design",
    "testing",
    "documentation",
]

# Sub-type definitions with meanings, typical root causes, and standard CAPA actions
SUB_TYPES: Dict[str, Dict[str, Any]] = {
    "TXN-DUP": {
        "code": "TXN-DUP",
        "category": "transaction",
        "name": "Duplicate transaction",
        "meaning": "Customer charged or order created more than once (double click, retry, webhook replay)",
        "root_cause": "Missing idempotency key or unique constraint",
        "corrective_action": "Add an idempotency key and unique order constraint; void or refund duplicate charges",
        "preventive_action": "Add duplicate-submit and webhook-replay cases to the design checklist and regression suite",
        "keywords": ["duplicate", "charged twice", "double charge", "double billing", "retry race", "webhook replay", "replay", "idempotency", "concurrent charge"],
    },
    "TXN-FAIL": {
        "code": "TXN-FAIL",
        "category": "transaction",
        "name": "Failed or lost transaction",
        "meaning": "Payment captured but no order, or order created but payment lost",
        "root_cause": "No atomic handling, compensation or reconciliation",
        "corrective_action": "Fix the failing step and refund or complete affected orders",
        "preventive_action": "Daily payment-to-order reconciliation and an atomic-handling design checklist item",
        "keywords": ["lost transaction", "no order", "payment lost", "captured but", "timeout", "reconciliation", "atomic", "compensation", "unsettled"],
    },
    "TXN-AMT": {
        "code": "TXN-AMT",
        "category": "transaction",
        "name": "Amount calculation",
        "meaning": "Wrong total from price, tax, shipping, discount, currency or rounding",
        "root_cause": "Rounding and promotion rules unspecified or untested",
        "corrective_action": "Fix the calculation and recompute affected orders",
        "preventive_action": "Specify rounding and promotion rules in requirements and add property-based tests",
        "keywords": ["total", "tax", "coupon", "discount", "currency", "rounding", "amount", "shipping fee", "pricing discrepancy", "cents mismatch"],
    },
    "TXN-STATE": {
        "code": "TXN-STATE",
        "category": "transaction",
        "name": "Order or payment state",
        "meaning": "Invalid state transition (for example shipped while payment pending)",
        "root_cause": "State machine not designed or enforced",
        "corrective_action": "Repair invalid transitions and stuck orders",
        "preventive_action": "Formal state machine reviewed at every design baseline",
        "keywords": ["shipped while pending", "state transition", "invalid state", "stuck order", "state machine", "status desync", "order state"],
    },
    "TXN-INV": {
        "code": "TXN-INV",
        "category": "transaction",
        "name": "Inventory or cart",
        "meaning": "Out-of-stock item sold, cart loses items, stale stock",
        "root_cause": "No reservation or concurrency control",
        "corrective_action": "Fix the race condition and restore counts",
        "preventive_action": "Reservation design review and concurrent-checkout load tests",
        "keywords": ["stock", "out of stock", "oversell", "inventory", "cart loses", "stale stock", "reservation", "concurrency lock", "flash sale"],
    },
    "DAT-PROD": {
        "code": "DAT-PROD",
        "category": "data_integrity",
        "name": "Product information",
        "meaning": "Wrong title, price, image, variant shown",
        "root_cause": "Catalog sync desync or untyped product payload",
        "corrective_action": "Correct catalog database entry and purge product cache",
        "preventive_action": "Automated product feed schema validation and visual regression checks",
        "keywords": ["wrong title", "product info", "variant", "image", "catalog", "stale price", "product title", "wrong variant"],
    },
    "DLV": {
        "code": "DLV",
        "category": "functional",
        "name": "Delivery tracking",
        "meaning": "Missing, delayed or corrupted courier tracking update or webhook",
        "root_cause": "Courier webhook payload changes or unhandled delivery exception states",
        "corrective_action": "Re-query carrier API and backfill tracking milestones",
        "preventive_action": "Carrier integration contract tests and webhook dead-letter queues",
        "keywords": ["delivery", "tracking", "courier", "shipping status", "carrier", "fulfillment", "shipment tracking"],
    },
    "REQ": {
        "code": "REQ",
        "category": "requirements",
        "name": "Requirement defect",
        "meaning": "Ambiguous, missing, contradictory, or non-testable requirement missed during review",
        "root_cause": "Incomplete elicitation or checklist verification bypassed",
        "corrective_action": "Revise requirement specification, baseline new SRS version, and re-review",
        "preventive_action": "Strict 10-point requirements review checklist and automated clarity linter gating",
        "keywords": ["vague requirement", "ambiguous", "missing requirement", "contradiction", "untestable", "srs omission", "scope creep"],
    },
    "SEC": {
        "code": "SEC",
        "category": "security",
        "name": "Security vulnerability",
        "meaning": "Plaintext credentials, token leak, unauthorized access, or missing CSRF/XSS controls",
        "root_cause": "Missing security review or untested authentication boundary",
        "corrective_action": "Rotate compromised credentials, apply authentication guard, and deploy hotfix",
        "preventive_action": "Automated SAST/DAST checks, PCI-DSS compliance audit, and mandatory threat model design review",
        "keywords": ["vulnerability", "token leak", "plaintext", "injection", "csrf", "xss", "unauthorized", "privilege escalation", "pci-dss", "credentials"],
    },
    "UX": {
        "code": "UX",
        "category": "usability",
        "name": "Usability flaw",
        "meaning": "Confusing checkout interaction, deceptive button states, or unreadable mobile layout",
        "root_cause": "Missing UX prototype walkthrough and accessibility guideline non-conformance",
        "corrective_action": "Redesign checkout step UI, update responsive CSS, and clarify CTA labels",
        "preventive_action": "Customer prototype walkthrough and automated WCAG 2.1 accessibility linting",
        "keywords": ["confusing", "unreadable", "ui misalignment", "accessibility", "mobile layout", "button state", "checkout friction", "wcag"],
    },
}

# Transaction specific sub-types
TRANSACTION_SUBTYPES = {k: v for k, v in SUB_TYPES.items() if v["category"] == "transaction"}

SEVERITIES = {
    "critical": {
        "level": "critical",
        "weight": 10,
        "definition": "Money lost, duplicated or mischarged, customer data exposed, or checkout completely unavailable",
        "blocks_release": True,
    },
    "high": {
        "level": "high",
        "weight": 5,
        "definition": "Major checkout feature broken without workaround, payment failure for specific payment method, or stock lock failure",
        "blocks_release": True, # if open in transaction group or > 2 overall
    },
    "medium": {
        "level": "medium",
        "weight": 2,
        "definition": "Non-critical feature defect, calculation edge case with workaround, or localized UI misalignment",
        "blocks_release": False,
    },
    "low": {
        "level": "low",
        "weight": 1,
        "definition": "Minor cosmetic discrepancy, non-functional styling flaw, or typographical error",
        "blocks_release": False,
    },
}

SEVERITY_WEIGHTS = {k: v["weight"] for k, v in SEVERITIES.items()}

PHASES = ["Requirements", "Design", "Code", "Test", "UAT", "Production"]

PRE_RELEASE_PHASES = {"Requirements", "Design", "Code", "Test"}
POST_RELEASE_PHASES = {"UAT", "Production"}

STATUS_LIFECYCLE = ["open", "in_progress", "fixed", "verified", "closed"]


def suggest_subtypes(text: str) -> List[Dict[str, Any]]:
    """
    Suggests matching defect sub-types based on keywords in title or description.
    Returns list of matching sub-type entries sorted by match score.
    """
    if not text:
        return []
    
    lowered = text.lower()
    matches = []
    for code, info in SUB_TYPES.items():
        matched_keywords = [kw for kw in info["keywords"] if kw in lowered]
        if matched_keywords:
            score = len(matched_keywords)
            # Extra weight if code or name is explicitly mentioned
            if code.lower() in lowered or info["name"].lower() in lowered:
                score += 3
            matches.append({
                "code": code,
                "sub_type": code,
                "name": info["name"],
                "category": info["category"],
                "score": score,
                "matched_keywords": matched_keywords,
                "meaning": info["meaning"],
                "typical_root_cause": info["root_cause"],
                "corrective_action": info["corrective_action"],
                "preventive_action": info["preventive_action"],
            })
    
    matches.sort(key=lambda x: x["score"], reverse=True)
    return matches


def calculate_dre(defects: List[Any]) -> float:
    """
    Computes Defect Removal Efficiency:
    DRE = (Defects detected before UAT) / (Total Defects) * 100
    Pre-UAT detection phases: Requirements, Design, Code, Test.
    Post detection phases: UAT, Production.
    """
    if not defects:
        return 100.0
    
    pre_count = 0
    total = len(defects)
    for d in defects:
        if isinstance(d, dict):
            phase = d.get("phase_detected") or "Test"
            is_leakage = d.get("is_production_leakage", 0)
        else:
            phase = getattr(d, "phase_detected", None) or "Test"
            is_leakage = getattr(d, "is_production_leakage", 0)
            
        if phase in PRE_RELEASE_PHASES:
            pre_count += 1
        elif is_leakage == 0 and phase not in POST_RELEASE_PHASES:
            pre_count += 1
    
    return round((pre_count / total) * 100.0, 1)


def calculate_capa_ranking(defects: List[Any]) -> List[Dict[str, Any]]:
    """
    Ranks sub-types by severity-weighted defect count:
    Weights: Critical = 10, High = 5, Medium = 2, Low = 1.
    """
    subtype_stats: Dict[str, Dict[str, Any]] = {}
    for code, info in SUB_TYPES.items():
        subtype_stats[code] = {
            "code": code,
            "sub_type": code,
            "name": info["name"],
            "category": info["category"],
            "count": 0,
            "total_defects": 0,
            "critical_count": 0,
            "high_count": 0,
            "medium_count": 0,
            "low_count": 0,
            "severity_weighted_score": 0,
            "weighted_points": 0,
            "open_count": 0,
            "typical_root_cause": info["root_cause"],
            "root_cause": info["root_cause"],
            "corrective_action": info["corrective_action"],
            "preventive_action": info["preventive_action"],
        }
    
    for d in defects:
        if isinstance(d, dict):
            code = d.get("sub_type")
            cat = d.get("category", "")
            sev = (d.get("severity", "") or "medium").lower()
            status_val = (d.get("status", "") or "open").lower()
        else:
            code = getattr(d, "sub_type", None)
            cat = getattr(d, "category", "")
            sev = (getattr(d, "severity", "") or "medium").lower()
            status_val = (getattr(d, "status", "") or "open").lower()

        # Normalize legacy payment_transaction
        if not code and cat in ("payment_transaction", "transaction"):
            code = "TXN-DUP"
        
        if code and code in subtype_stats:
            stats = subtype_stats[code]
            stats["total_defects"] += 1
            stats["count"] += 1
            weight = SEVERITIES.get(sev, {}).get("weight", 2)
            stats["severity_weighted_score"] += weight
            stats["weighted_points"] += weight
            
            if sev == "critical":
                stats["critical_count"] += 1
            elif sev == "high":
                stats["high_count"] += 1
            elif sev == "medium":
                stats["medium_count"] += 1
            else:
                stats["low_count"] += 1
                
            if status_val != "closed":
                stats["open_count"] += 1

    ranking = list(subtype_stats.values())
    ranking.sort(key=lambda x: (x["weighted_points"], x["total_defects"]), reverse=True)
    return ranking


def calculate_injected_vs_detected_matrix(defects: List[Any]) -> Dict[str, Any]:
    """Computes 6x6 matrix of Phase Injected vs Phase Detected."""
    matrix = {p_inj: {p_det: 0 for p_det in PHASES} for p_inj in PHASES}
    total = len(defects)
    contained = 0
    escaped = 0

    for d in defects:
        if isinstance(d, dict):
            inj = d.get("phase_injected") or "Code"
            det = d.get("phase_detected") or "Test"
        else:
            inj = getattr(d, "phase_injected", None) or "Code"
            det = getattr(d, "phase_detected", None) or "Test"

        if inj not in PHASES:
            inj = "Code"
        if det not in PHASES:
            det = "Test"

        matrix[inj][det] += 1
        if inj == det:
            contained += 1
        else:
            escaped += 1

    containment_rate = round((contained / total * 100.0), 1) if total > 0 else 0.0
    return {
        "phases": PHASES,
        "matrix": matrix,
        "total_defects": total,
        "contained_defects": contained,
        "escaped_defects": escaped,
        "containment_rate_percentage": containment_rate
    }


def calculate_phase_containment(defects: List[Any]) -> Dict[str, Any]:
    """Signature Add-on 7.1: Phase containment metrics and escape distance heat map."""
    phase_stats = {
        p: {
            "phase": p,
            "injected_count": 0,
            "detected_count": 0,
            "contained_count": 0,
            "escaped_count": 0,
            "containment_percentage": 0.0
        } for p in PHASES
    }

    distance_distribution = {i: 0 for i in range(len(PHASES))}
    heat_map = []

    for d in defects:
        if isinstance(d, dict):
            inj = d.get("phase_injected") or "Code"
            det = d.get("phase_detected") or "Test"
            code = d.get("defect_code") or d.get("qms_id")
        else:
            inj = getattr(d, "phase_injected", None) or "Code"
            det = getattr(d, "phase_detected", None) or "Test"
            code = getattr(d, "defect_code", None) or getattr(d, "qms_id", "DEF")

        if inj not in PHASES:
            inj = "Code"
        if det not in PHASES:
            det = "Test"

        idx_inj = PHASES.index(inj)
        idx_det = PHASES.index(det)

        phase_stats[inj]["injected_count"] += 1
        phase_stats[det]["detected_count"] += 1

        dist = max(0, idx_det - idx_inj)
        distance_distribution[dist] += 1

        if idx_inj == idx_det:
            phase_stats[inj]["contained_count"] += 1
        else:
            phase_stats[inj]["escaped_count"] += 1

        heat_map.append({
            "defect_code": code,
            "injected": inj,
            "detected": det,
            "distance": dist
        })

    for p, stats in phase_stats.items():
        inj_cnt = stats["injected_count"]
        cnt_cnt = stats["contained_count"]
        stats["containment_percentage"] = round((cnt_cnt / inj_cnt * 100.0), 1) if inj_cnt > 0 else 0.0

    contained_total = sum(s["contained_count"] for s in phase_stats.values())
    overall_pct = round((contained_total / len(defects) * 100.0), 1) if defects else 0.0

    return {
        "phases": PHASES,
        "by_phase": list(phase_stats.values()),
        "phase_metrics": list(phase_stats.values()),
        "escape_distance_distribution": distance_distribution,
        "total_defects": len(defects),
        "overall_containment_pct": overall_pct,
        "heat_map": heat_map
    }


DEFAULT_PHASE_MULTIPLIERS = {
    "Requirements": 1.0,
    "Design": 3.0,
    "Code": 5.0,
    "Test": 10.0,
    "UAT": 30.0,
    "Production": 100.0
}

def calculate_cost_of_delay(defects: List[Any], multipliers: Dict[str, float] = None) -> Dict[str, Any]:
    """Signature Add-on 7.2: Configurable relative multiplier cost of delay model."""
    mults = multipliers or DEFAULT_PHASE_MULTIPLIERS
    actual_effort = 0.0
    optimal_effort = 0.0
    breakdown = []

    for d in defects:
        if isinstance(d, dict):
            code = d.get("defect_code") or d.get("qms_id")
            title = d.get("title", "")
            inj = d.get("phase_injected") or "Code"
            det = d.get("phase_detected") or "Test"
        else:
            code = getattr(d, "defect_code", None) or getattr(d, "qms_id", "DEF")
            title = getattr(d, "title", "")
            inj = getattr(d, "phase_injected", None) or "Code"
            det = getattr(d, "phase_detected", None) or "Test"

        m_inj = mults.get(inj, 1.0)
        m_det = mults.get(det, 10.0)

        actual_effort += m_det
        optimal_effort += m_inj
        avoidable = max(0.0, m_det - m_inj)

        breakdown.append({
            "defect_code": code,
            "title": title,
            "phase_injected": inj,
            "phase_detected": det,
            "detection_multiplier": m_det,
            "injection_multiplier": m_inj,
            "avoidable_delay_effort": avoidable
        })

    avoidable_total = max(0.0, actual_effort - optimal_effort)
    ratio = round(actual_effort / optimal_effort, 2) if optimal_effort > 0 else 1.0

    return {
        "multipliers": mults,
        "illustrative_assumptions_label": "Illustrative relative multipliers based on standard cost-of-change curve",
        "phase_breakdown": breakdown,
        "total_relative_effort_units": round(actual_effort, 1),
        "actual_relative_effort_units": round(actual_effort, 1),
        "optimal_relative_effort_units": round(optimal_effort, 1),
        "avoidable_delay_effort_units": round(avoidable_total, 1),
        "extra_effort_from_escapes": round(avoidable_total, 1),
        "delay_multiplier_ratio": ratio,
        "compliance_note": "Illustrative relative effort units under standard Barry Boehm cost-of-change curve assumptions; not measured financial currency.",
        "breakdown": breakdown
    }


def calculate_pattern_miner(defects: List[Any], non_conformances: List[Any] = None) -> List[Dict[str, Any]]:
    """Signature Add-on 7.3: Groups defects and non-conformances by root cause, sub-type and phase."""
    clusters: Dict[str, Dict[str, Any]] = {}

    for d in defects:
        if isinstance(d, dict):
            rc = (d.get("root_cause") or "").strip()
            sub = d.get("sub_type") or d.get("category", "functional")
            inj = d.get("phase_injected") or "Code"
            sev = (d.get("severity") or "medium").lower()
            code = d.get("defect_code") or d.get("qms_id")
        else:
            rc = (getattr(d, "root_cause", None) or "").strip()
            sub = getattr(d, "sub_type", None) or getattr(d, "category", "functional")
            inj = getattr(d, "phase_injected", None) or "Code"
            sev = (getattr(d, "severity", None) or "medium").lower()
            code = getattr(d, "defect_code", None) or getattr(d, "qms_id", "DEF")

        if not rc:
            sub_info = SUB_TYPES.get(sub, {})
            rc = sub_info.get("root_cause", "Process or implementation defect")

        cluster_key = f"{sub}::{rc}::{inj}"
        if cluster_key not in clusters:
            sub_info = SUB_TYPES.get(sub, {})
            clusters[cluster_key] = {
                "cluster_key": cluster_key,
                "sub_type": sub,
                "systemic_root_cause": rc,
                "phase_injected": inj,
                "defect_count": 0,
                "weighted_score": 0,
                "defects": [],
                "proposed_preventive_action": sub_info.get("preventive_action", "Implement automated regression tests and review checklist"),
                "proposed_checklist_item": f"Checklist item: Verify {sub_info.get('name', sub)} prevention",
                "preventable_defects_count": 0
            }

        c = clusters[cluster_key]
        c["defect_count"] += 1
        c["preventable_defects_count"] += 1
        w = SEVERITIES.get(sev, {}).get("weight", 2)
        c["weighted_score"] += w
        c["defects"].append(code)

    ranked = list(clusters.values())
    ranked.sort(key=lambda x: (x["weighted_score"], x["defect_count"]), reverse=True)
    return ranked
