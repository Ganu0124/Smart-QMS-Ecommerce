# ShopAssure QMS — 10-Minute Live Demonstration Script

**Title**: Live Demonstration of ShopAssure Quality Management System & Requirements Development Module  
**Audience**: Course Faculty, Review Panel, and Classmates  
**Time Limit**: Exactly 10 minutes (0:00 to 10:00)  
**Presenter Note**: Follow the minute-by-minute timeline below. The script is structured around **Four Critical Enforcement Moments** where the QMS deliberately rejects unauthorized or invalid actions to prove server-side policy enforcement.

---

## Pre-Demo Checklist (2 Minutes Before Starting)

1. Open PowerShell and start both servers:
   ```powershell
   npm start
   ```
2. Open Google Chrome at [http://127.0.0.1:5173/](http://127.0.0.1:5173/).
3. Confirm the backend is responsive at [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs).
4. Verify the top right navigation bar displays the **Persona Switcher** dropdown (`Alex Mercer (CEO)`).
5. Have the `exports/` folder open in Windows File Explorer as a fallback.

---

## Walkthrough Timeline (0:00 – 10:00)

```
0:00 ─── 1:00  Problem & 7-Phase Flow Overview
1:00 ─── 2:30  Stage A: Provider Identification & Team Assignment
2:30 ─── 4:30  Stage B: Requirements Authoring & [FAILURE MOMENT 1 & 2]
4:30 ─── 6:00  Stage C: 4-Point Feasibility & Executive Commitment Approval
6:00 ─── 7:30  Stage D: Bi-Directional RTM & Traceability Gaps
7:30 ─── 9:00  Stage E: Change Control Board Quorum & [FAILURE MOMENT 3]
9:00 ─── 10:00 Release Readiness Gate & [FAILURE MOMENT 4] + Q&A Wrap-up
```

---

### Minute 0:00 – 1:00: Problem Context & The QMS Lifecycle
- **What to Click**: Start on the Landing Page ([http://127.0.0.1:5173/](http://127.0.0.1:5173/)), then click **Launch QMS Workspace** to go to the Dashboard ([http://127.0.0.1:5173/dashboard](http://127.0.0.1:5173/dashboard)).
- **Persona**: `Alex Mercer (CEO)`.
- **What to Say**:
  > *"Good morning. In high-concurrency e-commerce development, software quality is not an afterthought—it is a financial imperative. When checkout code fails, customers are double-charged by webhook race conditions, carts are miscalculated, and inventory is oversold. ShopAssure QMS replaces chaotic spreadsheets with a server-enforced, closed-loop lifecycle: PLAN, DEFINE, EXECUTE, VERIFY, MEASURE, REPORT, and IMPROVE. Today, we will demonstrate the entire Requirements Development & Management procedure live."*
- **What Audience Sees**: Executive dashboard showing Quality Objectives, Software Development Metrics (DevP, CRe, DocRe, DRE), Defect Severity distribution, and Release Gate status.

---

### Minute 1:00 – 2:30: Stage A — Provider Identification & Team Setup
- **What to Click**: In the sidebar, click **Requirements (RDM)** ([http://127.0.0.1:5173/rdm](http://127.0.0.1:5173/rdm)). Notice the 5-stage stepper at the top. Click the **Providers** tab.
- **Persona Switch**: In the top navbar, change Persona to **Marcus Brody (Delivery Head)**.
- **What to Say**:
  > *"According to our organization's procedure, Requirements Development cannot begin ad-hoc. Stage A must identify who provides requirements before development starts. Here, Marcus Brody, as Delivery Head, assigns Alice Chen as Lead Business Analyst and establishes the BA team. In the Provider Register below, we have documented customer stakeholders across Payments, Logistics, and Inventory, along with an Elicitation Schedule specifying techniques like Interviews and Prototypes, and objective acceptance criteria."*
- **What Audience Sees**: The active Lead BA banner (`Alice Chen`), the table of registered providers, and scheduled elicitation sessions.

---

### Minute 2:30 – 4:30: Stage B — SRS Authoring & Critical Failure Moments 1 & 2
- **What to Click**: Click on the **SRS** tab, then the **Checklist** tab.
- **Persona Switch**: Switch Persona to **Alice Chen (BA Team)**.

#### ⚡ FAILURE MOMENT 1: Separation of Duties Enforcement
- **Action**: In the Checklist tab, navigate to item `CHK-SIGN-01` (*"Content Verification: Requirement statement reviewed by peer"*). Alice Chen attempts to click **Sign Checklist Item** for a requirement she authored herself.
- **What Happens**: The UI displays a red rejection banner:
  > **Rejection (HTTP 403 Forbidden)**: `"Separation of duties violation: You authored requirement REQ-ECOM-001. The author of a requirement cannot review or sign review checklist items for it."`
- **What to Say**:
  > *"Notice what just happened. Alice Chen is the author of this payment requirement. When she tries to sign off the verification checklist for her own requirement, the server strictly refuses with HTTP 403 Forbidden. The system enforces Separation of Duties: creators cannot self-approve."*

#### ⚡ FAILURE MOMENT 2: Premature Customer Sign-off Blocked
- **Action**: Switch Persona to **Harold Finch (Customer)**. Go to the **SRS** tab and attempt to click **Baseline & Sign-off SRS** while review checklist items remain unverified or stated risks are uncommunicated.
- **What Happens**: The server rejects the action with a clear error:
  > **Rejection (HTTP 400 Bad Request)**: `"Cannot baseline SRS: Requirement Review Checklist is incomplete (11 of 13 items unsigned). All review checklist items must be signed before customer sign-off."`
- **Resolution**: Switch Persona to **David Kim (Test Manager)**, sign off the QA checklist item; switch to **Carlos Mendez (Technical Architect)**, sign off the architecture review; switch to **Diana Vance (PM)**, communicate assumptions and risks. Finally, return to **Harold Finch (Customer)** and click **Sign-off SRS**.
- **What Audience Sees**: SRS is baselined (`v1.0`). An immutable SHA-256 content checksum (`hash: a4f8...`) appears. If any user tries to edit or delete the requirement, the server rejects the edit.

---

### Minute 4:30 – 6:00: Stage C — 4-Point Feasibility & Executive Commitments
- **What to Click**: Click the **Analysis** tab.
- **Persona Switch**: Switch Persona to **Diana Vance (Project Manager)**.
- **What to Say**:
  > *"Now we advance to Stage C: Analyse and Validate Requirements. The Project Manager must verify four specific criteria for every requirement: Complete, Feasible, Realizable, and Testable. If even one requirement misses any of these four flags, Stage C cannot exit."*
- **Action**: Diana Vance checks all 4 flags. Carlos Mendez (Architect) attaches `TAD-ECOM-001` and `DD-ECOM-001`. David Kim attaches Test Plan `TP-ECOM-001`.
- **Persona Switch**: Switch Persona to **Claire Vance (CDO)**, then **Alex Mercer (CEO)**.
- **Action**: Claire Vance enters the impact estimation: Effort: 45 person-days, Schedule impact: 10 days, Cost: \$35,000. Alex Mercer reviews and clicks **Approve Commitment Impact**.
- **What Audience Sees**: Green badge appears: `Commitment Assessment Approved by CEO`. Stage C completes and Stage D unlocks.

---

### Minute 6:00 – 7:30: Stage D — Bi-Directional RTM & Gap Analysis
- **What to Click**: Click the **Traceability** tab ([http://127.0.0.1:5173/rdm](http://127.0.0.1:5173/rdm) -> RTM).
- **Persona Switch**: Switch Persona to **Diana Vance (Project Manager)**.
- **What to Say**:
  > *"Stage D establishes bi-directional consistency across all work products. Here is the live Requirement Traceability Matrix. Notice the toggle: Forward View shows Business Objective → Requirement → Design Review → Code Task (PR) → Test Case → Defect. Backward View shows the reverse chain."*
- **Action**: Point out the KPI tiles at the top:
  - `Requirements with test coverage`: 85%
  - `Traceability completeness`: 80%
  - Point out the yellow `GAP` badge on requirement `REQ-PAY-003` showing missing test cases.
- **Action**: Click the **Export Excel** button in the header. Show that a formatted Excel spreadsheet is downloaded instantly.

---

### Minute 7:30 – 9:00: Stage E — Change Request Governance & Failure Moment 3
- **What to Click**: Click the **Changes** tab ([http://127.0.0.1:5173/rdm](http://127.0.0.1:5173/rdm) -> Changes).
- **Persona Switch**: Switch Persona to **Irene Adler (CCB Member)**.

#### ⚡ FAILURE MOMENT 3: CCB Quorum Enforcement (3 Members Required)
- **Action**: Select Change Request `CR-RDM-001-002` ("Support Apple Pay Biometric Flow"). Open the CCB Review modal. Attempt to submit an approval with only 2 voting board members selected (e.g. Project Manager and Architect only).
- **What Happens**: The server rejects the vote:
  > **Rejection (HTTP 400 Bad Request)**: `"CCB quorum violation: Decision requires at least 3 distinct members voting."` (Mandates: Project Manager, Technical Architect, and Test Manager/QA).
- **Resolution**: Select all 3 required roles, enter the technical rationale, and submit. The status transitions to `Approved`.
- **Action**: Point out the **Suspect Artifact Flags** that automatically appear: *SRS Suspect, Design Suspect, Code Suspect, Test Plan Suspect*.
- **What to Say**:
  > *"Notice how the QMS protects artifact consistency. Approving this change request automatically flagged the architecture, code, and test cases as 'Suspect, needs update'. The CR cannot be closed until the developers and testers clear every suspect flag with a verified revision note."*

---

### Minute 9:00 – 10:00: Release Readiness Gate & Failure Moment 4 (Transaction Defect Blocking)
- **What to Click**: In the sidebar, navigate to **Defects** ([http://127.0.0.1:5173/defects](http://127.0.0.1:5173/defects)), then **Release Gate** ([http://127.0.0.1:5173/release-gate](http://127.0.0.1:5173/release-gate)).
- **Persona Switch**: Switch Persona to **Alex Mercer (Quality Manager / Admin)**.

#### ⚡ FAILURE MOMENT 4: Hard Release Gate Blocking on Classified Transaction Defect (TXN-DUP)
- **Action**: In the Defects Registry, point out `DEF-01-001`. Notice its two-level classification: Category Group `transaction`, Sub-Type `TXN-DUP` (Duplicate payment). Click **Report Defect** and type "duplicate charge on retry" — show how the auto-suggest helper dynamically identifies `TXN-DUP`. Show that submitting a `transaction` defect without a sub-type is rejected by the server (HTTP 422).
- **Action**: Navigate to the **Release Gate** and view `Release v1.0`.
- **What Audience Sees**: The banner reads **NO-GO (DEPLOYMENT BLOCKED)** with a red badge.
- **What to Say**:
  > *"Here is the ultimate verification: our Smart Release Gate. Look at the policies: 100% of tests passed, code reviews are done, but the gate decision is strictly NO-GO. Why? Because Rule GATE-DEFECT specifically inspects our transaction defect taxonomy: it identifies 1 open Critical defect in sub-type [TXN-DUP]—DEF-01-001 ('Critical: Duplicate Payment Deduction Occurs on Concurrent Webhook Retries'). The gate message names the exact sub-type [TXN-DUP] and blocks deployment until idempotency is fixed and retested."*
- **Action**: Switch to **CAPA** ([http://127.0.0.1:5173/capa](http://127.0.0.1:5173/capa)) and show the **Transaction Taxonomy CAPA Prioritization Matrix** where `TXN-DUP` is ranked #1 with 10 severity-weighted risk points, dictating the standard preventive action.
- **Action**: Return to Defects, transition `DEF-01-001` through Retest Passed $\to$ Closed, and re-evaluate the Release Gate.
- **What Audience Sees**: The banner updates to **GO (APPROVED FOR PRODUCTION)**. All gates are green!

---

## Fallback Plan (If Live Server Fails to Start)

If local network or port conflicts prevent launching the dev server during presentation:
1. **Screenshots Folder**: Open [screenshots/](screenshots/) and display:
   - `rdm_overview_1280.png`: Stage stepper and KPI cards.
   - `rdm_rtm_1280.png`: Full bi-directional traceability matrix.
   - `release_gates_1280.png`: Release gate blocking policy.
2. **Exported Documents**: Open [exports/](exports/):
   - [ShopAssure_QMS_Requirements_Management_Master.xlsx](file:///d:/E-comm/exports/ShopAssure_QMS_Requirements_Management_Master.xlsx): Demonstrate the 8 formatted Excel sheets with live formulas and styling.
   - [ShopAssure_QMS_Requirements_Management_Dossier.pdf](file:///d:/E-comm/exports/ShopAssure_QMS_Requirements_Management_Dossier.pdf): Show the ReportLab executive dossier.
   - [ShopAssure_QMS_Requirements_Management_Dossier.html](file:///d:/E-comm/exports/ShopAssure_QMS_Requirements_Management_Dossier.html): Open in browser to show interactive printable report.

