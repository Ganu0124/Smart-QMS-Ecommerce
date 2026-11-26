"""
Reviewer Independence and Reporting Line Analysis Engine for ShopAssure QMS.
Evaluates reviewer independence from the author, reporting line conflicts,
and flags artifacts reviewed solely by a single role.
"""

from typing import Dict, Any, List, Optional, Set
from app.core.roles import (
    normalize_role,
    ROLE_CEO, ROLE_CDO, ROLE_DELIVERY_HEAD, ROLE_PROJECT_MANAGER,
    ROLE_BA_TEAM, ROLE_TECHNICAL_ARCHITECT, ROLE_TEST_MANAGER,
    ROLE_CUSTOMER, ROLE_CCB_MEMBER, ROLE_DEVELOPER, ROLE_QA_LEAD,
    ROLE_TESTER, ROLE_ADMINISTRATOR
)

# Configurable Default Organizational Reporting Hierarchy (Role -> Reports To)
DEFAULT_REPORTING_HIERARCHY: Dict[str, Optional[str]] = {
    ROLE_DEVELOPER: ROLE_TECHNICAL_ARCHITECT,
    ROLE_TECHNICAL_ARCHITECT: ROLE_DELIVERY_HEAD,
    ROLE_BA_TEAM: ROLE_PROJECT_MANAGER,
    ROLE_PROJECT_MANAGER: ROLE_DELIVERY_HEAD,
    ROLE_TESTER: ROLE_QA_LEAD,
    ROLE_QA_LEAD: ROLE_TEST_MANAGER,
    ROLE_TEST_MANAGER: ROLE_DELIVERY_HEAD,
    ROLE_DELIVERY_HEAD: ROLE_CDO,
    ROLE_CDO: ROLE_CEO,
    ROLE_CCB_MEMBER: ROLE_DELIVERY_HEAD,
    ROLE_CEO: None,
    ROLE_CUSTOMER: None,  # External stakeholder
    ROLE_ADMINISTRATOR: None,
}

# Organizational Department / Functional Pillars
ROLE_DEPARTMENTS: Dict[str, str] = {
    ROLE_DEVELOPER: "Engineering",
    ROLE_TECHNICAL_ARCHITECT: "Engineering",
    ROLE_BA_TEAM: "Requirements & Product",
    ROLE_PROJECT_MANAGER: "Program Management",
    ROLE_TESTER: "Quality Assurance",
    ROLE_QA_LEAD: "Quality Assurance",
    ROLE_TEST_MANAGER: "Quality Assurance",
    ROLE_DELIVERY_HEAD: "Delivery Operations",
    ROLE_CDO: "Executive",
    ROLE_CEO: "Executive",
    ROLE_CUSTOMER: "Customer / Stakeholder",
    ROLE_CCB_MEMBER: "Governance",
    ROLE_ADMINISTRATOR: "System Administration",
}


def get_reporting_chain(role: str, hierarchy: Optional[Dict[str, Optional[str]]] = None) -> List[str]:
    """Returns the chain of superiors up to the root executive."""
    h = hierarchy or DEFAULT_REPORTING_HIERARCHY
    canonical = normalize_role(role)
    chain = []
    current = canonical
    visited = set()
    while current and current in h and h[current] and current not in visited:
        visited.add(current)
        superior = h[current]
        if superior:
            chain.append(superior)
            current = superior
        else:
            break
    return chain


def is_subordinate(potential_subordinate_role: str, supervisor_role: str,
                    hierarchy: Optional[Dict[str, Optional[str]]] = None) -> bool:
    """Returns True if potential_subordinate reports directly or indirectly to supervisor."""
    sub_canonical = normalize_role(potential_subordinate_role)
    sup_canonical = normalize_role(supervisor_role)
    if sub_canonical == sup_canonical:
        return False
    chain = get_reporting_chain(sub_canonical, hierarchy)
    return sup_canonical in chain


def evaluate_reviewer_independence(
    author_name: Optional[str] = None,
    author_role: Optional[str] = None,
    reviewers: Optional[List[Dict[str, Any]]] = None,
    moderator_name: Optional[str] = None,
    moderator_role: Optional[str] = None,
    hierarchy_override: Optional[Dict[str, Optional[str]]] = None,
) -> Dict[str, Any]:
    """
    Evaluates whether the reviewers are independent of the author and each other.
    Checks:
    1. Author Self-Review: reviewer is the author.
    2. Hierarchical Subordinate Conflict: reviewer is a subordinate of the author.
    3. Line Management Conflict: author reports to reviewer without independent 3rd party.
    4. Peer Reporting Conflict: all reviewers share the same immediate supervisor.
    5. Single-Role Review Flag: artifact reviewed only by one role.
    """
    hierarchy = hierarchy_override or DEFAULT_REPORTING_HIERARCHY
    clean_author_role = normalize_role(author_role or "") if author_role else None
    clean_author_name = (author_name or "").strip().lower()

    rev_list = reviewers or []
    if not rev_list:
        return {
            "is_independent": False,
            "independence_status": "NON_INDEPENDENT",
            "independence_score": 0.0,
            "is_single_role": False,
            "roles_involved": [],
            "conflicts": ["No reviewers assigned to this review."],
            "warnings": ["Review has no reviewers recorded."],
            "author_role": clean_author_role,
            "summary": "Non-independent: zero reviewers assigned."
        }

    conflicts: List[str] = []
    warnings: List[str] = []
    roles_set: Set[str] = set()
    departments_set: Set[str] = set()
    reviewer_names: List[str] = []

    for r in rev_list:
        r_name = str(r.get("name") or r.get("username") or "").strip()
        r_role_raw = str(r.get("role") or "")
        r_role = normalize_role(r_role_raw) if r_role_raw else "Reviewer"
        if r_name:
            reviewer_names.append(r_name)
        if r_role:
            roles_set.add(r_role)
            dept = ROLE_DEPARTMENTS.get(r_role, "General")
            departments_set.add(dept)

        # 1. Author Self-Review Check
        if clean_author_name and r_name and clean_author_name == r_name.lower():
            conflicts.append(f"Author self-review: '{r_name}' is both the author and a reviewer.")

        # 2. Subordinate reviewing supervisor check
        if clean_author_role and r_role:
            if is_subordinate(r_role, clean_author_role, hierarchy):
                conflicts.append(
                    f"Subordinate reporting conflict: Reviewer '{r_name}' ({r_role}) reports to Author ({clean_author_role})."
                )
            elif is_subordinate(clean_author_role, r_role, hierarchy) and len(rev_list) == 1:
                warnings.append(
                    f"Direct line manager sole review: Author ({clean_author_role}) reviewed only by their supervisor ({r_role})."
                )

    # 3. Peer Reporting Line Independence
    if len(roles_set) > 1:
        pass
    elif len(rev_list) > 1 and len(roles_set) == 1:
        # Multiple reviewers but all same role
        single_role_name = list(roles_set)[0]
        warnings.append(
            f"Reviewers share identical role '{single_role_name}'. Cross-department reviewer recommended."
        )

    # 4. Single-Role Flag
    is_single_role = (len(roles_set) == 1)
    if is_single_role:
        sole_role = list(roles_set)[0] if roles_set else "Unknown"
        warnings.append(f"Artifact reviewed solely by one role: {sole_role}.")

    # Cross-department check
    if clean_author_role:
        author_dept = ROLE_DEPARTMENTS.get(clean_author_role, "General")
        if departments_set and departments_set == {author_dept}:
            warnings.append(f"All reviewers belong to the author's department ({author_dept}). No cross-department peer.")

    # Calculate Independence Score (0 - 100)
    score = 100.0
    for _ in conflicts:
        score -= 50.0
    if is_single_role:
        score -= 20.0
    if any("department" in w for w in warnings):
        score -= 10.0

    score = max(0.0, min(100.0, score))

    if conflicts or score < 40.0:
        status = "NON_INDEPENDENT"
        is_independent = False
    elif score < 75.0 or is_single_role:
        status = "PARTIALLY_INDEPENDENT"
        is_independent = True  # Qualified
    else:
        status = "INDEPENDENT"
        is_independent = True

    roles_involved = sorted(list(roles_set))
    summary_parts = []
    if not is_independent or status == "NON_INDEPENDENT":
        summary_parts.append(f"Review lacks independence ({'; '.join(conflicts)}).")
    elif status == "PARTIALLY_INDEPENDENT":
        summary_parts.append(f"Partially independent ({', '.join(roles_involved)}). {'; '.join(warnings)}.")
    else:
        summary_parts.append(f"Fully independent cross-functional review ({', '.join(roles_involved)}).")

    return {
        "is_independent": is_independent,
        "independence_status": status,
        "independence_score": round(score, 1),
        "is_single_role": is_single_role,
        "roles_involved": roles_involved,
        "author_role": clean_author_role,
        "conflicts": conflicts,
        "warnings": warnings,
        "summary": " ".join(summary_parts)
    }
