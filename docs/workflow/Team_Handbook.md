# Team Handbook

This handbook is for BA, developers, QA, PMs, architects, and delivery leadership. It reflects the actual screens and rules in the app and not a generic process document.

## Task cards by role

### Project Manager (PM)

- When: at the start of the project and at each stage gate.
- What to do: assign the lead BA, approve elicitation plans, maintain the RTM, ensure milestone review evidence exists, and manage stage movement.
- Screen: Requirements Development page.
- Record to leave: requirement provider record, elicitation plan approval, SRS baseline, milestone review.
- What blocks you: unresolved conflicts, missing baseline sign-off, missing milestone review, or open change request in review.

### Lead Business Analyst

- When: during requirements capture and review.
- What to do: draft requirements, record assumptions and risks, ensure the SRS is clear and testable.
- Screen: Requirements Development page and review checklist.
- Record to leave: requirement records, version history, checklists, comments.
- What blocks you: author reviewing their own requirement, unresolved conflicts, or missing customer sign-off.

### Technical Architect

- When: before design freeze and during architecture review.
- What to do: verify that the design maps to requirements, check state transitions, and review concurrency and security implications.
- Screen: Design Reviews and Requirements Development.
- Record to leave: design review evidence and architecture decisions.
- What blocks you: design not traceable to the approved requirement set.

### Developer

- When: while coding and before release.
- What to do: implement to the requirement and review code against the requirement set; keep evidence ready for the release gate.
- Screen: Development Tasks, Code Reviews, Test Management.
- Record to leave: code review status, test run status, defect status.
- What blocks you: open mandatory defects, missing review evidence, or failing mandatory tests.

### Tester

- When: before release and for any change impacting acceptance criteria.
- What to do: record test execution, defect association, and release gate evidence.
- Screen: Test Management and Defect Management.
- Record to leave: test case execution records and defect status.
- What blocks you: failed mandatory tests or open critical transaction defects.

### Quality Manager / QA lead

- When: at stage gate and release review.
- What to do: confirm the mandatory gates and release state are correct before approving the final recommendation.
- Screen: Release Gate page and metrics views.
- Record to leave: release gate evaluation and corrective action notes.
- What blocks you: a failing mandatory gate or unresolved evidence gap.

## Checklists

### Requirement review checklist

- Requirement is traceable to a business need.
- Requirement is testable.
- Requirement is clear and not ambiguous.
- Risks and assumptions are documented.
- Requirement is not authored by the same person reviewing it.
- Customer or accountable reviewer has commented and sign-off has been recorded.

### Design baseline checklist

- Design maps to approved requirements.
- State transitions are clear and valid.
- Payment and inventory handling is governed.
- Security and audit requirements are explicit.
- Review evidence is attached.

### Code review checklist

- The code is linked to the correct requirement.
- Accountability is clear.
- The reviewer is not the author.
- Defects are recorded and not hidden.
- Release gate evidence is ready.

### Test record checklist

- Test case is linked to requirement and release target.
- Execution result is recorded.
- Any failure is classified and linked to a defect.
- Evidence is kept with the release record.

### Defect logging checklist

- Category and sub-type are set.
- Severity is assigned.
- Phase injected and phase detected are recorded.
- Corrective action is tracked.
- Release risk is reassessed after closure.

## Do and don’t lists

### Do

- Record assignment and sign-off evidence.
- Keep traceability current.
- Use the real gate names and statuses when discussing progress.
- Treat transaction defects as high-risk until closed.
- Use change requests for baseline changes.

### Don’t

- Do not edit a baselined requirement directly.
- Do not allow the author to sign their own checklist item.
- Do not ignore unresolved conflict or missing customer sign-off.
- Do not approve a release while a mandatory gate is red.
- Do not treat a review as complete without evidence.

## Real server-facing messages to expect

The app will show messages such as:

- `Separation of duties violation: The author of this requirement cannot review or sign review checklist items for it.`
- `Requirement is part of an approved SRS baseline and cannot be modified directly. Raise a Change Request.`
- `CCB quorum violation: Decision requires at least 3 distinct members voting.`
- `Stage B→C requires a customer-signed SRS Baseline.`

These messages are part of the operational guardrails, not optional guidance.
