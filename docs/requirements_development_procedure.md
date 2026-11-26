# Procedure for Requirements Development & Management

---

## Summary

| Tasks | Responsibility | Suggested Templates / Checklists | Verification / Validation Mechanism | Review Checklists | Approval Authority |
|---|---|---|---|---|---|
| Assess the impact of requirements on existing commitments | CDO | Estimation | | | CEO |
| Develop project's functional and non-functional requirements | BA Team | SRS Document / Use Case | Review by Stakeholders, Prototype | Requirement Review Checklist | Customer |
| Establish and maintain bi-directional traceability | Project Manager | Requirement Traceability Matrix | Milestone Review | | |
| Manage Change Requests | Project Manager | Change Request Form | CCB | | Customer |

---

## Procedure

### 1. Identify Requirements Provider

> [!NOTE]
> This step is done **prior** to Requirements Development.

- The **Project Manager** or **Delivery Head** should identify the lead Business Analyst and the team who will develop the requirements for the project.
- The **Business Analysis team** should review all artifacts received from the customer and identify the relevant requirement providers in discussion with the customer.
- The **Business Analysis team** should draw up a plan with schedule and eliciting technique for gathering requirements.
- The **Business Analysis team** should establish **objective criteria** for the evaluation and acceptance of requirements.

---

### 2. Develop Customer's Functional and Non-Functional Requirements

> [!IMPORTANT]
> Requirements Development is usually done at the **customer's location**.

- The **Business Analysis team** should elicit customer's needs, expectations, constraints, and external interfaces from each requirement provider.
- The **Business Analysis team** should articulate elicited needs and constraints into unambiguous customer specifications using the **SRS template**.
- The **Business Analysis team** should analyze stated needs, derive unstated needs, and resolve all conflicts (if any).
- The **Business Analysis team** should document all dependencies and develop the **Traceability Matrix** for future use.
- The **Business Analysis team** should ensure review of the drafted SRS by all stakeholders — PM, Tech Arch, customer, etc.
- The **Project Manager** should communicate assumptions and risks to the requirements provider before sign-off.
- All assumptions and risks should be **documented in the SRS** and a **sign-off** obtained from the customer.

---

### 3. Analyse and Validate the Requirements

- The **Project Manager** should analyse the requirements to ensure they are:
  - ✅ Complete
  - ✅ Feasible
  - ✅ Realizable
  - ✅ Testable
- The **Technical Architect** should analyse requirements and produce:
  - Technical Architecture Document
  - Design Document
- The **Test Manager** should analyse the requirements and produce:
  - Test Plan Document

---

### 4. Manage Requirements

> [!NOTE]
> The signed-off SRS forms the **basis for estimating, planning, performing, and tracking** all software project activities throughout the project life cycle.

- The **Project Manager** should ensure consistency between all work products based on the **RTM (Requirements Traceability Matrix)**.

---

### 5. Manage Change Requests

> [!WARNING]
> All approved change requests must be reflected consistently across **all impacted documents**.

- Approved change requests should be updated in the **RTM**.
- All impacted documents must be updated, including:
  - SRS
  - Design Documents
  - Code
  - Test Plan
  - Test Cases
- The **Project Manager** is responsible for maintaining consistency between all work products.

---

## Outputs

| # | Output |
|---|---|
| 1 | Signed-off Requirements Document (with stated assumptions and risks) |
| 2 | Revised Estimation and Revised Plan |
| 3 | RTM (Requirements Traceability Matrix) |
| 4 | Test Plan |

---

## See Also

- [Requirements Elicitation Guideline](#)
- [Review Procedure](#)
- [Estimation Procedure](#)

