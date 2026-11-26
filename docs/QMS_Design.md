# ShopAssure QMS — System Design & Quality Engineering Specification

**Document Version**: 2.0.0  
**Project**: ShopAssure Software Quality Management System (QMS)  
**Domain**: Mission-Critical E-Commerce Development & Transaction Processing  
**Lifecycle Flow**: $\text{PLAN} \longrightarrow \text{DEFINE} \longrightarrow \text{EXECUTE} \longrightarrow \text{VERIFY} \longrightarrow \text{MEASURE} \longrightarrow \text{REPORT} \longrightarrow \text{IMPROVE}$  
**Standard Concepts**: Uses concepts from ISO/IEC 25010:2011 and ISO/IEC/IEEE 29148:2018 (Not formally assessed against these standards; no certification or CMMI maturity level is claimed).

---

## 1. Measurable Quality Objectives

Quality objectives in ShopAssure QMS are quantitative, time-bound organizational commitments tracked continuously across all software sprints. Each objective uses concepts from ISO/IEC 25010 (not formally assessed) and is enforced through automated monitoring.

### 1.1 Objectives Register

| Objective ID | Quality Characteristic | Operational Definition & Target | Measurement Method & Formula | Data Source & API Endpoint | UI Screen |
|---|---|---|---|---|---|
| **QO-ECOM-01** | **Reliability** (Transaction Integrity) | $\le 0.01\%$ payment processing transaction failure rate under normal operations; $0.00\%$ undetected duplicate charges. | $\text{Fail Rate} = \left(\frac{\text{Failed Charges}}{\text{Total Checkout Attempts}}\right) \times 100\%$ | Database webhook execution records & payment audit ledger via `GET /api/quality-objectives` | `QualityObjectivesPage.tsx` |
| **QO-ECOM-02** | **Security / Integrity** (PCI-DSS & Auth) | Zero plaintext cardholder data storage; 100% tokenized payment processing; 0 critical vulnerabilities. | Static code analysis AST scan + security review sign-off records (`reviews.is_baselined = True`) | Security audit log & design review records via `GET /api/reviews` | `ArchitectureReviewsPage.tsx` |
| **QO-ECOM-03** | **Correctness** (Pricing & Calculation) | 100% mathematical accuracy across taxes, multi-currency conversions, and coupon percentage discounts. | Automated test suite execution: $100\%$ pass on test cases `TC-01-002`, `TC-01-009` | Test results engine via `GET /api/test-cases` | `TestExecutionPage.tsx` |
| **QO-ECOM-04** | **Performance Efficiency** (Checkout Latency) | 95th percentile API response time $\le 250\text{ ms}$ at 1,000 concurrent checkout sessions. | Automated performance test harness execution timing via `TC-01-008` | Benchmark timing logs via `GET /api/metrics/software-development` | `QualityMetricsPage.tsx` |
| **QO-ECOM-05** | **Maintainability & Traceability** | 100% bi-directional requirement-to-test traceability; zero orphan tests or untested requirements. | $\text{Coverage} = \left(\frac{\text{Reqs with Passing Tests}}{\text{Total Baselined Reqs}}\right) \times 100\%$ | RTM matrix calculation via `GET /api/rdm/{id}/rtm` | `RequirementsDevelopmentPage.tsx` (RTM Tab) |

---

## 2. Quality Factors, Weights, and Mathematical Rationale

### 2.1 E-Commerce Quality Factor Weighting Model

Software quality cannot treat all attributes equally. In commercial checkout systems, a minor portability defect causes zero financial loss, whereas a race condition in payment state or currency conversion causes immediate revenue loss, regulatory fines, and reputational damage.

ShopAssure QMS adopts a weighted McCall / ISO 25010 factor matrix (using concepts from McCall and ISO 25010; not formally assessed). Weights $w_i \in [0, 1]$ satisfy $\sum_{i=1}^n w_i = 1.0$ and are derived from three objective criteria:
1. **Financial Liability & Regulatory Compliance** (PCI-DSS, consumer protection laws, audit penalties).
2. **Historical Defect Frequency** (past incidents of duplicate webhook executions, cart tampering, inventory overselling).
3. **Customer Checkout Impact** (abandonment rates caused by checkout friction or payment failures).

```
Factor Weight Distribution:
┌─────────────────────────────────────────────────────────────┐
│ Correctness [0.30] ██████████████████████████████           │
│ Reliability [0.25] █████████████████████                    │
│ Integrity & Security [0.20] ████████████████                │
│ Performance Efficiency [0.10] ████████                      │
│ Maintainability [0.08] ██████                               │
│ Usability [0.04] ███                                        │
│ Flexibility [0.02] █                                        │
│ Portability [0.01] ▏                                        │
└─────────────────────────────────────────────────────────────┘
```

### 2.2 Factor Justification Matrix

| Quality Factor (McCall / ISO 25010) | Assigned Weight ($w_i$) | Justification & Grounding in Business Criteria | Mapping to McCall / ISO 25010 Model |
|---|---|---|---|
| **Correctness** | **0.30 (Highest)** | E-commerce core purpose is calculating exact order totals, applying coupon rules, computing sales taxes, and settling ledgers. A calculation error results in immediate accounting discrepancies or undercharging. | McCall *Product Operation* / ISO 25010 *Functional Correctness* |
| **Reliability** | **0.25** | The checkout pipeline must maintain high availability ($99.99\%$) and eliminate failure during payment processing, ensuring no orders are lost between gateway authorization and database capture. | McCall *Product Operation* / ISO 25010 *Fault Tolerance & Maturity* |
| **Integrity & Security** | **0.20** | Non-negotiable for payment card handling. Breaches invoke catastrophic PCI-DSS revocation, GDPR fines, and loss of merchant processing accounts. | McCall *Product Operation* / ISO 25010 *Confidentiality, Integrity, Non-repudiation* |
| **Performance Efficiency** | **0.10** | High concurrency during flash sales requires sub-second checkout latencies. Every 100ms of checkout lag increases abandonment by $1\%$. | McCall *Product Operation* / ISO 25010 *Time Behavior & Resource Utilization* |
| **Maintainability** | **0.08** | Rapid deployment of new payment providers (Apple Pay, Klarna) requires clean abstractions and modular code. | McCall *Product Revision* / ISO 25010 *Modularity & Analysability* |
| **Usability** | **0.04** | Critical for conversion, but secondary to transaction correctness and security (a beautiful UI that charges a card twice is a catastrophic failure). | McCall *Product Operation* / ISO 25010 *Operability & User Error Protection* |
| **Flexibility** | **0.02 (Low)** | Adding arbitrary new e-commerce paradigms post-deployment is rare; business workflows (add to cart $\to$ pay $\to$ fulfill) are stable. | McCall *Product Revision* / ISO 25010 *Modifiability* |
| **Portability** | **0.01 (Lowest)** | The platform is deployed to standardized containerized Linux/Kubernetes runtimes. Portability across heterogeneous operating systems provides negligible business value. | McCall *Product Transition* / ISO 25010 *Adaptability & Installability* |

---

## 3. Requirements Review, Approval & Governance (RDM Procedure)

The organization's formal **Procedure for Requirements Development & Management** is implemented in `backend/app/routers/rdm.py` and visualized in `frontend/src/pages/RequirementsDevelopmentPage.tsx`.

### 3.1 Procedural Stages State Machine

Progression is strictly sequential. A stage exit gate validates that all required deliverables exist before allowing the workflow to transition:

```
[Stage A: Provider Identification]
   │  Exit Gate: Lead BA assigned + Providers registered + Criteria documented
   ▼
[Stage B: Functional & Non-Functional Development]
   │  Exit Gate: Separation-of-duties checklist verified + SHA-256 Customer Baseline
   ▼
[Stage C: Analyse & Validate Requirements]
   │  Exit Gate: 4-Point Feasibility (Complete, Feasible, Realizable, Testable) + CEO Estimation
   ▼
[Stage D: Manage Requirements (RTM)]
   │  Exit Gate: Bi-directional traceability maintained + Milestone reviews conducted
   ▼
[Stage E: Change Request Control (CCB)]
      Active Lifecycle: 3-Member Quorum + Suspect Links + Cleared Revision Notes
```

### 3.2 Key Governance Controls

1. **Separation of Duties**:
   - `backend/app/routers/rdm.py` (`check_separation_of_duties`): When a user attempts to sign a checklist item for a requirement, the server inspects the requirement's `created_by` author ID. If `current_user.id == req.created_by`, the action is refused with HTTP `403 Forbidden: "Separation of duties violation: You authored requirement REQ-ECOM-XXX. The author of a requirement cannot review or sign review checklist items for it."`
2. **Cryptographic Baseline Immutability**:
   - When the Customer persona signs off the SRS in Stage B (`POST /api/rdm/{id}/baseline`), a canonical JSON snapshot of all approved requirements is serialized.
   - A SHA-256 hash is computed over `snapshot_json` and written to `srs_baselines.content_hash`.
   - Any subsequent attempt to edit or delete a baselined requirement triggers HTTP `400 Bad Request: "Requirement is part of an approved SRS baseline and cannot be modified directly. Raise a Change Request."`
3. **Change Control Board (CCB) Governance**:
   - Change Requests require a formal 3-member quorum (`POST /api/rdm/{id}/change-requests/{cr_id}/ccb-decision`).
   - The quorum must represent at least: Project Manager, Technical Architect, and Test Manager/QA. Decisions with fewer than 3 distinct roles return HTTP `400 Bad Request`.
   - On approval, the system marks 7 downstream artifacts as **"Suspect, needs update"** (`suspect_srs`, `suspect_design`, `suspect_code`, `suspect_test_plan`, `suspect_test_cases`, etc.).
   - A Change Request cannot be closed until every suspect artifact has been reviewed and cleared with a non-empty revision note (`PUT /api/rdm/{id}/change-requests/{cr_id}/clear-suspect`).

---

## 4. Design Baseline Checklist (10 Architectural Criteria)

Before an architectural design or Technical Architecture Document (TAD) can be baselined (`reviews.is_baselined = True`), the Technical Architect must verify 10 e-commerce architectural checks in `ArchitectureReviewsPage.tsx` (`POST /api/reviews/{id}/baseline`):

| Check # | Verification Criterion | Implementation & Enforcement in ShopAssure QMS |
|---|---|---|
| **1** | **Traceability to Baselined Requirements** | Architecture components map explicitly to approved SRS codes (e.g. `REQ-PAY-001`, `REQ-ORD-001`). Unlinked design modules cannot be baselined. |
| **2** | **Payment & Order State Machine** | Strict state transition definitions (`Created` $\to$ `Authorized` $\to$ `Captured` $\to$ `Settled` or `Voided`). Illegal state transitions (e.g. direct transition from `Created` to `Settled`) are blocked. |
| **3** | **Idempotency & Duplicate Order Prevention** | Client provides unique `X-Idempotency-Key` headers on payment endpoints. Verified by test scenario `TC-01-004` (simulated retry storm returns identical response without double billing). |
| **4** | **Atomic Payment-and-Order Handling** | Database two-phase commit or transactional outbox pattern ensuring orders are never marked `Confirmed` without confirmed payment authorization. |
| **5** | **Inventory Reservation & Concurrency** | Concurrency locking (database transaction / row-level lock; domain scenario simulated in `TC-01-003`) during stock reservation to prevent overselling during flash sales. |
| **6** | **Interface Contracts & API Schemas** | Strict OpenAPI / JSON Schema validation for payment gateway webhook payloads with signature validation (domain scenario simulated in test harness `TC-01-001`). |
| **7** | **Threat Model & Cardholder Data Isolation** | Cardholder data isolation (aligned with PCI-DSS principles; not formally assessed): plaintext PAN/CVV is never ingested or logged; zero plaintext storage verified in test scenario `TC-01-006`. |
| **8** | **Performance & Latency Budget** | Peak API latency budget allocated across components: gateway roundtrip $\le 150\text{ ms}$, database query $\le 20\text{ ms}$, total response $\le 250\text{ ms}$ (`TC-01-008`). |
| **9** | **Tamper-Evident Audit Trail** | All state changes, financial ledger entries, and admin actions logged to append-only `audit_logs` table with actor, timestamp, and payload diff. |
| **10** | **Automated Testability Hooks** | Design exposes mock gateway endpoints, deterministic clock injection for subscription testing, and test harness triggers. |

---

## 5. Code Reviews and Test Execution Recording

### 5.1 Code Review Records
- Managed via `backend/app/routers/reviews.py` (`POST /api/reviews`).
- **Fields**: `review_code`, `title`, `review_type` (`code`), `project_id`, `requirement_id`, `reviewer_id`, `status` (`pending`, `approved`, `rejected`), `checklist_state` (JSON), `findings`, `created_at`.
- **Enforcement**: Dual control rule: Pull request authors cannot approve their own code (`developer` cannot review code written by `developer`).
- **Release Gate Impact**: Rule `GATE-CODE-REV` verifies that 100% of open code reviews have status `approved`. A single unreviewed PR blocks release.

### 5.2 Test Execution Records
- Managed via `backend/app/routers/test_cases.py` (`POST /api/test-cases/{id}/execute`).
- **Fields**: `test_case_id`, `execution_status` (`passed`, `failed`, `blocked`), `executed_by_id`, `execution_time_ms`, `error_log`, `actual_result`, `timestamp`.
- **Release Gate Impact**: Rule `GATE-TEST-PASS` enforces a $100.0\%$ pass rate across all executed tests. A single failed test immediately drops release readiness to **NO-GO**.

---

## 6. Transaction Defect Classification & Taxonomy

Defects in ShopAssure QMS are classified using a **two-level taxonomy** tailored to e-commerce and transaction integrity (`backend/app/core/defect_taxonomy.py`, `backend/app/routers/defects.py`):

1. **Top-Level Category Group**: `transaction`, `functional`, `security`, `performance`, `data_integrity`, `usability`, `requirements`, `design`, `testing`, `documentation`.
2. **Sub-Type Code**: For category `transaction`, specifying a sub-type code is strictly enforced on both server (HTTP 422 if omitted) and client form.

### 6.1 Transaction Defect Sub-Types & Extended Taxonomy

| Code | Sub-type Name | Category Group | Meaning & Customer Impact | Typical Root Cause | Standard Corrective Action | Standard Preventive Action | Keywords for Auto-Suggest |
|---|---|---|---|---|---|---|---|
| **TXN-DUP** | **Duplicate transaction** | `transaction` | Customer charged or order created more than once (double click, retry storm, webhook replay). | Missing idempotency key or unique constraint in database. | Add an idempotency key and unique order constraint; void or refund duplicate charges. | Add duplicate-submit and webhook-replay cases to the design checklist and regression suite (`TC-01-004`). | `duplicate`, `charged twice`, `double charge`, `retry race`, `webhook replay`, `idempotency` |
| **TXN-FAIL** | **Failed or lost transaction** | `transaction` | Payment captured but no order created, or order created but payment lost. | No atomic handling, compensation or reconciliation across services. | Fix the failing step and refund or complete affected orders. | Daily payment-to-order reconciliation and atomic-handling design checklist item (`TC-01-001`). | `lost transaction`, `no order`, `payment lost`, `captured but`, `timeout`, `reconciliation` |
| **TXN-AMT** | **Amount calculation** | `transaction` | Wrong order total from pricing, tax, shipping, discount coupons, currency conversion, or rounding. | Rounding and promotion precedence rules unspecified or untested. | Fix the calculation formula and recompute affected orders. | Specify rounding and promotion rules in requirements and add property-based tests (`TC-01-002`, `TC-01-009`). | `total`, `tax`, `coupon`, `discount`, `currency`, `rounding`, `amount`, `pricing discrepancy` |
| **TXN-STATE** | **Order or payment state** | `transaction` | Invalid state transition (e.g. order marked shipped while payment is still pending). | State machine not formally designed or enforced in backend services. | Repair invalid transitions and unstick affected orders. | Formal state machine reviewed at every architectural design baseline (`ArchitectureReviewsPage.tsx`). | `shipped while pending`, `state transition`, `invalid state`, `stuck order`, `state machine` |
| **TXN-INV** | **Inventory or cart** | `transaction` | Out-of-stock item sold, cart loses items, or stale stock count during flash checkout. | No reservation timeout or concurrent locking on SKU decrement. | Fix the race condition and restore physical count consistency. | Reservation design review and concurrent-checkout load tests (`TC-01-003`). | `stock`, `out of stock`, `oversell`, `inventory`, `cart loses`, `stale stock`, `concurrency lock` |
| **DAT-PROD** | **Product information** | `data_integrity` | Wrong title, price, image, or variant shown on catalog pages. | Catalog cache desync or untyped product payload. | Correct catalog database entry and purge product cache. | Automated product feed schema validation and visual regression checks. | `wrong title`, `product info`, `variant`, `image`, `catalog`, `stale price` |
| **DLV** | **Delivery tracking** | `functional` | Missing, delayed or corrupted courier tracking update or carrier webhook. | Courier webhook payload schema change or unhandled carrier status code. | Re-query carrier API and backfill tracking milestones. | Carrier integration contract tests and webhook dead-letter queues. | `delivery`, `tracking`, `courier`, `shipping status`, `carrier`, `fulfillment` |

### 6.2 Severity Scale & Quantitative Weights

Defect severity uses e-commerce criteria and quantitative risk weights ($w_{\text{sev}}$) that drive the Release Gate and CAPA Prioritization Matrix:

| Severity Level | Risk Weight | E-Commerce Severity Criteria | Release Gate Impact |
|---|---|---|---|
| **Critical** | **10 pts** | Money lost, duplicated or mischarged; customer data exposed; or checkout completely unavailable. | **Blocks release unconditionally** (`GATE-DEFECT`). Zero open criticals allowed. |
| **High** | **5 pts** | Major checkout feature broken without workaround; payment failure for specific payment method; or stock lock failure. | Max 2 allowed overall; blocks release if open in `transaction` category group. |
| **Medium** | **2 pts** | Non-critical feature defect; calculation edge case with workaround; or localized UI misalignment. | Does not block release directly; tracked in quality metrics and MTTR. |
| **Low** | **1 pt** | Minor cosmetic discrepancy; non-functional styling flaw; or typographical error. | Informational; does not block release. |

### 6.3 Lifecycle States and Phase Injected vs Phase Detected

1. **Lifecycle States**:
   $$\text{Open} \longrightarrow \text{Assigned} \longrightarrow \text{In Progress} \longrightarrow \text{Fixed} \longrightarrow \text{Retest} \longrightarrow \text{Closed}$$
   - Retesting with verification `failed` automatically transitions the defect back to `Open` and appends an entry to `defect_histories`.

2. **Phase Injected vs Phase Detected**:
   - Each defect record tracks `phase_injected` and `phase_detected` across 6 phases: `Requirements`, `Design`, `Code`, `Test`, `UAT`, `Production`.
   - **Pre-UAT Detection Phases**: `Requirements`, `Design`, `Code`, `Test`.
   - **Post-Release / Escape Phases**: `UAT`, `Production`.

3. **Defect Removal Efficiency (DRE)**:
   $$\text{DRE} = \left(\frac{\text{Defects Detected Before UAT}}{\text{Total Defects}}\right) \times 100\%$$
   - In the reference demo dataset: 6 defects detected in `Test`/`Code`, 1 in `UAT`, 1 in `Production` $\implies \text{DRE} = \frac{6}{8} \times 100\% = 75.0\%$ (Target $\ge 85\%$).
   - Defect Leakage: $\frac{\text{Production Defects}}{\text{Total Defects}} = \frac{1}{8} = 12.5\%$.

---

## 7. Release Readiness Metrics and Smart Gate Decision Engine

The Smart Release Gate (`backend/app/services/gate_engine.py`) determines whether a software build may be deployed to production.

### 7.1 Quantitative Gate Rules (10 Automated Checks)

| Rule ID | Rule Name | Category | Weight | Formula / Target | Hard Gate? | Pass Condition |
|---|---|---|---|---|---|---|
| `GATE-REQ` | Mandatory Requirements Approval | Requirements | 15 | $\text{Unapproved Mandatory Reqs} == 0$ | **YES (HARD)** | Must be 0 |
| `GATE-DESIGN` | Design Reviews Passed & Baselined | Architecture | 15 | $\text{Unpassed Design Reviews} == 0$ | **YES (HARD)** | Must be 0 |
| `GATE-CODE` | Code Review Sign-Off & Separation of Duties | Code Quality | 15 | $\text{Unapproved Code Reviews} == 0$ | **YES (HARD)** | Must be 0 |
| `GATE-TEST` | Automated Test Execution & Pass Rate | Testing | 15 | $\frac{\text{Passed Tests}}{\text{Total Tests}} = 100.0\%$ | **YES (HARD)** | Exactly 100% |
| `GATE-DEFECT` | Critical & High Defect Absence | Defect | 15 | $\text{Critical} == 0 \text{ and High} \le 2$ | **YES (HARD)** | 0 Crit, $\le 2$ High |
| `GATE-SEC` | Security Verification & Compliance | Security | 10 | $\text{Open Sec Defects} == 0 \text{ and Sec Tests Pass}$ | **YES (HARD)** | Must pass |
| `GATE-METRICS` | Quality Metrics Meet Thresholds | Metrics | 5 | $\text{Pass Rate} \ge 90\% \text{ and Req Approval} \ge 80\%$ | NO (Soft) | Meet targets |
| `GATE-EVIDENCE` | Traceability & Evidence Verification | Audit | 5 | RTM evidence and audit ledger recorded | NO (Soft) | Recorded |
| `GATE-SRS-BASELINE` | SRS Baseline Customer Sign-Off | Governance | 5 | $\text{Count}(\text{Customer-Signed Baselines}) \ge 1$ | **YES (HARD)** | Must be $\ge 1$ |
| `GATE-CR-OPEN` | Open Change Requests Clearance | Change Control | 5 | $\text{Open CRs} == 0 \text{ and Uncleared Suspects} == 0$ | **YES (HARD)** | Must be 0 |

### 7.2 Decision Logic (Go / Conditional / No-Go)

The overall readiness score is computed as:
$$\text{Readiness Score} = \sum_{i=1}^M \left(\text{Rule Passed}_i \times \text{Weight}_i\right)$$

1. **NO-GO (Deployment Blocked)**:
   - Any **Hard Gate** fails (Critical defect open, test failing, unreviewed code, missing SRS baseline, or open CR with uncleared suspects), **regardless of the numerical score**.
   - Or, the overall readiness score is $< 75.0$.
2. **CONDITIONAL GO**:
   - All Hard Gates pass, but one or more Soft Gates fail (e.g. 2 High defects open or test coverage between $75\%$ and $79\%$), resulting in a score between $75.0$ and $89.9$. Requires formal written sign-off by Quality Manager (`qamanager`).
3. **GO (Approved for Production Deployment)**:
   - All Hard Gates pass and overall readiness score $\ge 90.0$.

---

## 8. Closed-Loop Corrective and Preventive Actions (CAPA)

The **IMPROVE** phase transforms operational defect data into systemic quality improvements:
1. **Incident Trigger**: When a Critical or High transaction defect is logged (e.g. duplicate webhook deduction), a linked CAPA investigation is initiated.
2. **Root Cause Analysis (RCA)**: The engineering team conducts a 5-Why analysis to identify process failures (e.g., "Why did duplicate charges occur?" $\to$ "Webhook re-delivered" $\to$ "Why wasn't it rejected?" $\to$ "No idempotency key in DB schema" $\to$ "Why was it omitted?" $\to$ "Requirement did not specify idempotency header").
3. **Corrective Action (Immediate Containment)**: Roll back release, patch consumer with database constraint, void duplicate charges.
4. **Preventive Action (Systemic Prevention)**: Update the **10-Point Design Checklist** (Check #3) to require idempotency verification before any future payment service is baselined. Update RTM to mandate an automated concurrency test (`TC-01-004`).
5. **Verification of Effectiveness**: 30 days post-incident audit to confirm zero recurrence across subsequent checkout releases.

---

## 9. Verification & Validation (V&V) Master Plan

| Lifecycle Stage | Verification / Validation Activity | Governing Checklist / Procedure | Verifiable Record Produced | Procedural Owner | Exit Criterion |
|---|---|---|---|---|---|
| **PLAN** | Quality Planning & Risk Matrix Definition | QMS Quality Objectives Matrix | Approved Quality Plan Document | Project Manager | All 5 quality objectives defined with measurable targets. |
| **DEFINE (Stage A)** | Requirements Provider Identification & Elicitation Planning | Stage A Provider Register & Criteria Checklist | Provider Roster & Elicitation Schedule | Lead BA & Delivery Head | Lead BA assigned; providers approved by PM. |
| **DEFINE (Stage B)** | Functional & Non-Functional Requirements Authoring | 5-Group Requirement Review Checklist (Content, Consistency, Non-Functional, Completeness, Sign-off) | Signed-off SRS Document & SHA-256 Baseline | Lead BA & Customer | 100% checklist items signed (with separation of duties); Customer signature recorded. |
| **EXECUTE (Stage C)** | Feasibility Analysis & Architectural Review | 4-Point Feasibility Checklist + 10-Point Architectural Checklist | Technical Architecture Doc (TAD) & Design Spec (DD) | PM & Technical Architect | 100% requirements marked Complete/Feasible/Realizable/Testable; TAD/DD attached. |
| **EXECUTE (Commitments)** | Commitment Impact Assessment | CDO Estimation Matrix (Effort, Schedule, Cost) | Revised Plan Reference Document | CDO & CEO | CDO estimation signed off by CEO. |
| **VERIFY (Stage D)** | Bi-Directional Traceability Maintenance & Gap Audit | RTM Bi-directional Matrix | RTM Matrix Report (Forward & Backward View) | Project Manager | 0 design gaps; 0 code gaps; 0 orphan tests; test coverage $\ge 80\%$. |
| **VERIFY (Testing)** | Automated & Manual Test Execution | 10-Scenario Test Suite Execution Protocol | Test Execution Run Logs | Test Manager & QA | 100% test pass rate across all 10 standard e-commerce scenarios. |
| **MEASURE** | Software Development Metrics Calculation | DevP, CRe, DocRe, DRE Mathematical Engines | Metrics Evaluation Report | Quality Manager | Metrics calculated with verified formulas and zero-denominator protection. |
| **REPORT & GOVERN (Stage E)** | Change Control Board Evaluation & Suspect Tracking | CCB 3-Member Quorum Procedure & Suspect Link Matrix | CCB Decision Form & Cleared Suspect Log | Project Manager & CCB | 3-member quorum vote; customer approval; 0 uncleared suspect links. |
| **RELEASE GATE** | Production Deployment Readiness Assessment | 10-Rule Smart Release Gate Policy Engine | Release Decision Record (GO / NO-GO) | Quality Manager | All Hard Gates pass; Readiness Score $\ge 90.0\%$. |
| **IMPROVE** | Defect Root Cause Analysis & CAPA Closure | 5-Why RCA Protocol | Verified CAPA Closure Record | Quality Manager | Root cause identified; preventive action verified in test regression suite. |

