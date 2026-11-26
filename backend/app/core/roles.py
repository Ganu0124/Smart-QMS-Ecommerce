"""
Data-driven Roles and Permissions Engine for ShopAssure QMS.
Defines organizational roles, canonical normalization, data-driven permissions,
and server-enforced RBAC with strict 403 authorization responses.
"""

from typing import Dict, Set, List, Optional

# Canonical role identifiers
ROLE_CEO = "CEO"
ROLE_CDO = "CDO"
ROLE_DELIVERY_HEAD = "Delivery Head"
ROLE_PROJECT_MANAGER = "Project Manager"
ROLE_BA_TEAM = "BA Team"
ROLE_TECHNICAL_ARCHITECT = "Technical Architect"
ROLE_TEST_MANAGER = "Test Manager"
ROLE_CUSTOMER = "Customer"
ROLE_CCB_MEMBER = "CCB Member"
ROLE_DEVELOPER = "Developer"
ROLE_QA_LEAD = "QA Lead"
ROLE_TESTER = "Tester"
ROLE_ADMINISTRATOR = "Administrator"

ALL_ROLES = [
    ROLE_CEO,
    ROLE_CDO,
    ROLE_DELIVERY_HEAD,
    ROLE_PROJECT_MANAGER,
    ROLE_BA_TEAM,
    ROLE_TECHNICAL_ARCHITECT,
    ROLE_TEST_MANAGER,
    ROLE_CUSTOMER,
    ROLE_CCB_MEMBER,
    ROLE_DEVELOPER,
    ROLE_QA_LEAD,
    ROLE_TESTER,
    ROLE_ADMINISTRATOR,
]

# Normalization mapping from raw string / alias to canonical role
ROLE_NORMALIZATION_MAP: Dict[str, str] = {
    # CEO
    "ceo": ROLE_CEO,
    "chief executive officer": ROLE_CEO,

    # CDO
    "cdo": ROLE_CDO,
    "chief delivery officer": ROLE_CDO,

    # Delivery Head
    "delivery_head": ROLE_DELIVERY_HEAD,
    "delivery head": ROLE_DELIVERY_HEAD,
    "deliveryhead": ROLE_DELIVERY_HEAD,

    # Project Manager
    "project manager": ROLE_PROJECT_MANAGER,
    "project_manager": ROLE_PROJECT_MANAGER,
    "pm": ROLE_PROJECT_MANAGER,

    # BA Team (Lead BA, Analysts)
    "ba team": ROLE_BA_TEAM,
    "ba_team": ROLE_BA_TEAM,
    "lead ba": ROLE_BA_TEAM,
    "lead_ba": ROLE_BA_TEAM,
    "lead business analyst": ROLE_BA_TEAM,
    "ba analyst": ROLE_BA_TEAM,
    "ba_analyst": ROLE_BA_TEAM,
    "business analyst": ROLE_BA_TEAM,
    "analyst": ROLE_BA_TEAM,

    # Technical Architect
    "technical architect": ROLE_TECHNICAL_ARCHITECT,
    "technical_architect": ROLE_TECHNICAL_ARCHITECT,
    "architect": ROLE_TECHNICAL_ARCHITECT,
    "reviewer": ROLE_TECHNICAL_ARCHITECT,

    # Test Manager
    "test manager": ROLE_TEST_MANAGER,
    "test_manager": ROLE_TEST_MANAGER,
    "qa director": ROLE_TEST_MANAGER,

    # Customer
    "customer": ROLE_CUSTOMER,
    "client": ROLE_CUSTOMER,
    "product owner": ROLE_CUSTOMER,

    # CCB Member
    "ccb member": ROLE_CCB_MEMBER,
    "ccb_member": ROLE_CCB_MEMBER,
    "ccb": ROLE_CCB_MEMBER,
    "change control board": ROLE_CCB_MEMBER,

    # Developer
    "developer": ROLE_DEVELOPER,
    "dev": ROLE_DEVELOPER,
    "software engineer": ROLE_DEVELOPER,

    # QA Lead / Quality Manager
    "qa lead": ROLE_QA_LEAD,
    "qa_lead": ROLE_QA_LEAD,
    "quality manager": ROLE_QA_LEAD,
    "quality_manager": ROLE_QA_LEAD,
    "qm": ROLE_QA_LEAD,

    # Tester
    "tester": ROLE_TESTER,
    "qa tester": ROLE_TESTER,
    "sdet": ROLE_TESTER,

    # Administrator
    "admin": ROLE_ADMINISTRATOR,
    "administrator": ROLE_ADMINISTRATOR,
}

# Role descriptions and operational scope
ROLE_DEFINITIONS: Dict[str, Dict[str, str]] = {
    ROLE_CEO: {
        "title": "Chief Executive Officer",
        "description": "Executive strategic oversight, viewing executive metrics, and ultimate governance.",
        "category": "Executive",
    },
    ROLE_CDO: {
        "title": "Chief Delivery Officer",
        "description": "High-level operational governance, delivery oversight, and strategic quality objectives.",
        "category": "Executive",
    },
    ROLE_DELIVERY_HEAD: {
        "title": "Delivery Head",
        "description": "Project milestone sign-off, cross-project delivery tracking, and final release authorization.",
        "category": "Management",
    },
    ROLE_PROJECT_MANAGER: {
        "title": "Project Manager",
        "description": "Project scheduling, task assignment, quality plan management, and velocity metrics.",
        "category": "Management",
    },
    ROLE_BA_TEAM: {
        "title": "BA Team (Lead BA & Analysts)",
        "description": "Requirement elicitation, user story authoring, acceptance criteria, and RDM lifecycle.",
        "category": "Requirements",
    },
    ROLE_TECHNICAL_ARCHITECT: {
        "title": "Technical Architect",
        "description": "Architecture reviews, design checklist verification, design baselining, and technical governance.",
        "category": "Engineering",
    },
    ROLE_TEST_MANAGER: {
        "title": "Test Manager",
        "description": "Test strategy, test suite sign-off, DRE monitoring, and QA verification sign-off.",
        "category": "Quality Assurance",
    },
    ROLE_CUSTOMER: {
        "title": "Customer / Product Stakeholder",
        "description": "Reviewing requirements, providing elicitation input, and signing off on customer baselines.",
        "category": "External Stakeholder",
    },
    ROLE_CCB_MEMBER: {
        "title": "Change Control Board (CCB) Member",
        "description": "Reviewing change requests, approving impact estimations, and authorizing baseline changes.",
        "category": "Governance",
    },
    ROLE_DEVELOPER: {
        "title": "Software Developer",
        "description": "Implementing code tasks, submitting code reviews, fixing defects, and automated unit testing.",
        "category": "Engineering",
    },
    ROLE_QA_LEAD: {
        "title": "QA Lead / Quality Manager",
        "description": "Quality assurance leadership, release gate evaluation, audit verification, and CAPA oversight.",
        "category": "Quality Assurance",
    },
    ROLE_TESTER: {
        "title": "QA Tester / SDET",
        "description": "Test case execution, defect identification and logging, and retest verification.",
        "category": "Quality Assurance",
    },
    ROLE_ADMINISTRATOR: {
        "title": "System Administrator",
        "description": "Full system configuration, user provisioning, database re-seeding, and global settings.",
        "category": "Administration",
    },
}

# Data-driven permission sets for every role
ROLE_PERMISSIONS: Dict[str, Set[str]] = {
    ROLE_ADMINISTRATOR: {
        "*",  # All permissions
    },
    ROLE_CEO: {
        "objectives:read",
        "metrics:read",
        "reports:read",
        "audit:read",
        "releases:read",
        "dashboard:view",
    },
    ROLE_CDO: {
        "objectives:read",
        "objectives:manage",
        "metrics:read",
        "reports:read",
        "audit:read",
        "releases:read",
        "releases:authorize",
        "dashboard:view",
    },
    ROLE_DELIVERY_HEAD: {
        "projects:manage",
        "milestones:manage",
        "releases:read",
        "releases:authorize",
        "metrics:read",
        "reports:read",
        "audit:read",
        "gate:evaluate",
        "dashboard:view",
    },
    ROLE_PROJECT_MANAGER: {
        "projects:manage",
        "plans:manage",
        "objectives:manage",
        "milestones:manage",
        "tasks:manage",
        "releases:read",
        "metrics:read",
        "reports:read",
        "audit:read",
        "dashboard:view",
    },
    ROLE_BA_TEAM: {
        "requirements:create",
        "requirements:edit",
        "requirements:read",
        "rdm:manage",
        "elicitation:manage",
        "cr:create",
        "dashboard:view",
    },
    ROLE_TECHNICAL_ARCHITECT: {
        "requirements:read",
        "design:review",
        "design:baseline",
        "code:review",
        "reviews:manage",
        "tasks:create",
        "defects:read",
        "dashboard:view",
    },
    ROLE_TEST_MANAGER: {
        "tests:manage",
        "tests:execute",
        "defects:read",
        "defects:manage",
        "metrics:read",
        "gate:evaluate",
        "releases:read",
        "dashboard:view",
    },
    ROLE_CUSTOMER: {
        "requirements:read",
        "elicitation:input",
        "customer_baseline:sign",
        "cr:create",
        "dashboard:view",
    },
    ROLE_CCB_MEMBER: {
        "cr:read",
        "cr:review",
        "cr:approve",
        "cr:reject",
        "estimations:manage",
        "requirements:read",
        "dashboard:view",
    },
    ROLE_DEVELOPER: {
        "tasks:update",
        "code:submit",
        "defects:fix",
        "defects:read",
        "tests:read",
        "requirements:read",
        "dashboard:view",
    },
    ROLE_QA_LEAD: {
        "quality:manage",
        "requirements:review",
        "requirements:approve",
        "gate:evaluate",
        "releases:manage",
        "capa:manage",
        "audit:read",
        "metrics:read",
        "reports:export",
        "defects:manage",
        "dashboard:view",
    },
    ROLE_TESTER: {
        "tests:create",
        "tests:execute",
        "defects:create",
        "defects:retest",
        "defects:read",
        "requirements:read",
        "dashboard:view",
    },
}

# Role equivalence mapping for operational delegation and backward compatibility
ROLE_EQUIVALENCE: Dict[str, Set[str]] = {
    ROLE_ADMINISTRATOR: {ROLE_ADMINISTRATOR, ROLE_CEO, ROLE_CDO, ROLE_DELIVERY_HEAD, ROLE_PROJECT_MANAGER, ROLE_QA_LEAD},
    ROLE_CEO: {ROLE_CEO},
    ROLE_CDO: {ROLE_CDO, ROLE_DELIVERY_HEAD},
    ROLE_DELIVERY_HEAD: {ROLE_DELIVERY_HEAD, ROLE_PROJECT_MANAGER},
    ROLE_PROJECT_MANAGER: {ROLE_PROJECT_MANAGER},
    ROLE_QA_LEAD: {ROLE_QA_LEAD, "Quality Manager", ROLE_TEST_MANAGER},
    ROLE_BA_TEAM: {ROLE_BA_TEAM, "Lead BA", "Business Analyst"},
    ROLE_TECHNICAL_ARCHITECT: {ROLE_TECHNICAL_ARCHITECT, "Reviewer"},
    ROLE_TEST_MANAGER: {ROLE_TEST_MANAGER, ROLE_TESTER},
    ROLE_TESTER: {ROLE_TESTER},
    ROLE_DEVELOPER: {ROLE_DEVELOPER},
    ROLE_CUSTOMER: {ROLE_CUSTOMER},
    ROLE_CCB_MEMBER: {ROLE_CCB_MEMBER},
}


def normalize_role(raw_role: Optional[str]) -> str:
    """Normalize any role string into canonical form."""
    if not raw_role:
        return ROLE_DEVELOPER
    cleaned = raw_role.strip().lower()
    return ROLE_NORMALIZATION_MAP.get(cleaned, raw_role.strip())


def has_permission(user_role: str, permission: str) -> bool:
    """Check if a given canonical role carries the specified permission."""
    canonical_role = normalize_role(user_role)
    perms = ROLE_PERMISSIONS.get(canonical_role, set())
    if "*" in perms or permission in perms:
        return True
    # Check equivalents
    for equiv in ROLE_EQUIVALENCE.get(canonical_role, set()):
        eq_perms = ROLE_PERMISSIONS.get(equiv, set())
        if "*" in eq_perms or permission in eq_perms:
            return True
    return False


def is_role_authorized(user_role: str, allowed_roles: List[str]) -> bool:
    """Check if user role matches any allowed role or its equivalents."""
    canonical_user = normalize_role(user_role)
    canonical_allowed = {normalize_role(r) for r in allowed_roles}

    if canonical_user in canonical_allowed:
        return True

    # Check Administrator bypass
    if canonical_user == ROLE_ADMINISTRATOR:
        return True

    # Check equivalence
    user_equivalents = ROLE_EQUIVALENCE.get(canonical_user, {canonical_user})
    if any(eq in canonical_allowed for eq in user_equivalents):
        return True

    return False
