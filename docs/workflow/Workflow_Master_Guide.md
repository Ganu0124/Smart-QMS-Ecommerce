# ShopAssure QMS Workflow Master Guide

This guide matches the current app behavior in the repository. It describes the real workflow, screens, gate names, and demo data that are present in the running system. Where the app is intentionally simplified or demo-grade, this is called out plainly.

Definitions used in this guide: QMS = Quality Management System, SRS = Software Requirements Specification, RTM = Requirements Traceability Matrix, CCB = Change Control Board, CAPA = Corrective and Preventive Action, CDO = Chief Delivery Officer, PM = Project Manager, DRE = Defect Removal Efficiency, UAT = User Acceptance Testing.

The app also uses concepts from mature quality practice but is not formally assessed or certified.

## 1. Purpose and scope

The business problem is not theoretical. In e-commerce, incorrect product information, failed or duplicate transactions, defects found late, inconsistent requirements, and missing proof of review all create direct commercial and operational risk. This QMS addresses those risks with a closed-loop flow for requirements, design, development, testing, release, and corrective action.

| Problem | Control in the QMS | Where it is in the app |
|---|---|---|
| Incorrect product information or pricing | Server-side price and coupon checks, approved requirements baseline, traceability between requirement and checkout behavior | Requirements Development, Quality Planning, Traceability Matrix |
| Failed or duplicate transactions | Idempotency requirement, defect taxonomy, hard release gates, transaction defect blocking rules | Requirements Development, Defect Management, Release Gate |
| Defects found late | Mandatory quality gates, test execution records, defect classification, CAPA ranking | Test Management, Defect Management, Release Gate |
| Inconsistent requirements | Stage-based workflow, SRS baseline, RTM, change request control | Requirements Development, Traceability Matrix |
| No proof that reviews happened | Checklist sign-offs, milestone review status, audit trail and immutable log entries | Reviews, Audit Trail |

The operational flow is implemented in the app as an RDM lifecycle with stages A to E, and the release gate checks use real gate codes such as `GATE-REQ`, `GATE-DESIGN`, `GATE-CODE`, `GATE-TEST`, `GATE-DEFECT`, `GATE-SEC`, `GATE-METRICS`, `GATE-EVIDENCE`, `GATE-SRS-BASELINE`, and `GATE-CR-OPEN`.

## 2. The seven-stage lifecycle

The project’s live workflow is implemented in the app as stages A to E. Business teams also describe the same journey as the seven closed-loop phases below.

| Business phase | What it does | App stage / screen |
|---|---|---|
| PLAN | Assign lead BA and team, identify providers, define elicitation plan and criteria | Stage A / Requirements Development page |
| DEFINE | Develop the SRS, resolve conflicts, record assumptions and risks | Stage B / Requirements Development page |
| EXECUTE | Analyse feasibility, estimate impact, design and build against the approved requirement set | Stage C / Requirements Development page |
| VERIFY | Check the requirement and design against test and review evidence | Stage C and D / Reviews, Test Management, Traceability |
| MEASURE | Maintain RTM, milestone reviews, metrics and release checks | Stage D / Traceability Matrix and Release Gate |
| REPORT | Show readiness, defects, metrics, and corrective actions to managers and customers | Reports, Dashboard, Metrics |
| IMPROVE | Handle corrective and preventive actions, CCB decisions, and change-driven updates | CAPA, Change Requests, Audit Trail |

For each stage in the actual app:

- Stage A: Identify Providers
  - Goal: appoint the lead BA and define who the requirement providers are.
  - Who does what: PM or Delivery Head assigns lead BA and team; BA team defines the elicitation plan.
  - Exit criteria: at least one provider is recorded and at least one elicitation plan is approved by PM or Quality Manager.

- Stage B: Develop Requirements
  - Goal: create and review the requirement baseline.
  - Who does what: BA team drafts SRS; reviewer and customer review; PM communicates assumptions and risks.
  - Exit criteria: customer-signed SRS baseline exists and no unresolved conflicts remain.

- Stage C: Analyse and Validate
  - Goal: prove the requirement is complete, feasible, realizable, and testable.
  - Who does what: technical architect reviews design, test manager prepares test plan, CDO and CEO assess impact and approval.
  - Exit criteria: all requirements have 4-point analysis complete and impact estimation is approved.

- Stage D: Manage Requirements
  - Goal: maintain bidirectional traceability and milestone review evidence.
  - Who does what: PM and QA maintain RTM; milestone review confirms consistency.
  - Exit criteria: milestone review completed and traceability maintained.

- Stage E: Change Requests and CCB
  - Goal: handle controlled change in a governed way.
  - Who does what: PM or BA creates a CR, CCB reviews it, customer approves the final decision if needed.
  - Exit criteria: CR decisions are approved or rejected, suspect artifacts are cleared, and no pending change request blocks the release gate.

### Mermaid diagrams

```mermaid
flowchart LR
    A[PLAN] --> B[DEFINE]
    B --> C[EXECUTE]
    C --> D[VERIFY]
    D --> E[MEASURE]
    E --> F[REPORT]
    F --> G[IMPROVE]
    G --> A
```

```mermaid
stateDiagram-v2
    [*] --> A: Identify provider
    A --> B: Provider roster and plan approved
    B --> C: SRS baseline signed
    C --> D: Analysis complete, estimation approved
    D --> E: Milestone review complete
    E --> [*]: Release gate clear or change control active
```

```mermaid
stateDiagram-v2
    [*] --> submitted
    submitted --> impact_analysed
    impact_analysed --> ccb_review
    ccb_review --> approved
    ccb_review --> rejected
    ccb_review --> deferred
    approved --> implemented
    implemented --> verified
    verified --> closed
    deferred --> submitted
    rejected --> [*]
    closed --> [*]
```

```mermaid
flowchart TD
    START[Defect logged] --> CLASSIFY[Categorize / subtype / severity]
    CLASSIFY --> TRACK[Phase injected and detected]
    TRACK --> ACTION[Corrective action and CAPA]
    ACTION --> GATE{Mandatory gate still failing?}
    GATE -- Yes --> BLOCKED[Release BLOCKED]
    GATE -- No --> CLOSED[Defect closed and evidence recorded]
```

## 3. Roles and responsibilities

The app uses role-based persona headers and checks. The live roles include Project Manager, BA Team, Technical Architect, Test Manager, Quality Manager, Developer, Reviewer, Customer, CEO, CDO, and CCB member.

| Role | May do | May not do |
|---|---|---|
| Project Manager / Delivery Head | assign team, approve elicitation plan, advance stage, maintain governance | approve their own requirement review if they authored it |
| BA Team | create providers, draft requirements, sign review checklists | review or sign their own requirement authored by themselves |
| Technical Architect / Reviewer | resolve conflicts, participate in CCB, review design | bypass the approval chain for a baselined requirement |
| Test Manager and Tester | create test plans, execute tests, report failing checks | approve a release when mandatory gates are still red |
| Quality Manager | exercise release and governance controls | claim the system is certified |
| CDO | assess impact of requirements on existing commitments | sign as CEO without CEO authority |
| CEO | approve impact estimation and release commitment decisions | approve an already blocked release |
| Customer | sign the SRS baseline and approve relevant customer-facing decisions | change a baselined requirement directly |

RACI summary for the main activities:

| Activity | Responsible | Accountable | Consulted | Informed |
|---|---|---|---|---|
| Requirement provider identification | BA Team | PM | Customer, Delivery Head | Quality Manager |
| Elicitation plan approval | BA Team | PM | Delivery Head, Customer | Quality Manager |
| SRS draft and review | BA Team | Customer | PM, Architect, QA | PM |
| Baseline sign-off | Customer | PM / Quality Manager | BA Team, Architect | CEO |
| Analysis and estimation | CDO + Architect | CEO | PM, QA | Customer |
| RTM and milestone review | PM | PM | BA Team, Architect, QA | All roles |
| Change request decision | CCB | PM and Customer sign-off | Architect, QA, BA Team | Executive team |
| Release gate decision | Quality Manager / system engine | CEO / approver | PM, QA, Architect | All roles |

## 4. Requirements development and management procedure (Stages A to E)

### Stage A — Identify requirement providers

The app expects at least one requirement provider entry and at least one elicitation plan approved by PM or Quality Manager before Stage B can open. The rule is enforced by `can_advance_to_stage()` in the backend.

### Stage B — Develop requirements

The BA team drafts requirements and the customer signs the baseline. The app enforces that a baselined SRS is immutable. The actual app message is:

> `Requirement is part of an approved SRS baseline and cannot be modified directly. Raise a Change Request.`

This is why the project uses a change request path rather than direct editing.

### Stage C — Analyse and validate

Requirements must be complete, feasible, realizable, and testable. The system stores the 4-point analysis as booleans such as `is_complete`, `is_feasible`, `is_realizable`, and `is_testable`. Stage C cannot advance until each requirement has all four marked true and the impact estimation is approved.

### Stage D — Manage requirements

This is the phase where the RTM and milestone review are maintained. The app expects a completed milestone review before the workflow can move into Stage E.

### Stage E — Change requests and CCB

The app has a real change request lifecycle: `submitted`, `impact_analysed`, `ccb_review`, `approved`, `implemented`, `verified`, `closed`, and `rejected` / `deferred` transitions. A change request stays `suspect` until its linked artifacts are reviewed and cleared.

The CCB quorum rule is real and enforced: a decision from `ccb_review` requires at least three distinct voting members and must include a PM/Quality Manager, a Technical Architect or Reviewer, and a Test Manager/QA role. If quorum is missing, the system refuses the transition.

Customer sign-off matters. The customer is a real authority in the workflow because the SRS baseline and change decisions are customer-facing. If the customer does not sign or the baseline is not signed, the release gate will not be considered clear.

## 5. Design baseline

Before design can be treated as frozen, the app expects the design to be traceable to approved requirements and to show the major checks that matter for an e-commerce platform, including payment state handling, idempotency, atomic inventory reservation, API contract validation, and auditability.

The key design rule is that a design or architecture review cannot be treated as final if it is not linked to the approved requirement set. This keeps the work product anchored to the baseline instead of drifting away from signed commitments.

## 6. Development and verification

Development and verification are recorded as part of the app:

- code review records are captured in the review process;
- test execution status is recorded in the test management flow;
- evidence feeds the release gate decision;
- the release gate engine does not accept a green decision when mandatory checks are failing.

The real gate codes are a direct check on the app’s release readiness. If the APP shows a blocked release, the reason is usually one of the mandatory gates, especially `GATE-DEFECT`, `GATE-TEST`, `GATE-SRS-BASELINE`, or `GATE-CR-OPEN`.

## 7. Defect management

The defect system supports category, sub-type, severity, phase injected, and phase detected. In e-commerce, transaction defects are treated specially because they can cause financial impact. The app enforces special handling for transaction sub-types and severity-high/critical blockers.

Examples from the seeded data include the requirement `REQ-01-001` and defect `DEF-01-001`, which mark the duplicate-payment risk as a critical release blocker. The release gate engine checks for open critical or high transaction defects and can set the release decision to `BLOCKED`.

Example defect lifecycle:

1. Defect logged with category and sub-type.
2. Severity assessed and assigned.
3. Root cause or phase injected and phase detected captured.
4. Corrective action planned or closed.
5. Release gate re-evaluated.

Transaction sub-types are treated more severely than general software defects because they affect money movement, inventory, or customer trust.

## 8. Metrics and release readiness

The app uses real quality metrics and a release gate engine rather than a single generic score. The issue is not simply whether a weighted score is high; the mandatory gates must also pass.

Examples of the checks in the engine:

- `GATE-REQ`: mandatory requirements have approval
- `GATE-DESIGN`: design reviews passed and baselined
- `GATE-CODE`: required code reviews complete
- `GATE-TEST`: mandatory test cases passed
- `GATE-DEFECT`: zero open critical/high transaction defects
- `GATE-SEC`: security verification requirements met
- `GATE-METRICS`: quality thresholds met
- `GATE-EVIDENCE`: verification evidence complete
- `GATE-SRS-BASELINE`: customer-signed baseline exists
- `GATE-CR-OPEN`: no pending change request blocking the release

The real release decision values are `BLOCKED`, `READY_FOR_APPROVAL`, and `APPROVED`. In plain management language, these map loosely to No-Go, Conditional, and Go, but the app is explicit: a blocked release is a hard no-go because at least one mandatory check failed.

## 9. Reporting and improvement

The project includes reporting and improvement workflows through reports, CAPA, and audit outputs. Reports can be generated in Excel, CSV, PDF, and HTML forms depending on the page and the feature in use. CAPA items are raised where corrective or preventive action is needed and tracked until closure.

The app also includes a record of decisions and actions so management can review the sequence of approvals, defects, and release decisions rather than relying on memory.

## 10. Audit trail and records

The app records key actions automatically, including requirement changes, approvals, review status changes, change request transitions, and release gate calculations. The audit trail is designed to be append-only and cannot be altered in normal operation.

This is important because quality evidence is only useful if it can be trusted. The system stores time, actor, and action, rather than leaving an unprovable spreadsheet trail.

## 11. Quality factors

For e-commerce quality, the most important factors are not generic checklists but the business risks that threaten revenue and trust:

- reliability: no duplicate or missing payments
- correctness: prices and order totals must match approved rules
- security: no plaintext payment data, no weak handling of customer credentials
- data integrity: inventory and order state must remain consistent
- testability: defects must be reproducible and verifiable
- maintainability: review and traceability must survive change

## 12. End-to-end worked example

Use the seeded example requirement `REQ-01-001`.

1. Idea: The checkout system must prevent duplicate payment processing when the same webhook is retried.
2. Stage A: PM identifies the requirement provider and assigns the lead BA. An elicitation plan is approved.
3. Stage B: The BA team writes the SRS and flags the assumption that a unique idempotency key is required. The customer reviews the SRS and signs the baseline.
4. Stage C: Architect and QA review the requirement. The 4-point feasibility analysis is marked complete. The CDO assesses impact, and the CEO approves the impact estimate.
5. Stage D: RTM records the link from requirement to test, defect, and release evidence. Milestone review confirms the traceability is consistent.
6. Stage E: A change request is raised if a requirement change is needed. The CR is reviewed by the CCB and must clear suspect artifacts before closure.
7. Release gate: A defect such as `DEF-01-001` can send the release to `BLOCKED` under `GATE-DEFECT`.

In the current demo data, `REQ-01-001` is the canonical example of a requirement that is proven to be important, but also one that can be blocked by a release gate if the evidence is insufficient or the defect remains open.

## 13. Glossary and FAQ

### Glossary

- CCB: Change Control Board, the review body that decides on changes and risk.
- CAPA: Corrective and Preventive Action, the process for removing root causes and preventing recurrence.
- CDO: Chief Delivery Officer, the role that assesses impact on commitments.
- DRE: Defect Removal Efficiency, the extent to which defects are found before release.
- PM: Project Manager, the role accountable for plan, traceability, and stage discipline.
- QMS: Quality Management System, the control framework used in the app.
- RTM: Requirements Traceability Matrix, the link between requirement, design, code, test, and defect.
- SRS: Software Requirements Specification, the requirement baseline used for approval and sign-off.
- UAT: User Acceptance Testing, the customer-facing final validation step.

### FAQ

1. Why can’t I approve my own requirement? Because the app enforces separation of duties.
2. What happens if the customer does not sign? The baseline is not considered complete, and the release gate stays at risk.
3. Can a baselined requirement be changed? Only through a controlled change request.
4. What makes the release gate turn red? A mandatory gate like `GATE-DEFECT`, `GATE-TEST`, or `GATE-SRS-BASELINE` fails.
5. Why is there a 3-member CCB quorum? To avoid single-person decision making.
6. What is a suspect artifact? A work product that may be affected by a change and must be rechecked.
7. Why is the RTM important? It proves the requirement is linked to evidence and not just a document on a shelf.
8. What is the system’s view of release “Go” or “No-Go”? The system uses `BLOCKED`, `READY_FOR_APPROVAL`, and `APPROVED`.
9. What if a requirement conflict remains open? The workflow cannot move forward.
10. Why do we grid by severity? Because high-risk defects can cause loss of trust or money.
11. Is this formally certified? No. The app is a prototype and demo-grade workflow, not a formally assessed certification system.
12. What is the purpose of the audit trail? To preserve evidence in the order it happened.
13. Can a project skip Stage A? No. The workflow is sequential and gate-based.
14. Who decides the final release readiness? The app and the accountable approvers, depending on the gate and role.
15. Why are transaction defects special? Because they affect money movement and customer trust.

## 14. Known limitations

This project is a demonstration-grade quality management tool, not a production payment system. Known limitations include:

- demo-grade authentication and persona-based access rather than a full enterprise IAM implementation;
- SQLite used as the working data store rather than a production-grade enterprise database;
- no live payment gateway integration in the application workflow;
- no formal standards certification or outside assessment;
- content is representative and realistic for training and demo purposes.

The result is a functioning QMS prototype that reflects real process governance and stage gating without claiming industry certification or production-scale payment processing.
