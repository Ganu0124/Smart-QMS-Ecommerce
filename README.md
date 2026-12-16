# ShopAssure QMS — E-Commerce Quality Management Suite

<div align="center">

**Software Quality. Verified at Every Stage.**  
*A prototype Software Quality Management System (QMS) engineered for high-concurrency e-commerce development organizations, structured across the PLAN → DEFINE → EXECUTE → VERIFY → MEASURE → REPORT → IMPROVE lifecycle. Built with FastAPI, SQLite, React, and TypeScript.*

[![Test Suite](https://img.shields.io/badge/Automated%20Tests-88%2F88%20Passed-15803D?style=flat-square)](https://github.com/Ganu0124/Smart-QMS-Ecommerce)
[![Python](https://img.shields.io/badge/Python-3.10%20%7C%203.11%20%7C%203.12-2563EB?style=flat-square&logo=python&logoColor=white)](https://www.python.org/)
[![FastAPI](https://img.shields.io/badge/FastAPI-0.115+-0D9488?style=flat-square&logo=fastapi&logoColor=white)](https://fastapi.tiangolo.com/)
[![React](https://img.shields.io/badge/React-19.0-61DAFB?style=flat-square&logo=react&logoColor=black)](https://react.dev/)
[![TypeScript](https://img.shields.io/badge/TypeScript-5.6-3178C6?style=flat-square&logo=typescript&logoColor=white)](https://www.typescriptlang.org/)
[![Vite](https://img.shields.io/badge/Vite-6.0-646CFF?style=flat-square&logo=vite&logoColor=white)](https://vitejs.dev/)
[![Process Concepts](https://img.shields.io/badge/Process%20Concepts-ISO%2FIEC%2FIEEE%2029148%20%7C%20ISO%2025010-475569?style=flat-square)](docs/QMS_Design.md)
[![License](https://img.shields.io/badge/License-MIT-blue.svg?style=flat-square)](LICENSE)

[Overview & Problem Statement](#1-overview--organizational-problem-statement) •
[Visual Showcase & Screenshots](#2-visual-showcase--screenshots) •
[Quickstart & Installation](#3-quickstart--installation) •
[System Architecture](#4-system-architecture) •
[Requirements Development & Management (RDM)](#5-requirements-development--management-rdm-procedure) •
[Role Matrix & Persona Switcher](#6-role-matrix--qms-persona-switcher) •
[Software Quality Metrics & Release Gate](#7-software-quality-metrics--release-readiness-gate) •
[Automated Tests & Verification](#8-automated-test-suite--verification) •
[Reports & Downloadable Deliverables](#9-reports--downloadable-deliverables) •
[Known Limitations & Prototype Scope](#10-known-limitations--prototype-scope)

</div>

---

## 1. Overview & Organizational Problem Statement

In mission-critical e-commerce platforms, quality failures directly jeopardize customer trust, checkout conversion, and financial integrity. Ad-hoc development teams frequently suffer from:
1. **Incorrect Product & Pricing Information**: Outdated catalog syncs and untracked pricing rules leading to cart checkout discrepancies.
2. **Failed or Duplicate Payment Transactions**: Webhook retry race conditions, lack of idempotency, and concurrent double charges during peak flash sales.
3. **Late-Discovered Defects**: Escaped defects discovered in production or user acceptance testing rather than unit, integration, or architecture review phases.
4. **Inconsistent & Volatile Requirements**: Ambiguous customer expectations, untracked unstated needs, unrecorded requirement conflicts, and missing sign-offs.
5. **Untracked & Informal Reviews**: Code and design reviews completed verbally or over chat without verifiable checklists, separation of duties, or audit trails.

**ShopAssure QMS** replaces fragmented spreadsheets with an automated, server-enforced software quality management system spanning 7 continuous phases:
$$\text{PLAN} \longrightarrow \text{DEFINE} \longrightarrow \text{EXECUTE} \longrightarrow \text{VERIFY} \longrightarrow \text{MEASURE} \longrightarrow \text{REPORT} \longrightarrow \text{IMPROVE}$$

The platform integrates formal requirement provider elicitation, 4-point feasibility analysis, bi-directional traceability (RTM), 3-member Change Control Board (CCB) governance, mathematical quality factors, and automated release blocking gates.

---

## 2. Visual Showcase & Screenshots

The system UI is fully responsive (verified at 1280px desktop, 768px tablet, and 360px mobile viewports). Below are the primary user interfaces:

| Interface | Screenshot Reference | Description |
|---|---|---|
| **RDM Stage Tracker & Overview** | `screenshots/rdm_overview_1280.png` | 5-stage sequential lifecycle stepper (Stages A → E), active gate badges, and KPI tiles. |
| **Bi-directional Traceability (RTM)** | `screenshots/rdm_rtm_1280.png` | Forward/backward traceability chains linking Objective ↔ Req ↔ Design ↔ Code ↔ Test ↔ Defect with gap detection. |
| **Smart Release Readiness Gate** | `screenshots/release_gates_1280.png` | Automated GO / NO-GO policy evaluating 8 quality rules, hard gates, and weighted readiness score. |
| **Tablet Viewport (768px)** | `screenshots/rdm_tablet_768.png` | Responsive responsive layout with mobile drawer navigation and responsive data tables. |
| **Compliance Audit Trail** | `screenshots/rdm_audit_1280.png` | Append-only audit trail logging all lifecycle actions, actor IDs, timestamps, and entity diffs. |

*Additional screen captures available in the [screenshots/](screenshots/) folder.*

---

## 3. Quickstart & Installation

### Prerequisites
- **Python**: 3.10, 3.11, or 3.12 (tested and verified on Python 3.12)
- **Node.js**: 18+ or 20+ and `npm`
- **Operating System**: Windows (PowerShell scripts included), macOS, or Linux (Bash scripts included)

### Step 1. Clone & Setup Dependencies

```bash
# Clone the repository
git clone https://github.com/Ganu0124/Smart-QMS-Ecommerce.git
cd Smart-QMS-Ecommerce

# Python Virtual Environment Setup
python -m venv venv

# Windows Activation:
.\venv\Scripts\Activate.ps1
# macOS/Linux Activation:
# source venv/bin/activate

# Install Python backend dependencies (including openpyxl & reportlab)
pip install -r requirements.txt

# Install Frontend dependencies
cd frontend
npm install
cd ..
```

### Step 2. Run the Full Application (Single Command)

**Windows (PowerShell):**
```powershell
npm start
# or: .\scripts\start-all.ps1
```

**macOS / Linux (Bash):**
```bash
npm run start:sh
# or: bash scripts/start-all.sh
```

**Default Service Endpoints:**
- **Frontend Web Application**: [http://127.0.0.1:5173/](http://127.0.0.1:5173/)
- **Backend API Server**: [http://127.0.0.1:8000/](http://127.0.0.1:8000/)
- **Interactive OpenAPI Documentation (Swagger UI)**: [http://127.0.0.1:8000/docs](http://127.0.0.1:8000/docs)
- **Alternative ReDoc API Documentation**: [http://127.0.0.1:8000/redoc](http://127.0.0.1:8000/redoc)

### Step 3. Run Pre-Flight Diagnostics (Doctor)

Verify all runtimes, ports, packages, node modules, and database health with a single command:
```powershell
npm run doctor
```
This runs 15 automated pre-flight checks covering: Python version, Node.js version, virtual environment integrity, backend dependencies, frontend packages, database PRAGMA integrity, port availability (8000 and 5173), and live service health.

### Step 4. Run All Automated Tests (Single Command)

```powershell
npm test
# Runs 88 backend automated tests across 7 test suites + frontend TypeScript and Vite production build
```

### Step 5. Reset Demo Data to Verified E-Commerce Baseline

To restore the database to a verified clean or seeded baseline:
```powershell
npm run db:reset
```

---

## 4. System Architecture

ShopAssure QMS employs a clean, layered architecture separating business rules, persistence, and client presentation.

### 4.1 System Topology Diagram

```mermaid
graph TD
    subgraph Client["Presentation Layer (Client Browser)"]
        UI["React 19 + TypeScript SPA"]
        Tailwind["Tailwind CSS + Lucide Icons"]
        Router["React Router v7"]
        PersonaBar["Persona & Role Switcher (X-User / X-Role)"]
    end

    subgraph Backend["Application Layer (FastAPI REST Server)"]
        API["FastAPI 0.115+ Router Engine"]
        AuthMiddleware["Auth & RBAC Dependency Guard"]
        GateEngine["Release Gate & Readiness Engine"]
        RDMService["RDM Workflow & State Machine"]
        ExcelService["ReportLab PDF & openpyxl Excel Exporters"]
        AuditService["Append-Only Audit Logger"]
    end

    subgraph Data["Persistence Layer"]
        SQLite["SQLite 3 Database (smart_qms.db, WAL Mode)"]
        SQLAlchemy["SQLAlchemy 2.0 ORM Models"]
        DiskExports["Exports Directory (/exports)"]
    end

    UI -->|HTTP / JSON REST API| API
    PersonaBar -->|Header Injection| AuthMiddleware
    API --> AuthMiddleware
    AuthMiddleware --> RDMService
    AuthMiddleware --> GateEngine
    RDMService --> SQLAlchemy
    RDMService --> AuditService
    RDMService --> ExcelService
    ExcelService --> DiskExports
    SQLAlchemy --> SQLite
```

### 4.2 Folder Structure

```
Smart-QMS-Ecommerce/
├── backend/
│   ├── app/
│   │   ├── core/           # Configuration, security, dependencies, RBAC
│   │   ├── database/       # SQLite connection, session engine, seeding
│   │   ├── models/         # SQLAlchemy ORM models (Requirement, Review, Defect, RDM, etc.)
│   │   ├── routers/        # FastAPI endpoints (rdm.py, release_gate.py, defects.py, etc.)
│   │   ├── schemas/        # Pydantic v2 validation models and contracts
│   │   └── services/       # Gate engine, RDM state transitions, Excel/PDF generators
│   └── tests/              # 79 automated backend tests across 6 pytest suites
├── frontend/
│   ├── src/
│   │   ├── components/     # Reusable UI controls, KPI cards, tables, modal dialogs
│   │   ├── context/        # AuthContext, ThemeContext
│   │   ├── pages/          # RequirementsDevelopmentPage, DashboardPage, ReleaseGatePage, etc.
│   │   └── api.ts          # Centralized typed HTTP API client with persona injection
│   └── package.json
├── docs/                   # Course design document, traceability matrix, demo script
├── exports/                # Generated Excel workbooks, CSV sheets, PDF dossier, HTML
├── screenshots/            # UI screenshots across resolutions
├── scripts/                # start-all and run-tests scripts (PowerShell & Bash)
├── requirements.txt        # Backend dependencies with pinned versions
└── package.json            # Root workspace orchestration (npm start / npm test)
```

---

## 5. Requirements Development & Management (RDM) Procedure

The RDM module enforces the organization's formal 5-stage procedure as a server-side state machine. Stages must be completed sequentially before advancing:

```mermaid
stateDiagram-v2
    [*] --> StageA: Project Initiation
    state "Stage A: Identify Requirements Provider" as StageA {
        A1: Assign Lead BA & Team (Delivery Head / PM)
        A2: Identify Requirement Providers
        A3: Establish Elicitation Plan & Schedule
        A4: Define Objective Acceptance Criteria
    }

    StageA --> StageB: Gate A Exit: Lead BA assigned, plan & criteria approved
    state "Stage B: Develop Functional & Non-Functional Reqs" as StageB {
        B1: Elicit Needs & Constraints via SRS Template
        B2: Derive Unstated Needs & Resolve Conflicts
        B3: Document Dependencies & Prototype Records
        B4: Stakeholder Review Checklist (Separation of Duties)
        B5: Communicate Assumptions & Risks to Customer
        B6: Obtain Customer Sign-Off & Create Immutable SHA-256 Baseline
    }

    StageB --> StageC: Gate B Exit: Signed SRS baseline & review checklist verified
    state "Stage C: Analyse and Validate Requirements" as StageC {
        C1: 4-Point Feasibility (Complete, Feasible, Realizable, Testable)
        C2: Technical Architecture & Design Document Attachment
        C3: Master Test Plan Reference Attachment
        C4: CDO Impact Estimation & Plan Revision (CEO Approved)
    }

    StageC --> StageD: Gate C Exit: 4-point analysis complete & CEO estimation sign-off
    state "Stage D: Manage Requirements" as StageD {
        D1: Baselined SRS Governs Estimating & Scheduling
        D2: Maintain Bi-Directional RTM (Req ↔ Design ↔ Code ↔ Test)
        D3: Conduct Milestone Reviews & Gap Audits
    }

    StageD --> StageE: Gate D Exit: Active lifecycle management
    state "Stage E: Manage Change Requests (CR)" as StageE {
        E1: Submit Change Request & Assess Multi-Artifact Impact
        E2: Change Control Board (CCB) 3-Member Quorum Review
        E3: Customer Formal Approval of Change Request
        E4: Propagate 'Suspect, Needs Update' Flags (SRS, Design, Code, Test)
        E5: Clear Suspect Flags with Revision Notes before CR Closure
    }
```

---

## 6. Role Matrix, System Roles & Demo Persona Switcher

### 6.1 Demo Personas vs. System Roles

ShopAssure QMS strictly distinguishes between **Demo Personas** and **System Roles**:

1. **System Roles (Cryptographically Enforced RBAC)**:
   - Stored in the database `users` table and signed in JWT Bearer tokens upon `POST /api/auth/login`.
   - Permissions are data-driven (`app/core/roles.py`), mapping 13 canonical roles to granular permissions.
   - Every mutating endpoint strictly checks permissions on the backend.
   - Unauthorised attempts return **HTTP 403 Forbidden** naming the required roles:
     ```json
     {
       "error": {
         "code": "FORBIDDEN",
         "message": "Access denied: Action requires role(s): ['QA Lead', 'Delivery Head']. Your role is 'Developer'.",
         "details": {}
       }
     }
     ```

2. **Demo Personas (Browser-Based Evaluator Switcher)**:
   - For rapid demonstration and evaluator testing, the frontend navbar includes an **Authority / Persona Switcher**.
   - When a persona is selected, requests include `X-User` and `X-Role` headers.
   - The backend validates the persona, maps it through canonical normalization, and dynamically evaluates permissions for that specific operational context without requiring repetitive logouts and logins.

### 6.2 The 13 Organizational Roles

| Role Code / Title | Organizational Responsibility | Key Permissions & Authority |
|---|---|---|
| **CEO** | Chief Executive Officer | Strategic objectives oversight, executive reports, final estimation sign-off. |
| **CDO** | Chief Delivery Officer | Delivery governance, effort/cost impact assessments (Stage C), executive release review. |
| **Delivery Head** | Delivery Head | Project milestone sign-offs, cross-project delivery tracking, release authorization. |
| **Project Manager** | Project Manager | Project scheduling, task assignment, quality plan management, risk communication. |
| **BA Team** | Lead BA & Business Analysts | Requirement elicitation, SRS drafting, acceptance criteria, conflict resolution. |
| **Technical Architect** | Technical Architect / Reviewer | Architecture reviews, design checklist verification, design baselining, CCB voting. |
| **Test Manager** | Test Manager / QA Director | Test strategy, master test plans, test execution sign-off, CCB voting. |
| **Customer** | Customer / Stakeholder | Requirement review, customer baseline sign-off (immutable SHA-256), CR approval. |
| **CCB Member** | Change Control Board Member | Evaluating Change Requests under 3-member quorum rules (Stage E), approving impact. |
| **Developer** | Software Developer | Implementing code tasks, submitting PRs, defect fixes, unit test coverage. |
| **QA Lead** | QA Lead / Quality Manager | Quality assurance oversight, release gate evaluation, audit verification, CAPA management. |
| **Tester** | QA Tester / SDET | Test case execution, defect identification and logging, retest verification. |
| **Administrator** | System Administrator | Full system configuration, user provisioning, database re-seeding, global settings. |

> **Separation of Duties Rule**: The server enforces that a requirements author (e.g. Alice Chen) cannot review or sign verification checklist items for their own requirement. Attempts return HTTP `403 Forbidden` (`check_separation_of_duties`).

---

## 7. Unified Unique ID System (`<ORG>-<PROJECT>-<TYPE>-<NNNN>`)

ShopAssure QMS implements a single, enterprise-grade unique identification system across the entire quality lifecycle:

### 7.1 ID Format & Architecture
$$\mathbf{\langle ORG \rangle - \langle PROJECT \rangle - \langle TYPE \rangle - \langle NNNN \rangle}$$
- **`ORG`**: Configurable organization code (default: `AMS`, configurable via `QMS_ORG_PREFIX` or `QMS_ORG_NAME`).
- **`PROJECT`**: Configurable project code (e.g., `ECOM` or `ECOMM-CORE`).
- **`TYPE`**: One of the 17 standardized artifact types:
  - `REQ` (Requirements), `DES` (Design Reviews), `CODE` (Dev Tasks/Code), `TST` (Test Cases), `DEF` (Defects), `CR` (Change Requests), `CCB` (CCB Decisions), `EST` (Impact Estimations), `RVW` (General Reviews), `FND` (Findings), `BSL` (Baselines), `MIL` (Milestones), `CAPA` (Corrective Actions), `AUD` (Audit Entries), `RPT` (Reports), `ELI` (Elicitation Plans), `PRV` (Providers).
- **`NNNN`**: 4-digit zero-padded sequential integer (e.g., `0001`, `0002`).

### 7.2 Core Guarantees
1. **Server-Generated Only**: IDs are generated strictly by the backend counter engine (`app/core/id_generation.py`); clients cannot supply or override them.
2. **Concurrency-Safe**: Increment operations run inside thread-locked atomic database transactions backed by `id_counters` table.
3. **No Reuse**: Numbers increment monotonically; deleted records never free sequence numbers for re-allocation.
4. **Database Unique Constraint**: Enforced at the persistence layer (`unique=True, index=True`).
5. **Legacy ID Migration**: Existing records preserve their legacy codes in `legacy_id` while acquiring canonical QMS IDs.
6. **Global Search-by-ID**: The navbar includes a live search box (`GET /api/system/search?query=...`) supporting instant lookups by canonical QMS ID, legacy code, or title.

---

## 7. Software Quality Metrics & Release Readiness Gate

The system calculates 4 standardized quality metrics and evaluates 8 release gating policies:

### 7.1 Mathematical Software Quality Metrics

1. **Development Productivity (DevP)**:
   $$\text{DevP} = \frac{\text{Delivered Function Points}}{\text{Effort (Person-Months)}} \quad (\text{Target} \ge 12.0)$$
2. **Cost of Rework (CRe)**:
   $$\text{CRe} = \left(\frac{\text{Rework Hours}}{\text{Total Project Hours}}\right) \times 100\% \quad (\text{Target} \le 15.0\%)$$
3. **Documentation Rework (DocRe)**:
   $$\text{DocRe} = \left(\frac{\text{Pages Modified Post-Baseline}}{\text{Total Document Pages}}\right) \times 100\% \quad (\text{Target} \le 10.0\%)$$
4. **Defect Removal Efficiency (DRE)**:
   $$\text{DRE} = \left(\frac{D_{\text{pre}}}{D_{\text{pre}} + D_{\text{post}}}\right) \times 100\% \quad (\text{Target} \ge 95.0\%)$$

### 7.2 Release Gate Policy Rules (10 Automated Rules)

The release engine evaluates 10 automated rules combining mandatory Hard Gates and quality Soft Gates:

| Gate Rule ID | Policy Description | Gate Type | Enforcement Logic |
|---|---|---|---|
| `GATE-REQ` | Mandatory Requirements Formally Approved | **HARD GATE** | Rejects release if any mandatory functional/non-functional requirement lacks approval. |
| `GATE-DESIGN` | Design Reviews Passed & Baselined | **HARD GATE** | Rejects release if 10-point architectural checklist is incomplete or unpassed. |
| `GATE-CODE` | 100% Peer Code Review Sign-off | **HARD GATE** | Rejects release if any PR is unapproved or violates dual-control author review prohibition. |
| `GATE-TEST` | Automated Test Execution & Pass Rate | **HARD GATE** | Rejects release if any test fails or overall pass rate drops below threshold. |
| `GATE-DEFECT` | Critical & High Defect Absence | **HARD GATE** | Rejects release if any Critical defect is open or open High defects exceed 2. |
| `GATE-SEC` | Security Verification & Compliance | **HARD GATE** | Rejects release if security test scenarios fail or open security defects exist. |
| `GATE-METRICS` | Quality Metrics Meet Thresholds | Soft Gate | Verifies test pass rate $\ge 90\%$ and requirements approval rate $\ge 80\%$. |
| `GATE-EVIDENCE` | Traceability & Audit Trail Evidence | Soft Gate | Verifies test execution evidence and audit ledger activity. |
| `GATE-SRS-BASELINE` | Baselined & Signed-off SRS Required | **HARD GATE** | Rejects release if SRS baseline is missing or Stage B incomplete. |
| `GATE-CR-OPEN` | Zero Open Change Requests in Review | **HARD GATE** | Rejects release if any CR remains unapproved or has uncleared suspect links. |

---

## 8. Automated Test Suite & Verification

The project includes an end-to-end automated test suite executing against isolated SQLite databases:

```powershell
npm test
```

### Verified Test Breakdown (79 Tests, 100% Pass Rate)

| Test Module | Test Count | Scope of Verification |
|---|---|---|
| **`tests/test_phase1_foundation.py`** | **9 tests** | Canonical ID format (`<ORG>-<PROJECT>-<TYPE>-<NNNN>`), all 17 types, concurrent uniqueness, no reuse upon deletion, legacy migration links, 13-role normalization, data-driven 403 error shape, audit write logging, and optimistic concurrency (409 conflict). |
| **`tests/test_defect_taxonomy.py`** | **19 tests** | Two-level defect classification, mandatory sub-type validation (422 rejection), all 7 sub-types (`TXN-DUP`, `TXN-FAIL`, `TXN-AMT`, `TXN-STATE`, `TXN-INV`, `DAT-PROD`, `DLV`), legacy `payment_transaction` migration, release gate blocking naming `TXN-DUP`, DRE formula, CAPA risk ranking order, and keyword auto-suggest helper. |
| **`tests/test_rdm_workflow.py`** | **16 tests** | Task matrix, role switcher (403 tests), separation of duties, stage progression gates (A→E), baseline immutability & SHA-256 checksums, CCB 3-member quorum, customer sign-off, suspect propagation, RTM forward/backward calculation, Excel & PDF exports. |
| **`tests/test_phase2_auth_db.py`** | **13 tests** | Database initialization, bcrypt hashing, JWT authentication, RBAC authorization, foreign key cascading. |
| **`tests/test_phase3_qa_req_reviews.py`** | **13 tests** | Quality objectives, requirement version history, 10-point checklist baselines, design review rework flows. |
| **`tests/test_software_metrics.py`** | **10 tests** | DevP, CRe, DocRe, DRE calculations, division-by-zero guards, and reports generation. |
| **`tests/test_all_features.py`** | **8 tests** | Complete QMS flow, release gate hard blocking, defect lifecycle, webhook retry simulator, audit log verification. |
| **Frontend Production Build** | **Vite + tsc** | 0 TypeScript errors, 0 build warnings (`tsc -b && vite build`). |

---

## 9. Reports & Downloadable Deliverables

The system generates styled, audit-ready deliverables saved in the `exports/` folder and streamable via API and UI:

- [ShopAssure_QMS_Requirements_Management_Master.xlsx](file:///d:/E-comm/exports/ShopAssure_QMS_Requirements_Management_Master.xlsx): **Consolidated Master Workbook** (8 corporate-styled sheets with frozen headers, zebra striping, and auto-fitted columns).
- [ShopAssure_QMS_Requirements_Management_Dossier.pdf](file:///d:/E-comm/exports/ShopAssure_QMS_Requirements_Management_Dossier.pdf): **Executive PDF Dossier** (ReportLab layout with KPI cards, Task Responsibility Matrix, RTM forward chain sample, and CCB log).
- [ShopAssure_QMS_Requirements_Management_Dossier.html](file:///d:/E-comm/exports/ShopAssure_QMS_Requirements_Management_Dossier.html): **Printable Interactive HTML Dossier** (`window.print()` ready).
- [Requirements_Traceability_Matrix_RTM.xlsx](file:///d:/E-comm/exports/Requirements_Traceability_Matrix_RTM.xlsx): Dedicated RTM Workbook.
- [Software_Requirements_Specification_SRS.xlsx](file:///d:/E-comm/exports/Software_Requirements_Specification_SRS.xlsx): Dedicated SRS Workbook.
- [Change_Requests_and_CCB_Log.xlsx](file:///d:/E-comm/exports/Change_Requests_and_CCB_Log.xlsx): Change Control Board Workbook.
- CSV Data Exports: RTM, SRS, Change Requests, Review Checklist, Assumptions & Risks, and Audit Trail.

---

## 10. Known Limitations & Prototype Scope

1. **Identity & Authentication**: The application includes full JWT password-based authentication (`/api/auth/login`). For classroom demonstration ease, it also accepts demo persona headers (`X-User`, `X-Role`). In an enterprise deployment, this would be replaced with enterprise Single Sign-On (SSO / OIDC).
2. **Database Engine**: The prototype uses SQLite 3 with Write-Ahead Logging (`WAL` mode) and a local FastAPI service for zero-dependency local setup. It does not use distributed database clusters.
3. **Simulated External Services**: Payment gateway webhooks, retry race conditions, and distributed inventory lock scenarios are domain scenarios simulated deterministically via local SQLite transactions and test harnesses (not live external Stripe/PayPal APIs or Redis clusters).
4. **Process Standard References**: The workflow uses concepts from **ISO/IEC/IEEE 29148:2018** (Requirements engineering) and **ISO/IEC 25010:2011** (Systems and software quality models). Not formally assessed against these standards; no certification or maturity level is claimed.

---

## 11. Troubleshooting Guide

### 11.1 Pre-Flight Diagnostics (`npm run doctor`)
Run the automated diagnostic doctor script at any time to verify system health:
```powershell
npm run doctor
```
The script performs 15 automated checks with clear PASS/FAIL/WARN badges covering Python, Node.js, venv, dependencies, database schema, and port availability.

### 11.2 Port Conflicts on 8000 or 5173
If port 8000 (FastAPI backend) or port 5173 (Vite frontend) is already in use by a previous or zombie process:
- `npm start` automatically checks for active listeners, displays the process PID, and cleanly terminates the old process before binding.
- To inspect or free ports manually in PowerShell:
  ```powershell
  # Check which process owns port 8000:
  Get-NetTCPConnection -LocalPort 8000 -State Listen | Select-Object OwningProcess
  
  # Terminate process by PID (e.g. PID 1234):
  Stop-Process -Id 1234 -Force
  
  # Check which process owns port 5173:
  Get-NetTCPConnection -LocalPort 5173 -State Listen | Select-Object OwningProcess
  Stop-Process -Id <PID> -Force
  ```

### 11.3 Missing Database Tables or Columns
If SQLite reports `no such table` or `no such column`:
- The application automatically runs non-destructive schema migrations on startup (`init_db(drop_all=False)`), applying missing columns and seeding missing records.
- To perform a complete, clean re-initialization of the database:
  ```powershell
  npm run db:reset
  # Or from backend/:
  cd backend
  ..\venv\Scripts\python.exe -m app.database.init_db --reset
  ```

### 11.4 Python Virtual Environment & Windows Application Control
- Always execute backend commands using the virtual environment's Python executable (`venv\Scripts\python.exe`).
- On Windows systems with Application Control or AppLocker policies, executing standalone `.exe` wrappers (like `pytest.exe`) may trigger `An Application Control policy has blocked this file`. Run pytest via Python module invocation instead:
  ```powershell
  cd backend
  ..\venv\Scripts\python.exe -m pytest -v --disable-warnings tests/
  ```

### 11.5 Node Dependencies or Outdated Build
If the frontend reports missing packages or failed imports:
```powershell
cd frontend
npm install
npm run build
```

---

## 12. Documentation Index

For in-depth evaluation and course submission reviews, consult the companion documents:
- [QMS Design Document](docs/QMS_Design.md): Detailed architectural and mathematical rationale.
- [Procedure Traceability Matrix](docs/Procedure_Traceability.md): Clause-by-clause mapping of the procedure to code and tests.
- [10-Minute Demo Script](docs/Demo_Script.md): Minute-by-minute presentation guide with failure moments.
- [Presentation Outline](docs/Presentation_Outline.md): 14-slide course presentation structure.
- [Verification & Audit Report](docs/Verification_Report.md): Execution logs, test outputs, and responsive verification records.
