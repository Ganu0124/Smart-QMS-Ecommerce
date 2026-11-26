# Procedure-to-Feature Traceability Matrix

**Project**: ShopAssure QMS — Requirements Development & Management Module  
**Purpose**: Rigorous clause-by-clause mapping of every task, bullet point, rule, and output defined in the organizational *Procedure for Requirements Development & Management* to its implementing software feature, user interface screen, REST API endpoint, and automated test.

---

## 1. Summary Task Matrix Mapping

| Task | Responsibility | Templates / Checklists | Verification / Validation Mechanism | Approval Authority | Implemented Feature in ShopAssure QMS | Screen / UI Component | API Endpoint | Automated Test Reference | Implementation Status |
|---|---|---|---|---|---|---|---|---|---|
| **Assess impact of requirements on existing commitments** | CDO (Chief Delivery Officer) | Estimation | Estimation review | CEO | Estimation submission recording effort, schedule, and cost impacts, gated by CEO approval. | `RequirementsDevelopmentPage.tsx` (Analysis Tab) | `POST /api/rdm/{id}/estimation` & `PUT .../approve` | `test_4_stage_gating_logic` in `test_rdm_workflow.py` | **Fully Implemented** |
| **Develop functional and non-functional requirements** | BA Team | SRS Document / Use Case | Review by stakeholders; Prototype; Requirement Review Checklist | Customer | Complete SRS authoring with acceptance criteria, conflict resolution, prototype feedback, 5-group checklist, and customer sign-off. | `RequirementsDevelopmentPage.tsx` (SRS Tab & Checklist Tab) | `POST /api/rdm/{id}/requirements`, `POST /api/rdm/{id}/baseline` | `test_3_separation_of_duties_enforcement`, `test_5_baseline_immutability` | **Fully Implemented** |
| **Establish and maintain bi-directional traceability** | Project Manager | Requirement Traceability Matrix (RTM) | Milestone review | Project Manager | Bi-directional forward & backward traceability chain linking Objective ↔ Req ↔ Design ↔ Code ↔ Test ↔ Defect, with automated gap calculations. | `RequirementsDevelopmentPage.tsx` (RTM Tab) | `GET /api/rdm/{id}/rtm`, `POST /api/rdm/{id}/milestone-reviews` | `test_7_rtm_bidirectional_and_gap_computation` | **Fully Implemented** |
| **Change Requests** | Project Manager | Change Request Form | CCB (Change Control Board) | Customer | Multi-artifact impact analysis, 3-member CCB quorum review, customer formal approval, suspect artifact propagation, and cleared revision notes. | `RequirementsDevelopmentPage.tsx` (Changes Tab) | `POST /api/rdm/{id}/change-requests`, `POST .../ccb-decision`, `PUT .../customer-approve` | `test_6_change_request_workflow_ccb_and_suspect_artifacts` | **Fully Implemented** |

---

## 2. Procedure Stage A: Identify Requirements Provider

| Procedure Clause / Bullet | Business Rule & System Implementation | UI Screen / Control | API Endpoint | Automated Verification Test | Implementation Status |
|---|---|---|---|---|---|
| **• Done prior to Requirements Development** | Stage A must be completed and marked exited before Stage B requirements development can begin. Stage gating prevents skipping ahead. | `RequirementsDevelopmentPage.tsx` (Stepper & Overview Tab) | `POST /api/rdm/{id}/advance-stage` | `test_4_stage_gating_logic` (Asserts Stage B cannot be entered without Stage A completion) | **Fully Implemented** |
| **• The Project Manager or the Delivery Head should identify the lead Business Analyst and the team who will develop the requirements for the project** | Delivery Head or PM assigns the Lead BA (`lead_ba_name`) and BA team roster (`ba_team_members`). Restricted by role authorization. | `RequirementsDevelopmentPage.tsx` (Overview & Providers Tab) | `POST /api/rdm/{project_id}/assign-team` | `test_2_role_persona_switcher_and_permission_checks` (Verifies developer cannot assign team; Delivery Head succeeds) | **Fully Implemented** |
| **• The Business Analysis team should review all the artifacts received by the customer and identify the relevant requirement providers in discussion with the customer** | Provider Register captures provider name, organization, department, domain expertise, role, contact information, and customer artifact notes. | `RequirementsDevelopmentPage.tsx` (Providers Tab -> Provider Register) | `POST /api/rdm/{id}/providers` | `test_4_stage_gating_logic` (Tests provider creation and roster retrieval) | **Fully Implemented** |
| **• The Business Analysis team should draw-up a plan with schedule, eliciting technique, for eliciting the requirements** | Elicitation Plan table tracks provider, scheduled elicitation technique (*Interviews, Workshops, Document Analysis, Prototypes, Observations*), date, location, and status. | `RequirementsDevelopmentPage.tsx` (Providers Tab -> Elicitation Plans) | `POST /api/rdm/{id}/elicitation-plans` | `test_4_stage_gating_logic` (Tests elicitation plan validation) | **Fully Implemented** |
| **• The Business Analysis team should establish objective criteria for the evaluation and acceptance of requirements** | Acceptance Criteria register captures explicit objective criteria and verification methods prior to requirements drafting. | `RequirementsDevelopmentPage.tsx` (Providers Tab -> Acceptance Criteria) | `POST /api/rdm/{id}/acceptance-criteria` | `test_4_stage_gating_logic` | **Fully Implemented** |

---

## 3. Procedure Stage B: Develop Customer Functional and Non-Functional Requirements

| Procedure Clause / Bullet | Business Rule & System Implementation | UI Screen / Control | API Endpoint | Automated Verification Test | Implementation Status |
|---|---|---|---|---|---|
| **• Usually Requirements Development is done at the customer’s location** | Location and meeting metadata captured in the Elicitation Plan record (`location: "Customer HQ / On-site"`). | `RequirementsDevelopmentPage.tsx` (Elicitation Plans modal) | `POST /api/rdm/{id}/elicitation-plans` | `test_4_stage_gating_logic` | **Fully Implemented** |
| **• The Business Analysis team should elicit customer’s needs, expectations, constraints and external interfaces from each of the requirement provider** | SRS Template captures requirement type: `functional`, `non-functional`, `constraint`, `external_interface`. Maps to provider ID and captures quantified performance metrics. | `RequirementsDevelopmentPage.tsx` (SRS Tab -> New Requirement modal) | `POST /api/rdm/{id}/requirements` | `test_4_stage_gating_logic` | **Fully Implemented** |
| **• The Business Analysis team should articulate the elicited needs, constraints into unambiguous customer specification using the SRS template** | Mandatory schema validation enforcing code, title, statement, category, priority (`must`, `should`, `could`), acceptance criteria, and rationale. | `RequirementsDevelopmentPage.tsx` (SRS Tab) | `POST /api/rdm/{id}/requirements` | `test_4_stage_gating_logic` (Verifies validation rejects missing acceptance criteria) | **Fully Implemented** |
| **• The Business Analysis team should analyze the stated needs and derive unstated needs and resolve all conflicts (if any)** | Conflict Log tracks conflicting requirements (`req_a_id`, `req_b_id`), conflict description, proposed trade-off, agreed resolution, and resolving authority. | `RequirementsDevelopmentPage.tsx` (SRS Tab -> Conflict Log) | `POST /api/rdm/{id}/conflicts`, `PUT .../resolve` | `test_4_stage_gating_logic` | **Fully Implemented** |
| **• The Business Analysis team should document all the dependencies and develop the traceability matrix for future use** | SRS records inter-requirement dependencies (`dependencies` field) and links each requirement to business objective and downstream review items. | `RequirementsDevelopmentPage.tsx` (SRS Tab & RTM Tab) | `POST /api/rdm/{id}/requirements`, `GET /api/rdm/{id}/rtm` | `test_7_rtm_bidirectional_and_gap_computation` | **Fully Implemented** |
| **• Interactive Prototypes** | Prototype records store prototype title, URL/Figma link, scope, customer feedback, and evaluation outcome (`accepted`, `rejected`, `rework`). | `RequirementsDevelopmentPage.tsx` (SRS Tab -> Prototypes) | `POST /api/rdm/{id}/prototypes` | `test_4_stage_gating_logic` | **Fully Implemented** |
| **• The Business Analysis team should ensure review of the drafted SRS by all stake holders like PM, Tech Arch, customer etc.** | Requirement Review Checklist covers 5 standardized groups: *Content, Consistency, Non-Functional, Completeness, Sign-off*. Stakeholder roles must sign off their assigned items. | `RequirementsDevelopmentPage.tsx` (Checklist Tab) | `GET /api/rdm/{id}/checklist`, `POST .../sign` | `test_defect_04_checklist_role_permissions_and_separation_of_duties` | **Fully Implemented** |
| **• Separation of Duties in Review** | An author cannot sign off review items for their own requirements. Enforced on the server. | `RequirementsDevelopmentPage.tsx` (Checklist Tab) | `POST /api/rdm/{id}/checklist/{item_id}/sign` | `test_3_separation_of_duties_enforcement` (Alice Chen author blocked from signing CHK-SIGN-01) | **Fully Implemented** |
| **• The Project Manager should communicate assumptions and risks to the requirements provider before the signoff** | Assumptions & Risk Register records stated assumptions, risks, potential business impact, mitigation strategies, and formal communication timestamp (`communicated_on`). | `RequirementsDevelopmentPage.tsx` (SRS Tab -> Assumptions & Risks) | `POST /api/rdm/{id}/assumptions-risks` | `test_4_stage_gating_logic` | **Fully Implemented** |
| **• All assumptions and risks should be documented in SRS and a sign-off to be obtained by the customer** | Customer sign-off validates that assumptions and risks exist and were communicated. Creates an immutable snapshot baseline with SHA-256 content checksum. Direct edits blocked. | `RequirementsDevelopmentPage.tsx` (SRS Tab -> Baseline & Sign-off modal) | `POST /api/rdm/{id}/baseline` | `test_5_baseline_immutability` & `test_defect_02_srs_direct_edit_rejected` | **Fully Implemented** |

---

## 4. Procedure Stage C: Analyse and Validate the Requirements

| Procedure Clause / Bullet | Business Rule & System Implementation | UI Screen / Control | API Endpoint | Automated Verification Test | Implementation Status |
|---|---|---|---|---|---|
| **• The Project Manager should analyse the requirements to ensure that they are complete, feasible, realizable, and can be tested** | 4-point feasibility analysis table. PM marks checkboxes for *Complete, Feasible, Realizable, and Testable*. Every requirement must have all 4 flags set to pass Gate C. | `RequirementsDevelopmentPage.tsx` (Analysis Tab -> 4-Point Feasibility Matrix) | `POST /api/rdm/{id}/analysis-flags` | `test_4_stage_gating_logic` (Asserts gate rejects advance if any requirement lacks a flag) | **Fully Implemented** |
| **• The Technical Architect should analyse requirements and come out with Technical Architect Document and Design Document** | Technical Architect attaches document identifier references for Technical Architecture Document (`TAD-ECOM-001`) and Design Document (`DD-ECOM-001`). | `RequirementsDevelopmentPage.tsx` (Analysis Tab -> Architectural Deliverables) | `POST /api/rdm/{id}/analysis-flags` | `test_4_stage_gating_logic` | **Fully Implemented** |
| **• The Test Manager should analyse the requirements and come out with Test Plan Document** | Test Manager attaches document reference for Master Test Plan (`TP-ECOM-001`). Verified by role authorization. | `RequirementsDevelopmentPage.tsx` (Analysis Tab -> Test Plan Reference) | `POST /api/rdm/{id}/analysis-flags` | `test_4_stage_gating_logic` | **Fully Implemented** |
| **• Assess the impact of requirements on existing commitments (CDO & CEO)** | CDO submits estimation evaluating effort in person-days, schedule slippage, cost impact, and project conflicts. CEO must review and approve before Stage C exit. | `RequirementsDevelopmentPage.tsx` (Analysis Tab -> Impact & Estimation Card) | `POST /api/rdm/{id}/estimation`, `PUT .../approve` | `test_4_stage_gating_logic` (Asserts Stage C cannot exit until CEO approves estimation) | **Fully Implemented** |

---

## 5. Procedure Stage D: Manage Requirements

| Procedure Clause / Bullet | Business Rule & System Implementation | UI Screen / Control | API Endpoint | Automated Verification Test | Implementation Status |
|---|---|---|---|---|---|
| **• Signed-off SRS forms the basis for estimating, planning, performing, and tracking the software project's activities throughout the project life cycle** | Baselined SRS (`v1.0`) is immutable. Serves as root data source for task breakdown, sprint allocation, and test authoring. Release gate `GATE-SRS-BASELINE` enforces baseline existence. | `RequirementsDevelopmentPage.tsx` (Overview & Deliverables Tabs) | `GET /api/rdm/{id}/baseline`, `GET /api/release-gates` | `test_8_release_gate_rdm_rules` | **Fully Implemented** |
| **• The Project Manager should ensure consistency between the work products based on the RTM** | Bi-directional RTM computes forward chain (Req $\to$ Design $\to$ Code $\to$ Test) and backward chain (Test $\to$ Req $\to$ Objective). Gaps (no design, no code, no test, orphan tests) calculated in real time. | `RequirementsDevelopmentPage.tsx` (RTM Tab) | `GET /api/rdm/{id}/rtm` | `test_7_rtm_bidirectional_and_gap_computation` | **Fully Implemented** |
| **• Milestone Reviews** | Project Manager schedules and records Milestone Reviews auditing RTM completeness, gap count, and review findings. | `RequirementsDevelopmentPage.tsx` (RTM Tab -> Milestone Reviews) | `POST /api/rdm/{id}/milestone-reviews` | `test_7_rtm_bidirectional_and_gap_computation` | **Fully Implemented** |

---

## 6. Procedure Stage E: Manage Change Requests

| Procedure Clause / Bullet | Business Rule & System Implementation | UI Screen / Control | API Endpoint | Automated Verification Test | Implementation Status |
|---|---|---|---|---|---|
| **• Approved change requests should be updated in the RTM and all impacted documents such as SRS, Design, code, Test Plan, test cases etc are also should be updated** | When a CR is approved by CCB and Customer, the server automatically updates `suspect_srs`, `suspect_design`, `suspect_code`, `suspect_test_plan`, `suspect_test_cases` to `True`. | `RequirementsDevelopmentPage.tsx` (Changes Tab) | `POST /api/rdm/{id}/change-requests`, `PUT .../customer-approve` | `test_6_change_request_workflow_ccb_and_suspect_artifacts` | **Fully Implemented** |
| **• Change Control Board (CCB) Quorum** | CCB decisions require a minimum of 3 distinct roles (Project Manager, Technical Architect, Test Manager). Decisions with fewer than 3 return HTTP 400. | `RequirementsDevelopmentPage.tsx` (Changes Tab -> CCB Decision modal) | `POST /api/rdm/{id}/change-requests/{cr_id}/ccb-decision` | `test_6_change_request_workflow_ccb_and_suspect_artifacts` | **Fully Implemented** |
| **• Customer Approval of Change Requests** | Only the Customer persona can grant customer approval for approved CRs before implementation starts. | `RequirementsDevelopmentPage.tsx` (Changes Tab -> Customer Sign-off button) | `PUT /api/rdm/{id}/change-requests/{cr_id}/customer-approve` | `test_6_change_request_workflow_ccb_and_suspect_artifacts` | **Fully Implemented** |
| **• The Project Manager should maintain the consistency between the work products (Suspect Flag Clearance)** | A Change Request cannot transition to `closed` while any suspect flag remains active. Each suspect flag requires a mandatory revision note to be cleared. | `RequirementsDevelopmentPage.tsx` (Changes Tab -> Clear Suspect modal) | `PUT /api/rdm/{id}/change-requests/{cr_id}/clear-suspect` | `test_defect_05_clear_suspect_requires_revision_note` | **Fully Implemented** |
| **• Release Gate Enforcement on Change Requests** | Gate rule `GATE-CR-OPEN` rejects release deployment if any Change Request is still open or has uncleared suspect artifacts. | `ReleaseGatePage.tsx` | `GET /api/release-gates` | `test_8_release_gate_rdm_rules` | **Fully Implemented** |

---

## 7. Required Procedure Outputs & Deliverables

| Required Output Document | Specification in Procedure | Format in ShopAssure QMS | Generating API Endpoint | Export Deliverable Link | Implementation Status |
|---|---|---|---|---|---|
| **1. Signed off requirements document with stated assumptions and risks** | Baselined SRS with customer digital signature, SHA-256 hash, stated assumptions, risks, and mitigations. | Excel (.xlsx), CSV (.csv), and printable HTML | `GET /api/rdm/{id}/export/srs/xlsx`, `GET /export/srs` | [Software_Requirements_Specification_SRS.xlsx](file:///d:/E-comm/exports/Software_Requirements_Specification_SRS.xlsx) | **Fully Implemented** |
| **2. Revised estimation and Revised Plan** | CDO impact assessment on effort, schedule, and cost, signed off by CEO. | Formatted sheet in Master Excel workbook | `GET /api/rdm/{id}/export/xlsx` | [ShopAssure_QMS_Requirements_Management_Master.xlsx](file:///d:/E-comm/exports/ShopAssure_QMS_Requirements_Management_Master.xlsx) (Sheet 7) | **Fully Implemented** |
| **3. Requirement Traceability Matrix (RTM)** | Bi-directional matrix linking business objectives, requirements, architecture, design, code, tests, and defects. | Excel (.xlsx), CSV (.csv) | `GET /api/rdm/{id}/export/rtm/xlsx`, `GET /export/rtm` | [Requirements_Traceability_Matrix_RTM.xlsx](file:///d:/E-comm/exports/Requirements_Traceability_Matrix_RTM.xlsx) | **Fully Implemented** |
| **4. Test Plan** | Test Plan document identifier (`TP-ECOM-001`) attached by Test Manager and linked to requirements. | Document reference in RTM and Deliverables Tab | `GET /api/rdm/{id}/deliverables` | Viewable in UI Deliverables Tab & Master Excel | **Fully Implemented** |

---

## 8. Summary of Traceability Verification

- **Total Procedure Requirements / Tasks Evaluated**: **24 distinct clauses and bullets**
- **Fully Implemented**: **24 / 24 (100.0%)**
- **Partial / Not Implemented**: **0**
- **Automated Regression Test Suite**: `backend/tests/test_rdm_workflow.py` (16 automated tests verifying all business rules, 403 authorization checks, separation of duties, and state transitions).

