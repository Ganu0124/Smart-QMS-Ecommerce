"""Deterministic Requirement Conflict Detector Engine.

Detects candidate conflicts between requirements in an SRS repository using rule-based,
token similarity, and semantic pattern matching (without external AI dependencies).
Candidate conflicts are surfaced for Business Analysts to confirm or dismiss.
"""

import re
from typing import List, Dict, Any, Tuple, Set, Optional

STOPWORDS = {
    "the", "a", "an", "is", "are", "was", "were", "shall", "must", "should", "could",
    "will", "be", "to", "of", "and", "in", "for", "on", "with", "as", "by", "at",
    "from", "that", "this", "it", "an", "or", "system", "user"
}

# Domain subjects frequently prone to requirement conflicts in e-commerce
DOMAIN_SUBJECTS = {
    "coupon": ["coupon", "coupons", "promo", "voucher"],
    "discount": ["discount", "discounts", "markdown", "rebate"],
    "loyalty_points": ["loyalty", "points", "rewards", "point redemption"],
    "cancellation": ["cancel", "cancellation", "abort order", "void order"],
    "refund": ["refund", "refunds", "reversal", "chargeback"],
    "checkout": ["guest checkout", "checkout", "one-page checkout", "anonymous checkout"],
    "inventory_lock": ["inventory lock", "stock reservation", "stock lock", "stockout"],
    "delivery_tracking": ["delivery tracking", "carrier tracking", "shipment tracking"],
    "partial_shipment": ["partial shipment", "split order", "split fulfillment"],
    "tax_calculation": ["tax", "vat", "sales tax", "tax calculation"],
}

# Modals indicating positive permission/obligation vs negative prohibition
POSITIVE_MODALS = re.compile(
    r"\b(must|shall|allows?|enables?|permits?|requires?|accepts?|stacks?|combine|combined)\b",
    re.IGNORECASE
)
NEGATIVE_MODALS = re.compile(
    r"\b(must not|shall not|cannot|prohibits?|disallows?|blocks?|prevents?|denies?|rejects?|never|no|not allow|not permit)\b",
    re.IGNORECASE
)


def _tokenize(text: str) -> Set[str]:
    """Extracts cleaned normalized content word tokens, excluding stopwords."""
    words = re.findall(r"[a-z0-9]+(?:-[a-z0-9]+)?", text.lower())
    return {w for w in words if w not in STOPWORDS and len(w) > 2}


def _compute_jaccard_similarity(tokens_a: Set[str], tokens_b: Set[str]) -> float:
    """Computes Jaccard token overlap similarity between two token sets."""
    if not tokens_a or not tokens_b:
        return 0.0
    intersection = tokens_a.intersection(tokens_b)
    union = tokens_a.union(tokens_b)
    return len(intersection) / len(union) if union else 0.0


def _extract_numeric_targets(text: str) -> List[Tuple[str, float, str]]:
    """
    Extracts numbers with associated context or units.
    Returns [(param_key, value, unit/raw)]
    """
    results = []
    # Time durations (minutes, seconds, hours, days)
    for m in re.finditer(r"\b(\d+(?:\.\d+)?)\s*(minute|minutes|min|s|sec|second|seconds|hour|hours|days|day)\b", text, re.IGNORECASE):
        val = float(m.group(1))
        unit = m.group(2).lower()
        results.append(("duration", val, unit))

    # Percentages (e.g. 20%, 30 percent)
    for m in re.finditer(r"\b(\d+(?:\.\d+)?)\s*(%|percent)\b", text, re.IGNORECASE):
        val = float(m.group(1))
        results.append(("percentage", val, "%"))

    # Limits or caps (e.g. maximum 30, up to 3)
    for m in re.finditer(r"\b(?:maximum|up to|limit of|max)\s+(\d+(?:\.\d+)?)\b", text, re.IGNORECASE):
        val = float(m.group(1))
        results.append(("limit", val, "count"))

    return results


def _detect_subject_overlap(text_a: str, text_b: str) -> Optional[str]:
    """Finds if both texts share a known domain subject."""
    t_a = text_a.lower()
    t_b = text_b.lower()
    for subject, synonyms in DOMAIN_SUBJECTS.items():
        found_a = any(syn in t_a for syn in synonyms)
        found_b = any(syn in t_b for syn in synonyms)
        if found_a and found_b:
            return subject
    return None


def detect_candidate_conflicts(requirements: List[Dict[str, Any]]) -> List[Dict[str, Any]]:
    """
    Scans a set of requirements pairwise to find potential candidate conflicts.
    Never auto-resolves. Returns candidates with conflict type, explanation, and similarity metrics.
    """
    candidates: List[Dict[str, Any]] = []
    seen_pairs: Set[Tuple[str, str]] = set()

    n = len(requirements)
    for i in range(n):
        for j in range(i + 1, n):
            req_a = requirements[i]
            req_b = requirements[j]

            code_a = req_a.get("requirement_code") or f"REQ-{req_a.get('id')}"
            code_b = req_b.get("requirement_code") or f"REQ-{req_b.get('id')}"

            # Canonical order for deduplication
            pair_key = (min(code_a, code_b), max(code_a, code_b))
            if pair_key in seen_pairs:
                continue

            text_a = f"{req_a.get('title', '')} {req_a.get('statement', '')} {req_a.get('description', '')}".strip()
            text_b = f"{req_b.get('title', '')} {req_b.get('statement', '')} {req_b.get('description', '')}".strip()
            ac_a = req_a.get("acceptance_criteria") or ""
            ac_b = req_b.get("acceptance_criteria") or ""

            tokens_a = _tokenize(text_a)
            tokens_b = _tokenize(text_b)

            shared_subject = _detect_subject_overlap(text_a, text_b)

            # ── 1. Opposing Modal Wording on the Same Subject ──────────────
            if shared_subject:
                has_pos_a = bool(POSITIVE_MODALS.search(text_a))
                has_neg_a = bool(NEGATIVE_MODALS.search(text_a))
                has_pos_b = bool(POSITIVE_MODALS.search(text_b))
                has_neg_b = bool(NEGATIVE_MODALS.search(text_b))

                is_opposing = (has_pos_a and has_neg_b) or (has_neg_a and has_pos_b)
                if is_opposing:
                    seen_pairs.add(pair_key)
                    candidates.append({
                        "req_a_code": pair_key[0],
                        "req_b_code": pair_key[1],
                        "req_a_title": req_a.get("title") if pair_key[0] == code_a else req_b.get("title"),
                        "req_b_title": req_b.get("title") if pair_key[1] == code_b else req_a.get("title"),
                        "conflict_type": "opposing_modal",
                        "severity": "High",
                        "similarity_score": round(_compute_jaccard_similarity(tokens_a, tokens_b), 3),
                        "shared_subject": shared_subject,
                        "description": (
                            f"Opposing modal assertions on shared domain subject '{shared_subject}': "
                            f"One requirement mandates or permits behavior, while the other prohibits or blocks it."
                        )
                    })
                    continue

            # ── 2. Same Subject with Different Numeric Targets ─────────────
            if shared_subject:
                nums_a = _extract_numeric_targets(text_a)
                nums_b = _extract_numeric_targets(text_b)
                for (param_a, val_a, unit_a) in nums_a:
                    for (param_b, val_b, unit_b) in nums_b:
                        if param_a == param_b and val_a != val_b:
                            seen_pairs.add(pair_key)
                            candidates.append({
                                "req_a_code": pair_key[0],
                                "req_b_code": pair_key[1],
                                "req_a_title": req_a.get("title") if pair_key[0] == code_a else req_b.get("title"),
                                "req_b_title": req_b.get("title") if pair_key[1] == code_b else req_a.get("title"),
                                "conflict_type": "numeric_discrepancy",
                                "severity": "High",
                                "similarity_score": round(_compute_jaccard_similarity(tokens_a, tokens_b), 3),
                                "shared_subject": shared_subject,
                                "description": (
                                    f"Conflicting numeric targets on subject '{shared_subject}' ({param_a}): "
                                    f"One specifies {val_a} {unit_a} while the other specifies {val_b} {unit_b}."
                                )
                            })
                            break
                    if pair_key in seen_pairs:
                        break
                if pair_key in seen_pairs:
                    continue

            # ── 3. Mutually Exclusive Acceptance Criteria ─────────────────
            if shared_subject and ac_a and ac_b:
                ac_lower_a = ac_a.lower()
                ac_lower_b = ac_b.lower()

                # Contradictory outcome patterns
                contradictions = [
                    ("instantly refunded", "manual approval"),
                    ("allow", "deny"),
                    ("auto-cancelled", "require contact"),
                    ("success", "failure"),
                    ("applied", "rejected"),
                ]
                for c1, c2 in contradictions:
                    if (c1 in ac_lower_a and c2 in ac_lower_b) or (c2 in ac_lower_a and c1 in ac_lower_b):
                        seen_pairs.add(pair_key)
                        candidates.append({
                            "req_a_code": pair_key[0],
                            "req_b_code": pair_key[1],
                            "req_a_title": req_a.get("title") if pair_key[0] == code_a else req_b.get("title"),
                            "req_b_title": req_b.get("title") if pair_key[1] == code_b else req_a.get("title"),
                            "conflict_type": "criteria_conflict",
                            "severity": "Medium",
                            "similarity_score": round(_compute_jaccard_similarity(tokens_a, tokens_b), 3),
                            "shared_subject": shared_subject,
                            "description": (
                                f"Mutually exclusive acceptance criteria outcomes detected on subject '{shared_subject}': "
                                f"Assertions contain contradictory clauses ('{c1}' vs '{c2}')."
                            )
                        })
                        break
                if pair_key in seen_pairs:
                    continue

            # ── 4. Near-Duplicate Statements (High Token Overlap) ──────────
            jaccard = _compute_jaccard_similarity(tokens_a, tokens_b)
            if jaccard >= 0.65:
                seen_pairs.add(pair_key)
                candidates.append({
                    "req_a_code": pair_key[0],
                    "req_b_code": pair_key[1],
                    "req_a_title": req_a.get("title") if pair_key[0] == code_a else req_b.get("title"),
                    "req_b_title": req_b.get("title") if pair_key[1] == code_b else req_a.get("title"),
                    "conflict_type": "near_duplicate",
                    "severity": "Medium",
                    "similarity_score": round(jaccard, 3),
                    "shared_subject": shared_subject or "general",
                    "description": (
                        f"High token overlap ({round(jaccard * 100, 1)}%) between requirements indicates redundant "
                        f"or competing duplicate specifications authored across providers."
                    )
                })

    return candidates

