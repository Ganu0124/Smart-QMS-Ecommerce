"""Requirements Elicitation Guideline Module (Single Source of Truth).

Provides the organizational elicitation technique library with guidelines on:
- When to use
- Preparation checklist
- Recording method
- Common risks and failure modes
- Seeded e-commerce example scenarios
"""

from typing import List, Dict, Any

ELICITATION_TECHNIQUES: List[Dict[str, Any]] = [
    {
        "id": "interview",
        "name": "Structured & Semi-Structured Stakeholder Interview",
        "when_to_use": (
            "Best for deep-dive discovery with key domain authorities, single-topic technical investigations, "
            "and sensitive architectural, regulatory, or financial compliance requirements."
        ),
        "preparation_checklist": [
            "Review existing domain documentation, legacy architecture specs, and past audit findings.",
            "Formulate 5 to 10 open-ended questions targeting specific problem patterns (e.g. idempotency, timeouts).",
            "Confirm participant calendar availability, timezone, and communication channel (remote/on-site).",
            "Establish confidentiality, data protection, and PCI-DSS compliance parameters prior to session."
        ],
        "recording_method": (
            "Time-stamped audio/video recording (with stakeholder consent), transcribed meeting minutes, "
            "structured session notes categorizing explicit needs, constraints, and external interface schemas."
        ),
        "risks": (
            "Interviewer confirmation bias; single-perspective blind spots; stakeholders expressing solutions "
            "rather than underlying business constraints; unstated operational assumptions remaining hidden."
        ),
        "ecommerce_example": {
            "stakeholder": "Dr. Marcus Vance (Principal Payment Systems & Fraud Architect)",
            "domain": "Payment Gateway & Webhook Security",
            "context": (
                "Deep-dive interview on handling duplicate webhook callbacks from Stripe and Adyen, "
                "establishing idempotency token lifetimes, and guaranteeing zero duplicate card deductions."
            ),
            "key_outcome": "Defined REQ-ECOM-001 (Idempotent Webhook Guard) and REQ-ECOM-007 (PCI-DSS Tokenization)."
        }
    },
    {
        "id": "workshop",
        "name": "Collaborative Requirements Workshop",
        "when_to_use": (
            "Essential for multi-stakeholder alignment, resolving cross-departmental conflicting rules, "
            "and defining end-to-end operational workflows crossing organizational boundaries."
        ),
        "preparation_checklist": [
            "Publish workshop agenda and pre-read materials at least 48 hours in advance.",
            "Invite mandatory cross-functional representatives (Product, Finance, Logistics, QA).",
            "Prepare digital collaboration board (Miro/Lucid) with draft user journey maps and edge cases.",
            "Establish ground rules: focus on business value, timebox discussions, designated scribe."
        ],
        "recording_method": (
            "Live shared digital board notes, structured conflict logs with voted resolutions, "
            "action items register, and signed workshop synthesis summary."
        ),
        "risks": (
            "Dominant stakeholders overshadowing quiet experts; scope creep and tangential debates; "
            "premature compromise without mathematical or architectural validation."
        ),
        "ecommerce_example": {
            "stakeholder": "Sarah Jenkins (VP of Product) & Finance / Marketing Leads",
            "domain": "Checkout Pricing, Stacking Coupons & Promotional Precedence",
            "context": (
                "Facilitated workshop addressing customer complaints where stacking a $10 manufacturer coupon "
                "with a 15% sitewide discount on clearance items yielded a negative cart total."
            ),
            "key_outcome": "Resolved Conflict CL-001 with mathematical precedence formula and minimum $0.01 floor."
        }
    },
    {
        "id": "document_analysis",
        "name": "Document & Interface Contract Analysis",
        "when_to_use": (
            "Crucial when inheriting legacy systems, integrating third-party APIs (payment gateways, ERP, 3PL couriers), "
            "or aligning with external statutory regulations (PCI-DSS, GDPR, state sales tax)."
        ),
        "preparation_checklist": [
            "Collect authoritative source documents (OpenAPI schemas, ERP batch sync contracts, SLA documents).",
            "Verify document version currency and deprecation schedules with system custodians.",
            "Create traceability checklist mapping interface fields to prospective SRS requirements.",
            "Identify missing schema definitions, ambiguous data types, or untracked state transitions."
        ],
        "recording_method": (
            "Customer Artifact Review Log entries with document ID, reviewer, findings summary, "
            "and list of revealed requirements or unconsulted provider roles."
        ),
        "risks": (
            "Outdated specifications that do not reflect production reality ('spec rot'); undocumented "
            "tribal knowledge patches; misinterpreting proprietary error code enumerations."
        ),
        "ecommerce_example": {
            "stakeholder": "Rachel Adams (Director of Warehousing & Compliance)",
            "domain": "Warehouse ERP Synchronization & Courier SLAs",
            "context": (
                "Inspected Legacy POS & Warehouse ERP REST/Batch Sync Contract v1.4, revealing that warehouse "
                "inventory syncs run on a 30-minute batch delta rather than continuous webhooks."
            ),
            "key_outcome": "Defined REQ-ECOM-008 (Real-Time Stock Reservation) and REQ-ECOM-020 (Warehouse Batch Sync)."
        }
    },
    {
        "id": "prototype_walkthrough",
        "name": "Interactive Prototype Walkthrough & Simulation",
        "when_to_use": (
            "Ideal for validating checkout ergonomics, high-risk user transactions, complex state transitions, "
            "and eliciting customer reactions to visual feedback before writing production code."
        ),
        "preparation_checklist": [
            "Build clickable prototype or state machine simulator representing target user journeys.",
            "Define concrete user scenarios (e.g. card decline, 30s gateway timeout, instant refund).",
            "Prepare feedback rubric covering usability, clarity of system status, and error recovery.",
            "Ensure test data covers edge cases (zero stock, coupon expired, concurrent checkout)."
        ],
        "recording_method": (
            "Structured Prototype Record containing description/link, customer feedback verbatim, "
            "formal acceptance/rejection status, and linked SRS requirement changes."
        ),
        "risks": (
            "Stakeholders mistaking prototype visual fidelity for functional readiness; overlooking "
            "backend failure states and latency in favor of aesthetics; scope inflation."
        ),
        "ecommerce_example": {
            "stakeholder": "Sarah Jenkins (Acme VP of Product)",
            "domain": "Interactive One-Click Checkout & Timeout Guard Simulator",
            "context": (
                "Walked through checkout prototype v0.9. Customer rejected v0.9 due to absence of an explicit "
                "duplicate-charge warning during network latency. Re-reviewed and accepted v1.0 after adding countdown."
            ),
            "key_outcome": "Created Prototype Record PR-001 (rejected -> accepted) and refined REQ-ECOM-002."
        }
    },
    {
        "id": "observation",
        "name": "Contextual Inquiry & Workflow Observation",
        "when_to_use": (
            "Recommended for understanding real-world operational friction, customer care handling of transaction "
            "disputes, warehouse picker logistics, and workarounds employees use when software fails."
        ),
        "preparation_checklist": [
            "Secure operational permissions and establish non-interference protocols with site supervisors.",
            "Prepare workflow observation log with columns for timestamp, action, tool used, and user friction.",
            "Select observation shifts representing both normal and peak operational load (e.g. flash sales).",
            "Brief participants that observation evaluates system processes, not personal job performance."
        ],
        "recording_method": (
            "Chronological event logs, friction incident reports, task completion timing benchmarks, "
            "and workflow defect categorization."
        ),
        "risks": (
            "Hawthorne effect (users altering behavior when observed); observing atypical edge cases "
            "and misrepresenting them as standard operating procedure; operational disruption."
        ),
        "ecommerce_example": {
            "stakeholder": "David Kim (Director of Customer Support & Returns)",
            "domain": "Customer Support Return & Dispute Desk",
            "context": (
                "Observed customer care agents resolving order cancellation and refund requests, discovering "
                "agents manually toggled 3 separate screens to verify whether warehouse packing had commenced."
            ),
            "key_outcome": "Defined REQ-ECOM-018 (30-Minute Cancellation Window) and REQ-ECOM-019 (Self-Service RMA)."
        }
    },
    {
        "id": "questionnaire",
        "name": "Quantitative & Qualitative Stakeholder Questionnaire",
        "when_to_use": (
            "Best for gathering broad data across dispersed customer bases, ranking feature priorities "
            "across hundreds of internal store managers, or surveying preferred payment methods by geographic region."
        ),
        "preparation_checklist": [
            "Formulate concise, unambiguous questions (mostly Likert scale and single/multi-choice).",
            "Pilot questionnaire with 2–3 representative stakeholders to eliminate ambiguous terminology.",
            "Determine sample size and minimum statistical significance threshold.",
            "Set explicit response deadline with automated reminders."
        ],
        "recording_method": (
            "Aggregated statistical response distributions, cross-tabulation tables, "
            "sentiment analysis of open comments, and synthesized priority rankings."
        ),
        "risks": (
            "Low response rates; self-selection bias; inability to probe or clarify ambiguous responses; "
            "questions unintentionally leading participants to preferred answers."
        ),
        "ecommerce_example": {
            "stakeholder": "Cross-Regional Customer Focus Group & Store Operations",
            "domain": "Regional Currency & Local Payment Gateway Preferences",
            "context": (
                "Surveyed 45 regional operations leads regarding localized tax display, multi-currency conversion, "
                "and digital wallet preference (Apple Pay vs Google Pay vs Klarna BNPL)."
            ),
            "key_outcome": "Defined REQ-ECOM-014 (Dynamic Currency Conversion) and REQ-ECOM-015 (Automated Tax Engine)."
        }
    }
]


def get_all_guidelines() -> List[Dict[str, Any]]:
    """Returns the full library of elicitation techniques."""
    return ELICITATION_TECHNIQUES


def get_technique_by_id(tech_id: str) -> Dict[str, Any]:
    """Retrieves a specific technique guideline by its unique identifier."""
    for t in ELICITATION_TECHNIQUES:
        if t["id"] == tech_id:
            return t
    raise KeyError(f"Elicitation technique '{tech_id}' not found in guideline library.")
