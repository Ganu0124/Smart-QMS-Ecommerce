# Course Presentation Outline: ShopAssure QMS

**Course**: Software Quality Management & Engineering  
**Project**: ShopAssure QMS — E-Commerce Quality Management Suite  
**Format**: 14 Slides, 10–12 Minutes Total Presentation Time  

---

### Slide 1: Title & Organization Context
- **Title**: ShopAssure QMS: Engineering Transactional Software Quality in E-Commerce
- **Presenter**: Engineering Team
- **Key Bullets**:
  - Mission-critical software quality management system for high-concurrency e-commerce development.
  - Closed-loop lifecycle: $\text{PLAN} \longrightarrow \text{DEFINE} \longrightarrow \text{EXECUTE} \longrightarrow \text{VERIFY} \longrightarrow \text{MEASURE} \longrightarrow \text{REPORT} \longrightarrow \text{IMPROVE}$.
  - Server-enforced governance replacing untracked spreadsheets and informal sign-offs.
  - Uses concepts from ISO/IEC 25010 (Quality Models) and ISO/IEC/IEEE 29148 (Requirements Engineering) (Not formally assessed against these standards).
- **Visual to Show**: Title card with project logo, technology stack badges (FastAPI, React, SQLite), and test pass badge (60/60 Tests Passing).

---

### Slide 2: The E-Commerce Quality Crisis (Problem Statement)
- **Title**: Why E-Commerce Quality Failures are Catastrophic
- **Key Bullets**:
  - **Duplicate Deductions**: Webhook retry race conditions causing double charges and customer disputes.
  - **Cart Calculation Drift**: Coupon discount order errors and multi-jurisdiction sales tax rounding discrepancies.
  - **Inventory Depletion**: Flash sale concurrency errors causing overselling beyond stock availability.
  - **Escaped Defects**: Critical bugs discovered in production due to fragmented review processes and missing traceability.
- **Visual to Show**: Diagram contrasting an ad-hoc unverified development flow (escaped defects, duplicate charges) vs. ShopAssure's gated quality engineering flow.

---

### Slide 3: The 7-Phase Closed-Loop QMS Lifecycle
- **Title**: Architectural Lifecycle: From Quality Planning to Continuous Improvement
- **Key Bullets**:
  - **PLAN**: Define measurable quality objectives and proactive risk matrices.
  - **DEFINE**: Elicit unambiguous functional/non-functional requirements with acceptance criteria.
  - **EXECUTE**: Dual-control peer code reviews and architectural baseline checklists.
  - **VERIFY**: Multi-scenario automated testing, idempotency test harnesses, and bi-directional RTM.
  - **MEASURE**: Quantitative metric engines: DevP, CRe, DocRe, and Defect Removal Efficiency (DRE).
  - **REPORT & IMPROVE**: Append-only compliance audit trails, export dossiers, and 5-Why root cause CAPA.
- **Visual to Show**: High-resolution workflow flowchart depicting the circular 7-phase QMS lifecycle with gate transition checkpoints.

---

### Slide 4: Quality Factor Weighting Model (McCall & ISO 25010)
- **Title**: Objective Quality Factor Weighting for Financial Systems
- **Key Bullets**:
  - Quality factors are not equal: weights derived from financial liability, defect history, and checkout impact.
  - **Correctness (0.30)** & **Reliability (0.25)**: Highest rank—calculating exact totals and ensuring zero lost orders.
  - **Integrity & Security (0.20)**: Non-negotiable PCI-DSS tokenization and cardholder data protection.
  - **Portability (0.01)** & **Flexibility (0.02)**: Lowest rank—standardized containerized Linux runtime makes OS portability low priority.
- **Visual to Show**: Bar chart displaying factor weight distribution and mapping table to McCall and ISO 25010 characteristics.

---

### Slide 5: The Requirements Development & Management (RDM) Procedure
- **Title**: Server-Enforced 5-Stage Requirements Workflow
- **Key Bullets**:
  - **Stage A**: Identify requirements providers, appoint Lead BA & team, and establish elicitation schedules.
  - **Stage B**: Author SRS specifications, derive unstated needs, resolve conflicts, and track prototypes.
  - **Stage C**: 4-point feasibility analysis (Complete, Feasible, Realizable, Testable) + CEO commitment approval.
  - **Stage D**: Baseline governance, milestone reviews, and real-time bi-directional RTM maintenance.
  - **Stage E**: 3-member CCB quorum, customer approval, and suspect artifact link propagation.
- **Visual to Show**: Mermaid state machine diagram showing sequential stage gating (Stage A $\to$ Stage E).

---

### Slide 6: Separation of Duties & Cryptographic Baselining
- **Title**: Trust Through Architectural Enforcement: No Self-Approvals
- **Key Bullets**:
  - **Separation of Duties Rule**: Authors are strictly prohibited by the server from reviewing or signing verification checklists on their own requirements (HTTP 403 Forbidden rejection).
  - **Stakeholder Review Matrix**: Mandates independent reviews by Test Manager, Technical Architect, and PM.
  - **Cryptographic Immutability**: Customer sign-off serializes an immutable SRS snapshot with an immutable SHA-256 hash.
  - Direct edits to baselined requirements are rejected—modifications require formal Change Requests.
- **Visual to Show**: Screenshot of rejection banner when Alice Chen attempts self-approval + code snippet of `check_separation_of_duties`.

---

### Slide 7: Design Baseline Checklist (10 E-Commerce Criteria)
- **Title**: Pre-Development Architecture & Design Verification
- **Key Bullets**:
  - Before design baselining (`reviews.is_baselined`), 10 architectural criteria must be verified.
  - Traceability to approved requirements + strict order/payment state machine.
  - Mandatory idempotency keys (`X-Idempotency-Key`) preventing double billing on webhook re-deliveries.
  - Atomic payment-and-order handling + distributed inventory reservation locks.
  - Threat modeling, PCI-DSS boundary verification, and performance latency budget allocation.
- **Visual to Show**: 10-point design baseline checklist modal in `ArchitectureReviewsPage.tsx`.

---

### Slide 8: Execution, Verification & Transaction Defect Taxonomy
- **Title**: Two-Level Defect Classification & Defect Removal Efficiency (DRE)
- **Key Bullets**:
  - **Two-Level Taxonomy**: Top-level Category Group (`transaction`) + required Sub-Type Code (`TXN-DUP`, `TXN-FAIL`, `TXN-AMT`, `TXN-STATE`, `TXN-INV`), plus `DAT-PROD` (product info) and `DLV` (delivery tracking).
  - **Server-Side Validation**: Creating a transaction defect without a sub-type code is rejected with HTTP 422 Unprocessable Entity.
  - **Keyword Auto-Suggest**: Intelligent keyword classifier auto-suggests sub-types (e.g. "duplicate charge" $\to$ `TXN-DUP`, "timeout" $\to$ `TXN-FAIL`).
  - **Severity Risk Weights**: Critical (10 pts, blocks release), High (5 pts, blocks if transaction), Medium (2 pts), Low (1 pt).
  - **Phase Injected vs Detected & DRE**: Tracks detection phase (`Requirements`, `Design`, `Code`, `Test`, `UAT`, `Production`); DRE = 75.0% pre-UAT detection.
  - **Closed-Loop CAPA Prioritization**: Ranks defect sub-types by severity-weighted risk points to drive mandatory preventive actions.
- **Visual to Show**: Defect distribution dashboard cards, keyword suggest chips in create modal, and CAPA Prioritization Matrix.

---

### Slide 9: Bi-Directional Traceability Matrix (RTM) & Gap Analysis
- **Title**: Bi-Directional Traceability: Zero Unlinked Artifacts
- **Key Bullets**:
  - Forward traceability: Business Objective $\to$ Requirement $\to$ Design $\to$ Code PR $\to$ Test Case $\to$ Defect.
  - Backward traceability: Test Case $\to$ Requirement $\to$ Business Objective (identifying orphan tests).
  - Automated gap calculation: flags requirements missing design documents, code PRs, or automated tests.
  - Export capabilities: One-click formatted Excel workbook and flat CSV streaming.
- **Visual to Show**: Screenshot of the live RTM matrix in `RequirementsDevelopmentPage.tsx` with forward/backward toggle and GAP indicators.

---

### Slide 10: Change Control Board (CCB) & Suspect Artifact Propagation
- **Title**: Controlled Evolution: CCB Quorum & Suspect Links
- **Key Bullets**:
  - Multi-artifact impact analysis: evaluates impacts on SRS, Design, Code, Test Plan, Schedule, and Cost.
  - **3-Member CCB Quorum**: Project Manager, Technical Architect, and Test Manager/QA required to vote.
  - Customer formal sign-off required prior to code implementation.
  - **Suspect Artifact Propagation**: Automatically flags all 7 downstream artifacts as "Suspect, needs update".
  - CR cannot close until developers clear every suspect flag with a verified revision note.
- **Visual to Show**: Change Request detail view showing CCB voting quorum, customer sign-off button, and active suspect artifact badges.

---

### Slide 11: Quantitative Smart Release Readiness Gate
- **Title**: Automated Deployment Governance: GO vs. NO-GO Engine
- **Key Bullets**:
  - Evaluates 10 automated policy rules (8 core + 2 RDM governance checks) combining Hard Gates and weighted Soft Gates.
  - **Hard Gates (Immediate Rejection)**: Critical defect open, test failing, unreviewed code, missing SRS baseline, or open CR with uncleared suspects.
  - Overall readiness score: $\sum (\text{Rule Passed}_i \times \text{Weight}_i)$.
  - Policy outcomes: **GO** ($\ge 90.0$), **CONDITIONAL GO** ($75.0 - 89.9$, QA Manager override required), **NO-GO** ($< 75.0$ or any Hard Gate failed).
- **Visual to Show**: Screenshot of `ReleaseGatePage.tsx` showing policy rules, readiness score gauge, and NO-GO blocking banner.

---

### Slide 12: Closed-Loop CAPA & Continuous Improvement
- **Title**: Transforming Incidents into Systemic Process Immunization
- **Key Bullets**:
  - Operational defect logging directly triggers structured 5-Why Root Cause Analysis (RCA).
  - Immediate containment action (e.g. database hotfix, transaction voiding) separated from systemic preventive action.
  - Preventive actions feed back into the QMS: updating checklist criteria, authoring new automated tests, and refining design rules.
  - 30-day post-closure audit confirms zero defect recurrence.
- **Visual to Show**: CAPA workflow diagram showing the feedback loop from production defect to updated Stage B checklist.

---

### Slide 13: System Architecture & Automated Test Suite
- **Title**: Architecture, Technology Stack & Verified Quality Metrics
- **Key Bullets**:
  - **Backend**: FastAPI 0.115+, SQLAlchemy 2.0 ORM, SQLite 3 (WAL Mode), ReportLab PDF, openpyxl Excel.
  - **Frontend**: React 19, TypeScript 5.6, Vite 6, Tailwind CSS, Lucide icons, Recharts.
  - **Test Suite Results**: **60 / 60 Backend Tests Passed (100%)** across auth, RDM, metrics, gates, and exports.
  - **Frontend Build**: TypeScript typecheck and Vite production build completed with **0 errors**.
- **Visual to Show**: Terminal execution output showing `60 passed in 22.68s` and `[PASS] Frontend Production Build Succeeded!`.

---

### Slide 14: Prototype Scope, Limitations & Future Roadmap
- **Title**: Prototype Evaluation, Known Limitations & Production Roadmap
- **Key Bullets**:
  - **Prototype Scope**: Zero-dependency SQLite and header persona switching designed for live academic demonstration.
  - **Production Roadmap**:
    1. Migration from SQLite to distributed PostgreSQL / CockroachDB.
    2. Enterprise Single Sign-On (SAML / OIDC) replacing header-based demo personas.
    3. Asynchronous event queues (RabbitMQ / Kafka) for webhook ingestion and distributed notifications.
    4. Formal third-party assessment against ISO/IEC/IEEE 29148 and ISO 25010 standards.
- **Visual to Show**: Roadmap timeline showing Prototype Phase $\to$ Staging Pilot $\to$ Enterprise Cloud Deployment.

