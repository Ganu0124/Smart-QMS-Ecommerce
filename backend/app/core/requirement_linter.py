"""Deterministic Requirement Linter & Clarity Scoring Engine.

Runs deterministic quality checks on SRS requirement specifications and computes
an objective Clarity Score (0 to 100) with exact highlighted trigger terms and field locations.
Does not use any external or nondeterministic AI service.
"""

import re
from typing import Dict, List, Any, Optional, Tuple

# ═══════════════════════════════════════════════════════════════════════════
# Linter Rule Definitions (Single Source of Truth for Audits & Viva)
# ═══════════════════════════════════════════════════════════════════════════

LINTER_RULES: Dict[str, Dict[str, Any]] = {
    "VAGUE_TERMS": {
        "rule_id": "VAGUE_TERMS",
        "name": "Ambiguous & Subjective Terminology",
        "severity": "Medium",
        "penalty": 10,
        "explanation": (
            "Requirement statement contains ambiguous, subjective, or open-ended terms "
            "(e.g., 'fast', 'quick', 'easy', 'user-friendly', 'intuitive', 'robust', 'flexible', "
            "'as appropriate', 'etc.', 'and so on', 'support', 'handle', 'minimal', 'maximum') "
            "that prevent objective pass/fail verification."
        ),
    },
    "UNQUANTIFIED_NON_FUNCTIONAL_TARGET": {
        "rule_id": "UNQUANTIFIED_NON_FUNCTIONAL_TARGET",
        "name": "Unquantified Non-Functional Target",
        "severity": "High",
        "penalty": 15,
        "explanation": (
            "Non-functional performance, load, latency, or availability requirements must specify explicit "
            "numeric thresholds and measurement units (e.g., 'p95 < 200ms', '99.9% uptime', '500 req/s') "
            "rather than qualitative descriptive phrases."
        ),
    },
    "COMPOUND_STATEMENT": {
        "rule_id": "COMPOUND_STATEMENT",
        "name": "Compound Multi-Behavior Statement",
        "severity": "Medium",
        "penalty": 10,
        "explanation": (
            "Requirement statement joins multiple distinct system behaviors using multiple coordinating "
            "conjunctions ('and', 'or', 'as well as'). Requirements should be atomic with one primary "
            "behavioral assertion per specification."
        ),
    },
    "MISSING_ACTOR": {
        "rule_id": "MISSING_ACTOR",
        "name": "Missing Initiating Actor",
        "severity": "High",
        "penalty": 15,
        "explanation": (
            "Requirement lacks an explicit human or system actor (e.g., 'Shopper', 'Payment Gateway Daemon', "
            "'Warehouse Operator', 'Authentication Service') responsible for initiating or executing the action."
        ),
    },
    "PASSIVE_VOICE_NO_ACTOR": {
        "rule_id": "PASSIVE_VOICE_NO_ACTOR",
        "name": "Passive Voice Without Agent",
        "severity": "Medium",
        "penalty": 10,
        "explanation": (
            "Statement uses passive voice constructions (e.g. 'shall be sent', 'is calculated', 'will be processed') "
            "without specifying the acting system component or user."
        ),
    },
    "MISSING_ACCEPTANCE_CRITERIA": {
        "rule_id": "MISSING_ACCEPTANCE_CRITERIA",
        "name": "Missing or Non-Testable Acceptance Criteria",
        "severity": "Critical",
        "penalty": 25,
        "explanation": (
            "Acceptance criteria must be documented using objectively verifiable conditions "
            "(e.g., Given-When-Then BDD format) with unambiguous assertions."
        ),
    },
    "MISSING_SOURCE": {
        "rule_id": "MISSING_SOURCE",
        "name": "Missing Traceable Requirements Source",
        "severity": "Critical",
        "penalty": 20,
        "explanation": (
            "Requirement is unsourced (violates source-required rule). Every requirement must trace directly "
            "to a registered stakeholder provider or elicitation session."
        ),
    },
    "MISSING_PAYMENT_EDGE_CASES": {
        "rule_id": "MISSING_PAYMENT_EDGE_CASES",
        "name": "Missing Payment Transaction Edge Cases",
        "severity": "High",
        "penalty": 15,
        "explanation": (
            "Financial, payment, and checkout specifications must explicitly define handling for critical edge cases: "
            "gateway timeout, network retry, duplicate submission prevention (idempotency), or refund/reversal."
        ),
    },
    "MISSING_AMOUNT_ROUNDING_CURRENCY": {
        "rule_id": "MISSING_AMOUNT_ROUNDING_CURRENCY",
        "name": "Missing Financial Rounding or Currency Rule",
        "severity": "Medium",
        "penalty": 10,
        "explanation": (
            "Requirements dealing with monetary amounts, coupons, discounts, taxes, or loyalty credits must "
            "explicitly declare the currency code (e.g., USD, EUR, ISO 4217) and mathematical rounding rule "
            "(e.g., banker's round-half-even, truncate, 2 decimal places)."
        ),
    },
}

DEFAULT_CLARITY_THRESHOLD = 70

# ═══════════════════════════════════════════════════════════════════════════
# Regex Patterns & Dictionaries
# ═══════════════════════════════════════════════════════════════════════════

VAGUE_TERMS_LIST = [
    "fast", "quick", "quickly", "easy", "easily", "user-friendly", "intuitive",
    "robust", "flexible", "as appropriate", "etc", "etc.", "and so on",
    "support", "supports", "handle", "handles", "minimal", "maximum",
    "seamless", "efficient", "state-of-the-art", "reasonable", "optimal",
]
# Precompiled word-boundary pattern for exact matches
VAGUE_PATTERN = re.compile(
    r"\b(" + "|".join(re.escape(t) for t in VAGUE_TERMS_LIST) + r")\b",
    re.IGNORECASE
)

NON_FUNCTIONAL_KEYWORDS = [
    "latency", "response time", "response", "throughput", "load",
    "availability", "uptime", "concurrency", "capacity", "performance",
    "scaling", "failover", "downtime"
]

NUMERIC_UNIT_PATTERN = re.compile(
    r"\b\d+(\.\d+)?\s*(ms|millisecond|milliseconds|s|sec|second|seconds|min|minute|minutes|"
    r"h|hour|hours|%|percent|rps|tps|req/s|requests/second|mbps|gbps|concurrent\s+users|users|rpm|items/sec)\b",
    re.IGNORECASE
)

PASSIVE_VOICE_PATTERN = re.compile(
    r"\b(shall be|must be|is|are|was|were|will be)\s+([a-z]+ed)\b",
    re.IGNORECASE
)

KNOWN_ACTORS = [
    "shopper", "customer", "buyer", "user", "guest", "admin", "administrator",
    "operator", "system", "service", "daemon", "worker", "gateway", "handler",
    "manager", "agent", "client", "checkout service", "payment service"
]

PAYMENT_TERMS = [
    "payment", "charge", "checkout", "credit card", "gateway", "transaction",
    "stripe", "adyen", "billing", "card deduction", "settlement"
]

FINANCIAL_TERMS = [
    "price", "amount", "cost", "discount", "coupon", "tax", "vat", "fee", "surcharge",
    "loyalty points", "cents", "dollars", "subtotal", "total amount", "rebate", "balance"
]

CURRENCY_PATTERN = re.compile(
    r"(\b(USD|EUR|GBP|CAD|AUD|INR|cents?|dollars?|currency|ISO\s*4217)\b|\$|€|£)",
    re.IGNORECASE
)

ROUNDING_PATTERN = re.compile(
    r"\b(round|rounding|banker'?s|half-even|round-half-to-even|truncate|truncation|"
    r"ceiling|floor|decimal places?|decimals?|exact penny|nearest cent)\b",
    re.IGNORECASE
)


# ═══════════════════════════════════════════════════════════════════════════
# Lint Evaluation Logic
# ═══════════════════════════════════════════════════════════════════════════

def get_linter_rules_catalog() -> List[Dict[str, Any]]:
    """Returns the rule definitions list for display, API, and viva documentation."""
    res = []
    for r in LINTER_RULES.values():
        item = dict(r)
        item["id"] = item.get("rule_id")
        res.append(item)
    return res


def lint_requirement(requirement_data: Dict[str, Any]) -> Dict[str, Any]:
    """
    Executes all deterministic linter rules on a requirement payload or model.
    Produces an objective Clarity Score (0 to 100), findings list, and highlighted tokens.
    """
    findings: List[Dict[str, Any]] = []
    highlighted_terms: List[Dict[str, Any]] = []

    statement = (requirement_data.get("statement") or requirement_data.get("description") or "").strip()
    description = (requirement_data.get("description") or "").strip()
    title = (requirement_data.get("title") or "").strip()
    req_type = (requirement_data.get("req_type") or "functional").strip().lower()
    acceptance_criteria = (requirement_data.get("acceptance_criteria") or "").strip()
    quantified_target = (requirement_data.get("quantified_target") or "").strip()
    actors = (requirement_data.get("use_case_actors") or "").strip()
    category = (requirement_data.get("category") or "").strip().lower()
    alternate_flows = (requirement_data.get("use_case_alternate_flows") or "").strip()
    source_ref = (
        requirement_data.get("source_reference") or
        requirement_data.get("source_provider_id") or
        requirement_data.get("source_session_id")
    )

    full_text = f"{title} {statement} {description} {acceptance_criteria} {quantified_target}".strip()

    # 1. Rule: Vague Terms
    vague_matches = []
    for match in VAGUE_PATTERN.finditer(statement):
        word = match.group(0)
        vague_matches.append(word)
        highlighted_terms.append({
            "term": word,
            "field": "statement",
            "start": match.start(),
            "end": match.end(),
            "rule_id": "VAGUE_TERMS",
            "severity": LINTER_RULES["VAGUE_TERMS"]["severity"]
        })

    if vague_matches:
        unique_vague = sorted(list(set(w.lower() for w in vague_matches)))
        findings.append({
            "rule_id": "VAGUE_TERMS",
            "rule_name": LINTER_RULES["VAGUE_TERMS"]["name"],
            "severity": LINTER_RULES["VAGUE_TERMS"]["severity"],
            "penalty": LINTER_RULES["VAGUE_TERMS"]["penalty"],
            "field": "statement",
            "exact_matches": unique_vague,
            "explanation": LINTER_RULES["VAGUE_TERMS"]["explanation"],
            "snippet": f"Detected subjective or vague terms: {', '.join(unique_vague)}"
        })

    # 2. Rule: Unquantified Non-Functional Target
    is_nfr = (req_type in ("non-functional", "non_functional", "nfr", "constraint")) or any(
        kw in full_text.lower() for kw in NON_FUNCTIONAL_KEYWORDS
    )
    if is_nfr:
        has_unit = (
            bool(NUMERIC_UNIT_PATTERN.search(statement)) or
            bool(NUMERIC_UNIT_PATTERN.search(quantified_target)) or
            bool(NUMERIC_UNIT_PATTERN.search(acceptance_criteria))
        )
        if not has_unit:
            triggered_keywords = [kw for kw in NON_FUNCTIONAL_KEYWORDS if kw in full_text.lower()]
            findings.append({
                "rule_id": "UNQUANTIFIED_NON_FUNCTIONAL_TARGET",
                "rule_name": LINTER_RULES["UNQUANTIFIED_NON_FUNCTIONAL_TARGET"]["name"],
                "severity": LINTER_RULES["UNQUANTIFIED_NON_FUNCTIONAL_TARGET"]["severity"],
                "penalty": LINTER_RULES["UNQUANTIFIED_NON_FUNCTIONAL_TARGET"]["penalty"],
                "field": "quantified_target" if not quantified_target else "statement",
                "exact_matches": triggered_keywords or ["non-functional metric"],
                "explanation": LINTER_RULES["UNQUANTIFIED_NON_FUNCTIONAL_TARGET"]["explanation"],
                "snippet": "Missing quantifiable numeric metric with unit (e.g., '< 250ms', '99.9% uptime')"
            })

    # 3. Rule: Compound Statement (Multiple Conjunctions Joining Behaviors)
    conjunction_matches = list(re.finditer(r"\b(and|or|as well as)\b", statement, re.IGNORECASE))
    if len(conjunction_matches) >= 2 or ";" in statement:
        conjunction_words = [m.group(0) for m in conjunction_matches]
        findings.append({
            "rule_id": "COMPOUND_STATEMENT",
            "rule_name": LINTER_RULES["COMPOUND_STATEMENT"]["name"],
            "severity": LINTER_RULES["COMPOUND_STATEMENT"]["severity"],
            "penalty": LINTER_RULES["COMPOUND_STATEMENT"]["penalty"],
            "field": "statement",
            "exact_matches": conjunction_words if conjunction_words else [";"],
            "explanation": LINTER_RULES["COMPOUND_STATEMENT"]["explanation"],
            "snippet": f"Statement contains {len(conjunction_matches)} coordinating conjunctions or multi-clause separators."
        })

    # 4. Rule: Missing Actor
    has_known_actor = bool(actors) or any(
        re.search(r"\b" + re.escape(act) + r"\b", full_text, re.IGNORECASE) for act in KNOWN_ACTORS
    )
    if not has_known_actor:
        findings.append({
            "rule_id": "MISSING_ACTOR",
            "rule_name": LINTER_RULES["MISSING_ACTOR"]["name"],
            "severity": LINTER_RULES["MISSING_ACTOR"]["severity"],
            "penalty": LINTER_RULES["MISSING_ACTOR"]["penalty"],
            "field": "use_case_actors" if not actors else "statement",
            "exact_matches": ["missing_actor"],
            "explanation": LINTER_RULES["MISSING_ACTOR"]["explanation"],
            "snippet": "No initiating system or human actor specified in statement or use case."
        })

    # 5. Rule: Passive Voice Without Actor
    passive_matches = list(PASSIVE_VOICE_PATTERN.finditer(statement))
    unattributed_passives = []
    for pm in passive_matches:
        full_phrase = pm.group(0)
        # Check if immediately followed by 'by <actor>'
        following_window = statement[pm.end():pm.end() + 25].lower()
        if not re.search(r"^\s+by\s+[a-z]+", following_window):
            unattributed_passives.append(full_phrase)
            highlighted_terms.append({
                "term": full_phrase,
                "field": "statement",
                "start": pm.start(),
                "end": pm.end(),
                "rule_id": "PASSIVE_VOICE_NO_ACTOR",
                "severity": LINTER_RULES["PASSIVE_VOICE_NO_ACTOR"]["severity"]
            })

    if unattributed_passives:
        findings.append({
            "rule_id": "PASSIVE_VOICE_NO_ACTOR",
            "rule_name": LINTER_RULES["PASSIVE_VOICE_NO_ACTOR"]["name"],
            "severity": LINTER_RULES["PASSIVE_VOICE_NO_ACTOR"]["severity"],
            "penalty": LINTER_RULES["PASSIVE_VOICE_NO_ACTOR"]["penalty"],
            "field": "statement",
            "exact_matches": unattributed_passives,
            "explanation": LINTER_RULES["PASSIVE_VOICE_NO_ACTOR"]["explanation"],
            "snippet": f"Passive phrasing without actor attribution: {', '.join(unattributed_passives)}"
        })

    # 6. Rule: Missing or Non-Testable Acceptance Criteria
    has_testable_criteria = (
        len(acceptance_criteria) >= 15 and
        any(k in acceptance_criteria.lower() for k in ["given", "when", "then", "shall", "guarantee", "verify", "must"])
    )
    if not has_testable_criteria:
        findings.append({
            "rule_id": "MISSING_ACCEPTANCE_CRITERIA",
            "rule_name": LINTER_RULES["MISSING_ACCEPTANCE_CRITERIA"]["name"],
            "severity": LINTER_RULES["MISSING_ACCEPTANCE_CRITERIA"]["severity"],
            "penalty": LINTER_RULES["MISSING_ACCEPTANCE_CRITERIA"]["penalty"],
            "field": "acceptance_criteria",
            "exact_matches": ["acceptance_criteria"],
            "explanation": LINTER_RULES["MISSING_ACCEPTANCE_CRITERIA"]["explanation"],
            "snippet": "Missing or non-testable acceptance criteria. Given-When-Then format required."
        })

    # 7. Rule: Missing Source (Source-Required Rule)
    if not source_ref or not str(source_ref).strip():
        findings.append({
            "rule_id": "MISSING_SOURCE",
            "rule_name": LINTER_RULES["MISSING_SOURCE"]["name"],
            "severity": LINTER_RULES["MISSING_SOURCE"]["severity"],
            "penalty": LINTER_RULES["MISSING_SOURCE"]["penalty"],
            "field": "source_reference",
            "exact_matches": ["source_reference"],
            "explanation": LINTER_RULES["MISSING_SOURCE"]["explanation"],
            "snippet": "Requirement is not linked to any elicitation provider or session."
        })

    # 8. Rule: Missing Payment Edge Cases
    is_payment = (category in ("payment", "checkout")) or any(
        pt in full_text.lower() for pt in PAYMENT_TERMS
    )
    if is_payment:
        combined_payment_text = f"{statement} {acceptance_criteria} {alternate_flows}".lower()
        missing_edge_cases = []
        if not re.search(r"\b(timeout|timed out|abort)\b", combined_payment_text):
            missing_edge_cases.append("timeout")
        if not re.search(r"\b(retry|retries|backoff|reattempt)\b", combined_payment_text):
            missing_edge_cases.append("retry")
        if not re.search(r"\b(duplicate|idempotent|idempotency)\b", combined_payment_text):
            missing_edge_cases.append("duplicate submit")
        if not re.search(r"\b(refund|reversal|chargeback|void)\b", combined_payment_text):
            missing_edge_cases.append("refund")

        if len(missing_edge_cases) >= 2:
            findings.append({
                "rule_id": "MISSING_PAYMENT_EDGE_CASES",
                "rule_name": LINTER_RULES["MISSING_PAYMENT_EDGE_CASES"]["name"],
                "severity": LINTER_RULES["MISSING_PAYMENT_EDGE_CASES"]["severity"],
                "penalty": LINTER_RULES["MISSING_PAYMENT_EDGE_CASES"]["penalty"],
                "field": "acceptance_criteria",
                "exact_matches": missing_edge_cases,
                "explanation": LINTER_RULES["MISSING_PAYMENT_EDGE_CASES"]["explanation"],
                "snippet": f"Payment specification lacks handling for edge cases: {', '.join(missing_edge_cases)}"
            })

    # 9. Rule: Missing Amount Rounding / Currency Rule
    is_financial = any(ft in full_text.lower() for ft in FINANCIAL_TERMS)
    if is_financial:
        combined_fin_text = f"{statement} {acceptance_criteria}".lower()
        has_currency = bool(CURRENCY_PATTERN.search(combined_fin_text))
        has_rounding = bool(ROUNDING_PATTERN.search(combined_fin_text))

        missing_fin_elements = []
        if not has_currency:
            missing_fin_elements.append("currency code (e.g. USD, EUR)")
        if not has_rounding:
            missing_fin_elements.append("rounding rule (e.g. round-half-even, 2 decimals)")

        if missing_fin_elements:
            matched_terms = [ft for ft in FINANCIAL_TERMS if ft in full_text.lower()]
            findings.append({
                "rule_id": "MISSING_AMOUNT_ROUNDING_CURRENCY",
                "rule_name": LINTER_RULES["MISSING_AMOUNT_ROUNDING_CURRENCY"]["name"],
                "severity": LINTER_RULES["MISSING_AMOUNT_ROUNDING_CURRENCY"]["severity"],
                "penalty": LINTER_RULES["MISSING_AMOUNT_ROUNDING_CURRENCY"]["penalty"],
                "field": "statement",
                "exact_matches": matched_terms or missing_fin_elements,
                "explanation": LINTER_RULES["MISSING_AMOUNT_ROUNDING_CURRENCY"]["explanation"],
                "snippet": f"Financial specification lacks: {', '.join(missing_fin_elements)}"
            })

    # Score calculation
    total_penalty = sum(f["penalty"] for f in findings)
    clarity_score = max(0, 100 - total_penalty)
    is_acceptable = clarity_score >= DEFAULT_CLARITY_THRESHOLD

    return {
        "clarity_score": clarity_score,
        "is_acceptable": is_acceptable,
        "threshold": DEFAULT_CLARITY_THRESHOLD,
        "findings_count": len(findings),
        "total_penalty": total_penalty,
        "penalties_total": total_penalty,
        "findings": findings,
        "highlighted_terms": highlighted_terms,
    }
