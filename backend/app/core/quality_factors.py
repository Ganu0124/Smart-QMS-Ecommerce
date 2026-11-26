"""
Quality Factors & Criteria Weighting Engine for ShopAssure QMS.
Defines McCall Quality Factors, ISO 25010 equivalents, multi-criteria scoring
(Business Impact, Problem History, Regulatory Need), and mathematical normalization.
"""

from typing import Dict, List, Any, Optional
from decimal import Decimal, ROUND_HALF_UP

# Default Criteria Weights (Stored in configuration, must sum to 1.0)
DEFAULT_CRITERIA_WEIGHTS = {
    "business_impact": 0.40,     # 40% - Impact of defect or failure on revenue and operations
    "problem_history": 0.35,     # 35% - Historical frequency of issues at this organization
    "regulatory_need": 0.25,     # 25% - PCI-DSS, statutory, and contractual compliance requirements
}

# The 11 Canonical McCall Factors with ISO 25010 Mappings and E-Commerce Calibrated Scores
DEFAULT_FACTOR_PROFILES: List[Dict[str, Any]] = [
    {
        "id": "correctness",
        "mccall_factor": "Correctness",
        "iso_25010_equivalent": "Functional Suitability (Functional Correctness & Completeness)",
        "iso_category": "Functional Suitability",
        "criteria_scores": {
            "business_impact": 5,
            "problem_history": 5,
            "regulatory_need": 4,
        },
        "justification": "Financial ledgers and order fulfillment require exact mathematical computation of cart item totals, discount promotions, and sales tax.",
        "evidence": "100% automated pricing calculation tests, invariant coupon stacking checks, and zero database price discrepancies.",
        "assurance_level": "Critical",
        "assurance_protocol": "Formal inspection plus automated tests",
    },
    {
        "id": "reliability",
        "mccall_factor": "Reliability",
        "iso_25010_equivalent": "Reliability (Fault Tolerance, Maturity, Availability)",
        "iso_category": "Reliability",
        "criteria_scores": {
            "business_impact": 5,
            "problem_history": 5,
            "regulatory_need": 4,
        },
        "justification": "Checkout and payment webhook processing must remain uninterrupted, fault-tolerant, and strictly idempotent under concurrent retries.",
        "evidence": "Distributed Redis mutex lock test suites, Chaos engineering webhook drop simulations, and 99.95% payment gateway availability telemetry.",
        "assurance_level": "Critical",
        "assurance_protocol": "Formal inspection plus automated tests",
    },
    {
        "id": "integrity",
        "mccall_factor": "Integrity",
        "iso_25010_equivalent": "Security (Confidentiality, Integrity, Non-repudiation, Authenticity)",
        "iso_category": "Security",
        "criteria_scores": {
            "business_impact": 5,
            "problem_history": 4,
            "regulatory_need": 5,
        },
        "justification": "Cardholder transaction data and the QMS evidence ledger must be tamper-proof, adhering strictly to PCI-DSS Level 1 and cryptographic immutability.",
        "evidence": "SHA-256 cryptographic audit chain validation, automated SAST vulnerability scans, and database append-only trigger enforcement.",
        "assurance_level": "Critical",
        "assurance_protocol": "Formal inspection plus automated tests",
    },
    {
        "id": "interoperability",
        "mccall_factor": "Interoperability",
        "iso_25010_equivalent": "Compatibility (Interoperability & Co-existence)",
        "iso_category": "Compatibility",
        "criteria_scores": {
            "business_impact": 4,
            "problem_history": 3,
            "regulatory_need": 3,
        },
        "justification": "E-commerce platform must reliably exchange structured data with external payment gateways, courier tracking webhooks, and warehouse ERPs.",
        "evidence": "Contract-testing suites (OpenAPI / JSON Schema validation), automated integration tests, and carrier webhook delivery SLA metrics.",
        "assurance_level": "Important",
        "assurance_protocol": "Peer review",
    },
    {
        "id": "usability",
        "mccall_factor": "Usability",
        "iso_25010_equivalent": "Usability (Learnability, Operability, User Error Protection)",
        "iso_category": "Usability",
        "criteria_scores": {
            "business_impact": 4,
            "problem_history": 3,
            "regulatory_need": 2,
        },
        "justification": "Shoppers must effortlessly navigate catalog search, voucher input, and one-click checkout without friction or confusion.",
        "evidence": "WCAG 2.1 AA automated accessibility scans, user checkout conversion rate telemetry, and UX heuristic review sign-offs.",
        "assurance_level": "Important",
        "assurance_protocol": "Peer review",
    },
    {
        "id": "efficiency",
        "mccall_factor": "Efficiency",
        "iso_25010_equivalent": "Performance Efficiency (Time Behaviour & Resource Utilization)",
        "iso_category": "Performance Efficiency",
        "criteria_scores": {
            "business_impact": 4,
            "problem_history": 3,
            "regulatory_need": 2,
        },
        "justification": "High-speed page rendering, sub-second product catalog search, and sub-2-second payment authorization prevent cart abandonment.",
        "evidence": "K6 load test benchmark reports (<500ms p95 response time), APM traces, and database connection pool metrics.",
        "assurance_level": "Important",
        "assurance_protocol": "Peer review",
    },
    {
        "id": "testability",
        "mccall_factor": "Testability",
        "iso_25010_equivalent": "Maintainability (Testability sub-characteristic)",
        "iso_category": "Maintainability",
        "criteria_scores": {
            "business_impact": 3,
            "problem_history": 4,
            "regulatory_need": 2,
        },
        "justification": "All transactional flows, discount rules, and webhook handlers must be easily mockable and verifiable via automated test suites.",
        "evidence": "Code coverage metrics (>85%), mock payment gateway test harnesses, and automated pytest execution logs.",
        "assurance_level": "Important",
        "assurance_protocol": "Peer review",
    },
    {
        "id": "maintainability",
        "mccall_factor": "Maintainability",
        "iso_25010_equivalent": "Maintainability (Modularity, Modifiability, Analysability)",
        "iso_category": "Maintainability",
        "criteria_scores": {
            "business_impact": 3,
            "problem_history": 3,
            "regulatory_need": 2,
        },
        "justification": "Modular service architecture allows rapid deployment of new shipping providers and promotional campaigns without regressions.",
        "evidence": "Cyclomatic complexity reports, SonarQube technical debt ratio (<5%), and peer code review checklist sign-offs.",
        "assurance_level": "Important",
        "assurance_protocol": "Peer review",
    },
    {
        "id": "flexibility",
        "mccall_factor": "Flexibility",
        "iso_25010_equivalent": "Adaptability / Flexibility (Modifiability in Use)",
        "iso_category": "Flexibility",
        "criteria_scores": {
            "business_impact": 2,
            "problem_history": 2,
            "regulatory_need": 1,
        },
        "justification": "System accommodates new promotional mechanics and international currency formats through configuration rather than code rewrites.",
        "evidence": "Configuration-driven rule engine tests and multi-currency schema parameterization checks.",
        "assurance_level": "Supporting",
        "assurance_protocol": "Design-review check",
    },
    {
        "id": "reusability",
        "mccall_factor": "Reusability",
        "iso_25010_equivalent": "Modularity / Reusability (Reusability sub-characteristic)",
        "iso_category": "Modularity",
        "criteria_scores": {
            "business_impact": 2,
            "problem_history": 1,
            "regulatory_need": 1,
        },
        "justification": "Shared payment validation, authentication libraries, and UI component libraries can be shared across web and mobile storefronts.",
        "evidence": "Shared internal package modules and architectural dependency graph inspections.",
        "assurance_level": "Supporting",
        "assurance_protocol": "Design-review check",
    },
    {
        "id": "portability",
        "mccall_factor": "Portability",
        "iso_25010_equivalent": "Portability (Adaptability, Installability, Replaceability)",
        "iso_category": "Portability",
        "criteria_scores": {
            "business_impact": 1,
            "problem_history": 1,
            "regulatory_need": 1,
        },
        "justification": "Containerized deployment runs reliably across standard Linux cloud instances and local development environments.",
        "evidence": "Docker container build verification, environment variable configuration checks, and automated health endpoints.",
        "assurance_level": "Supporting",
        "assurance_protocol": "Design-review check",
    },
]


def calculate_factor_weights(
    custom_scores: Optional[Dict[str, Dict[str, int]]] = None,
    criteria_weights: Optional[Dict[str, float]] = None
) -> Dict[str, Any]:
    """
    Computes McCall & ISO 25010 quality factor weights based on stated criteria scores (1-5):
    - business_impact (default weight 40%)
    - problem_history (default weight 35%)
    - regulatory_need (default weight 25%)

    Normalizes weights so they strictly sum to 1.0000 (100.00%) and provides transparent
    arithmetic expressions for UI rendering and governance documentation.
    """
    weights_config = criteria_weights or DEFAULT_CRITERIA_WEIGHTS.copy()
    
    # Validate criteria weights sum to ~1.0
    total_criteria_weight = sum(weights_config.values())
    if total_criteria_weight <= 0:
        weights_config = DEFAULT_CRITERIA_WEIGHTS.copy()
        total_criteria_weight = 1.0

    w_impact = weights_config.get("business_impact", 0.40)
    w_history = weights_config.get("problem_history", 0.35)
    w_reg = weights_config.get("regulatory_need", 0.25)

    factors_evaluated: List[Dict[str, Any]] = []
    total_raw_score = 0.0

    # 1. Evaluate Raw Score for Each Factor
    for profile in DEFAULT_FACTOR_PROFILES:
        factor_id = profile["id"]
        scores = custom_scores.get(factor_id, {}) if custom_scores else {}
        
        # Merge scores (fallback to profile defaults, clamp 1 to 5)
        impact = max(1, min(5, int(scores.get("business_impact", profile["criteria_scores"]["business_impact"]))))
        history = max(1, min(5, int(scores.get("problem_history", profile["criteria_scores"]["problem_history"]))))
        regulatory = max(1, min(5, int(scores.get("regulatory_need", profile["criteria_scores"]["regulatory_need"]))))

        # Compute raw weighted score
        raw_score = round((impact * w_impact) + (history * w_history) + (regulatory * w_reg), 4)
        total_raw_score += raw_score

        factors_evaluated.append({
            "id": factor_id,
            "mccall_factor": profile["mccall_factor"],
            "iso_25010_equivalent": profile["iso_25010_equivalent"],
            "iso_category": profile["iso_category"],
            "criteria_scores": {
                "business_impact": impact,
                "problem_history": history,
                "regulatory_need": regulatory,
            },
            "raw_score": raw_score,
            "raw_arithmetic": f"({impact} × {w_impact:.2f}) + ({history} × {w_history:.2f}) + ({regulatory} × {w_reg:.2f}) = {raw_score:.2f}",
            "justification": profile["justification"],
            "evidence": profile["evidence"],
            "assurance_level": profile["assurance_level"],
            "assurance_protocol": profile["assurance_protocol"],
        })

    # 2. Sort Factors Descending by Raw Score
    factors_evaluated.sort(key=lambda x: x["raw_score"], reverse=True)

    # 3. Compute Normalized Weights Summing Exactly to 1.0000
    accumulated_weight = 0.0
    for idx, f in enumerate(factors_evaluated):
        if total_raw_score > 0:
            norm_w = round(f["raw_score"] / total_raw_score, 4)
        else:
            norm_w = round(1.0 / len(factors_evaluated), 4)
        
        f["weight"] = norm_w
        f["weight_percentage"] = round(norm_w * 100, 2)
        f["rank"] = idx + 1
        f["normalized_arithmetic"] = f"{f['raw_score']:.2f} / {total_raw_score:.2f} = {norm_w:.4f} ({f['weight_percentage']}%)"
        accumulated_weight += norm_w

    # Adjust rounding residual to guarantee exact 1.0000 sum
    residual = round(1.0000 - accumulated_weight, 4)
    if residual != 0.0 and len(factors_evaluated) > 0:
        factors_evaluated[0]["weight"] = round(factors_evaluated[0]["weight"] + residual, 4)
        factors_evaluated[0]["weight_percentage"] = round(factors_evaluated[0]["weight"] * 100, 2)

    total_weight = round(sum(f["weight"] for f in factors_evaluated), 4)

    return {
        "criteria_weights": {
            "business_impact": w_impact,
            "problem_history": w_history,
            "regulatory_need": w_reg,
        },
        "criteria_weights_explanation": (
            f"Weights: Business Impact ({w_impact*100:.0f}%), "
            f"Problem History ({w_history*100:.0f}%), "
            f"Regulatory Need ({w_reg*100:.0f}%)"
        ),
        "total_raw_score": round(total_raw_score, 4),
        "total_weight": total_weight,
        "total_weight_percentage": round(total_weight * 100, 2),
        "factors_count": len(factors_evaluated),
        "factors": factors_evaluated,
    }
