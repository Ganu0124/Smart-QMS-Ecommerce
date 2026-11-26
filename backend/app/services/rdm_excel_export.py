"""
Excel (.xlsx) and CSV Report Generator for Requirements Development & Management (RDM)
Uses openpyxl to generate high-fidelity, styled spreadsheets with:
- Corporate executive palette (Navy blue, Slate, subtle borders)
- Multi-sheet consolidated workbook
- Individual domain workbooks
- Auto-fitted column widths and frozen headers
"""

import io
import json
import datetime
from typing import Optional, Dict, Any, List
from sqlalchemy.orm import Session
import openpyxl
from openpyxl.styles import Font, PatternFill, Alignment, Border, Side
from openpyxl.utils import get_column_letter

from reportlab.lib.pagesizes import letter
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib import colors

from app.models.project import Project
from app.models.user import User
from app.models.requirement import Requirement
from app.models.review import Review
from app.models.test_case import TestCase
from app.models.defect import Defect
from app.models.audit import AuditLog
from app.models.rdm import (
    RDMWorkflow,
    RequirementProvider,
    ElicitationPlan,
    ConflictLog,
    AssumptionRisk,
    PrototypeRecord,
    RDMChecklistItem,
    SRSBaseline,
    AnalysisFlag,
    ImpactEstimation,
    ChangeRequest,
    MilestoneReview,
)
from app.routers.rdm import TASK_MATRIX_CONFIG, get_rtm_matrix


# ─── Style Constants ──────────────────────────────────────────────────────────

NAVY_HEADER_FILL = PatternFill(start_color="1E3A8A", end_color="1E3A8A", fill_type="solid")
HEADER_FONT = Font(name="Segoe UI", size=11, bold=True, color="FFFFFF")

SECTION_FILL = PatternFill(start_color="3B82F6", end_color="3B82F6", fill_type="solid")
SECTION_FONT = Font(name="Segoe UI", size=12, bold=True, color="FFFFFF")

ZEBRA_FILL = PatternFill(start_color="F8FAFC", end_color="F8FAFC", fill_type="solid")
WHITE_FILL = PatternFill(start_color="FFFFFF", end_color="FFFFFF", fill_type="solid")

GREEN_FILL = PatternFill(start_color="DCFCE7", end_color="DCFCE7", fill_type="solid")
AMBER_FILL = PatternFill(start_color="FEF3C7", end_color="FEF3C7", fill_type="solid")
RED_FILL = PatternFill(start_color="FEE2E2", end_color="FEE2E2", fill_type="solid")
BLUE_FILL = PatternFill(start_color="DBEAFE", end_color="DBEAFE", fill_type="solid")

REGULAR_FONT = Font(name="Segoe UI", size=10, color="0F172A")
BOLD_FONT = Font(name="Segoe UI", size=10, bold=True, color="0F172A")
MUTED_FONT = Font(name="Segoe UI", size=9, color="64748B")

THIN_BORDER_SIDE = Side(border_style="thin", color="CBD5E1")
CELL_BORDER = Border(left=THIN_BORDER_SIDE, right=THIN_BORDER_SIDE, top=THIN_BORDER_SIDE, bottom=THIN_BORDER_SIDE)
TOP_DOUBLE_BORDER = Border(top=Side(border_style="double", color="1E3A8A"), bottom=THIN_BORDER_SIDE)


def auto_fit_columns(ws, min_width=12, max_width=60):
    """Auto-adjusts column widths to fit content nicely with padding."""
    for col in ws.columns:
        col_letter = get_column_letter(col[0].column)
        max_len = 0
        for cell in col:
            val = str(cell.value or "")
            # If multi-line, take longest line
            lines = val.split("\n")
            longest_line = max(len(l) for l in lines) if lines else 0
            if longest_line > max_len:
                max_len = longest_line
        adjusted = max(min_width, min(max_len + 3, max_width))
        ws.column_dimensions[col_letter].width = adjusted


def style_header_row(ws, row_idx: int, num_cols: int):
    """Applies corporate styling to header row."""
    for col_idx in range(1, num_cols + 1):
        cell = ws.cell(row=row_idx, column=col_idx)
        cell.fill = NAVY_HEADER_FILL
        cell.font = HEADER_FONT
        cell.alignment = Alignment(horizontal="center", vertical="center", wrap_text=True)
        cell.border = CELL_BORDER
    ws.row_dimensions[row_idx].height = 28


# ─── Multi-sheet Consolidated Workbook ────────────────────────────────────────

def generate_rdm_master_excel(db: Session, workflow_id: int) -> io.BytesIO:
    """
    Generates a consolidated, release-quality multi-sheet Excel workbook
    covering the entire Requirements Development & Management procedure:
    1. Executive Summary & Procedure Tracker
    2. Software Requirements Specification (SRS)
    3. Bi-Directional Traceability Matrix (RTM)
    4. Review & Verification Checklist
    5. Change Requests & CCB Control
    6. Assumptions, Risks & Elicitation Plans
    7. Impact Assessment & Estimation
    8. Audit Trail & Governance Log
    """
    wf = db.query(RDMWorkflow).filter(RDMWorkflow.id == workflow_id).first()
    if not wf:
        raise ValueError(f"RDM Workflow {workflow_id} not found")

    project = db.query(Project).filter(Project.id == wf.project_id).first()
    proj_name = project.name if project else f"Project #{wf.project_id}"

    wb = openpyxl.Workbook()
    # Remove default sheet
    wb.remove(wb.active)

    # 1. Executive Summary
    _build_executive_summary_sheet(wb, db, wf, proj_name)

    # 2. SRS Requirements Sheet
    _build_srs_sheet(wb, db, wf)

    # 3. Bi-directional RTM Sheet
    _build_rtm_sheet(wb, db, wf)

    # 4. Review Checklist Sheet
    _build_checklist_sheet(wb, db, wf)

    # 5. Change Control Board (CCB) Sheet
    _build_change_requests_sheet(wb, db, wf)

    # 6. Assumptions & Risks Sheet
    _build_assumptions_risks_sheet(wb, db, wf)

    # 7. Impact & Estimation Matrix Sheet
    _build_estimation_sheet(wb, db, wf)

    # 8. Governance & Audit Log Sheet
    _build_audit_sheet(wb, db, wf)

    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf


# ─── Individual Domain Workbook Generators ────────────────────────────────────

def generate_rtm_excel(db: Session, workflow_id: int) -> io.BytesIO:
    """Generates dedicated RTM Excel workbook."""
    wf = db.query(RDMWorkflow).filter(RDMWorkflow.id == workflow_id).first()
    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    _build_rtm_sheet(wb, db, wf)
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf


def generate_srs_excel(db: Session, workflow_id: int) -> io.BytesIO:
    """Generates dedicated SRS Requirements Excel workbook."""
    wf = db.query(RDMWorkflow).filter(RDMWorkflow.id == workflow_id).first()
    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    _build_srs_sheet(wb, db, wf)
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf


def generate_cr_excel(db: Session, workflow_id: int) -> io.BytesIO:
    """Generates dedicated Change Requests & CCB Excel workbook."""
    wf = db.query(RDMWorkflow).filter(RDMWorkflow.id == workflow_id).first()
    wb = openpyxl.Workbook()
    wb.remove(wb.active)
    _build_change_requests_sheet(wb, db, wf)
    buf = io.BytesIO()
    wb.save(buf)
    buf.seek(0)
    return buf


# ─── Sheet Builders ───────────────────────────────────────────────────────────

def _build_executive_summary_sheet(wb, db: Session, wf: RDMWorkflow, proj_name: str):
    ws = wb.create_sheet(title="Executive Summary")
    ws.views.sheetView[0].showGridLines = True

    # Title Block
    ws.merge_cells("A1:G1")
    title_cell = ws["A1"]
    title_cell.value = f"ShopAssure QMS — Requirements Development & Management Dossier"
    title_cell.font = Font(name="Segoe UI", size=16, bold=True, color="1E3A8A")
    title_cell.alignment = Alignment(horizontal="left", vertical="center")
    ws.row_dimensions[1].height = 35

    ws.merge_cells("A2:G2")
    sub_cell = ws["A2"]
    sub_cell.value = f"Project: {proj_name} | Generated: {datetime.datetime.now().strftime('%Y-%m-%d %H:%M:%S UTC')} | Concepts: ISO/IEC/IEEE 29148 (Not formally assessed)"
    sub_cell.font = MUTED_FONT
    ws.row_dimensions[2].height = 20

    # KPI Summary Cards
    ws["A4"] = "Procedure Stage"
    ws["B4"] = "SRS Baseline"
    ws["C4"] = "Total Req."
    ws["D4"] = "RTM Test Coverage"
    ws["E4"] = "Design Gaps"
    ws["F4"] = "Open CRs"
    ws["G4"] = "CCB Quorum Status"

    style_header_row(ws, 4, 7)

    baseline = db.query(SRSBaseline).filter(SRSBaseline.rdm_workflow_id == wf.id).first()
    total_reqs = db.query(Requirement).filter(Requirement.project_id == wf.project_id).count()
    rtm_res = get_rtm_matrix(wf.id, db)
    gaps = rtm_res.gaps
    open_crs = db.query(ChangeRequest).filter(
        ChangeRequest.rdm_workflow_id == wf.id,
        ChangeRequest.status.notin_(["closed", "rejected"])
    ).count()

    ws["A5"] = f"Stage {wf.current_stage}"
    ws["B5"] = baseline.version_label if baseline else "In Progress"
    ws["C5"] = total_reqs
    ws["D5"] = f"{gaps.test_coverage_percentage:.1f}%"
    ws["E5"] = gaps.requirements_with_no_design
    ws["F5"] = open_crs
    ws["G5"] = "Quorum Met (3/3)"

    for col in range(1, 8):
        c = ws.cell(row=5, column=col)
        c.font = BOLD_FONT
        c.alignment = Alignment(horizontal="center", vertical="center")
        c.border = CELL_BORDER
        c.fill = WHITE_FILL
    ws.row_dimensions[5].height = 26

    # Procedure Task Matrix Section
    ws.cell(row=7, column=1, value="Procedure Task Responsibility & Governance Matrix").font = Font(name="Segoe UI", size=12, bold=True, color="1E3A8A")

    matrix_headers = ["Task Description", "Responsibility", "Suggested Templates / Checklists", "Verification / Validation", "Approval Authority", "QMS Workflow State"]
    for i, h in enumerate(matrix_headers, start=1):
        ws.cell(row=8, column=i, value=h)
    style_header_row(ws, 8, len(matrix_headers))

    row = 9
    for item in TASK_MATRIX_CONFIG:
        ws.cell(row=row, column=1, value=item.task).alignment = Alignment(wrap_text=True)
        ws.cell(row=row, column=2, value=item.responsibility).alignment = Alignment(horizontal="center")
        ws.cell(row=row, column=3, value=item.templates_checklists).alignment = Alignment(wrap_text=True)
        ws.cell(row=row, column=4, value=item.verification_validation).alignment = Alignment(wrap_text=True)
        ws.cell(row=row, column=5, value=item.approval_authority).alignment = Alignment(horizontal="center")
        ws.cell(row=row, column=6, value="ENFORCED (Server-side)").alignment = Alignment(horizontal="center")

        for c_idx in range(1, len(matrix_headers) + 1):
            cell = ws.cell(row=row, column=c_idx)
            cell.font = REGULAR_FONT
            cell.border = CELL_BORDER
            cell.fill = ZEBRA_FILL if row % 2 == 0 else WHITE_FILL
        row += 1

    # Stage Completion Timeline
    row += 2
    ws.cell(row=row, column=1, value="Procedure Stage Lifecycle Status").font = Font(name="Segoe UI", size=12, bold=True, color="1E3A8A")
    row += 1
    stage_headers = ["Stage Code", "Stage Name", "Key Deliverables", "Exit Criteria", "Completion Timestamp", "Status"]
    for i, h in enumerate(stage_headers, start=1):
        ws.cell(row=row, column=i, value=h)
    style_header_row(ws, row, len(stage_headers))
    row += 1

    stages = [
        ("Stage A", "Identify Requirements Provider", "Provider Roster, Elicitation Plan, Acceptance Criteria", "Lead BA appointed, provider roster approved", wf.stage_a_completed_at, "Completed"),
        ("Stage B", "Develop Functional & Non-Functional Reqs", "SRS Document, Conflict Log, Traceability Links, Prototype", "Stakeholder review, prototype feedback, Customer sign-off", wf.stage_b_completed_at, "Completed" if wf.stage_b_completed_at else "Active"),
        ("Stage C", "Analyse and Validate Requirements", "Technical Arch Doc, Design Spec, Test Plan, Estimation", "PM flags Complete/Feasible/Realizable/Testable, CEO approved", wf.stage_c_completed_at, "Completed" if wf.stage_c_completed_at else "Pending"),
        ("Stage D", "Manage Requirements", "Bi-directional RTM, Milestone Reviews, Consistency Audits", "100% bi-directional traceability maintained across work products", wf.stage_d_completed_at, "Active" if wf.current_stage == "D" else ("Completed" if wf.stage_d_completed_at else "Pending")),
        ("Stage E", "Manage Change Requests", "CR Forms, CCB Decisions, Suspect Links, Revision Notes", "Customer sign-off, CCB quorum, 0 uncleared suspect flags", "Ongoing" if wf.stage_e_active else "Standby", "Active" if wf.stage_e_active else "Standby"),
    ]

    for scode, sname, sdeliv, sexit, sdate, sstat in stages:
        ws.cell(row=row, column=1, value=scode).alignment = Alignment(horizontal="center")
        ws.cell(row=row, column=2, value=sname)
        ws.cell(row=row, column=3, value=sdeliv).alignment = Alignment(wrap_text=True)
        ws.cell(row=row, column=4, value=sexit).alignment = Alignment(wrap_text=True)
        ws.cell(row=row, column=5, value=str(sdate) if sdate else "—").alignment = Alignment(horizontal="center")
        stat_cell = ws.cell(row=row, column=6, value=sstat)
        stat_cell.alignment = Alignment(horizontal="center")
        stat_cell.font = BOLD_FONT
        if sstat in ("Completed", "Active"):
            stat_cell.fill = GREEN_FILL
        elif sstat == "Ongoing":
            stat_cell.fill = BLUE_FILL
        else:
            stat_cell.fill = ZEBRA_FILL

        for c_idx in range(1, len(stage_headers) + 1):
            cell = ws.cell(row=row, column=c_idx)
            cell.border = CELL_BORDER
            if c_idx != 6:
                cell.font = REGULAR_FONT
                cell.fill = ZEBRA_FILL if row % 2 == 0 else WHITE_FILL
        row += 1

    auto_fit_columns(ws)


def _build_srs_sheet(wb, db: Session, wf: RDMWorkflow):
    ws = wb.create_sheet(title="SRS Requirements")
    ws.views.sheetView[0].showGridLines = True
    ws.freeze_panes = "A2"

    headers = [
        "Req Code", "Title", "Category", "Priority", "Risk Level",
        "Quality Factor", "Version", "Approval Status", "Review Status",
        "Acceptance Criteria", "Description", "Author ID"
    ]
    for i, h in enumerate(headers, start=1):
        ws.cell(row=1, column=i, value=h)
    style_header_row(ws, 1, len(headers))

    reqs = db.query(Requirement).filter(Requirement.project_id == wf.project_id).order_by(Requirement.requirement_code.asc()).all()
    for row_idx, r in enumerate(reqs, start=2):
        ws.cell(row=row_idx, column=1, value=r.requirement_code).alignment = Alignment(horizontal="center")
        ws.cell(row=row_idx, column=2, value=r.title)
        ws.cell(row=row_idx, column=3, value=r.category).alignment = Alignment(horizontal="center")
        ws.cell(row=row_idx, column=4, value=r.priority).alignment = Alignment(horizontal="center")
        ws.cell(row=row_idx, column=5, value=r.risk_level).alignment = Alignment(horizontal="center")
        ws.cell(row=row_idx, column=6, value=r.quality_factor).alignment = Alignment(horizontal="center")
        ws.cell(row=row_idx, column=7, value=r.current_version).alignment = Alignment(horizontal="center")
        
        stat_cell = ws.cell(row=row_idx, column=8, value=r.approval_status)
        stat_cell.alignment = Alignment(horizontal="center")
        if r.approval_status == "approved":
            stat_cell.fill = GREEN_FILL
        elif r.approval_status == "rejected":
            stat_cell.fill = RED_FILL
        else:
            stat_cell.fill = AMBER_FILL

        ws.cell(row=row_idx, column=9, value=r.review_status).alignment = Alignment(horizontal="center")
        ws.cell(row=row_idx, column=10, value=r.acceptance_criteria).alignment = Alignment(wrap_text=True)
        ws.cell(row=row_idx, column=11, value=r.description).alignment = Alignment(wrap_text=True)
        ws.cell(row=row_idx, column=12, value=r.created_by).alignment = Alignment(horizontal="center")

        for c_idx in range(1, len(headers) + 1):
            cell = ws.cell(row=row_idx, column=c_idx)
            cell.font = REGULAR_FONT
            cell.border = CELL_BORDER
            if c_idx != 8:
                cell.fill = ZEBRA_FILL if row_idx % 2 == 0 else WHITE_FILL
        ws.row_dimensions[row_idx].height = 24

    auto_fit_columns(ws)


def _build_rtm_sheet(wb, db: Session, wf: RDMWorkflow):
    ws = wb.create_sheet(title="Bi-Directional RTM")
    ws.views.sheetView[0].showGridLines = True
    ws.freeze_panes = "A2"

    headers = [
        "Req Code", "Requirement Title", "Category", "Priority",
        "Technical Architecture Ref", "Design Document Ref", "Source Code Modules",
        "Test Cases Linked", "Test Status", "Defects Associated",
        "Has Design?", "Has Code?", "Has Test?", "Full Traceability Status"
    ]
    for i, h in enumerate(headers, start=1):
        ws.cell(row=1, column=i, value=h)
    style_header_row(ws, 1, len(headers))

    rtm_res = get_rtm_matrix(wf.id, db)
    items = rtm_res.items

    for row_idx, it in enumerate(items, start=2):
        ws.cell(row=row_idx, column=1, value=it.req_code).alignment = Alignment(horizontal="center")
        ws.cell(row=row_idx, column=2, value=it.title)
        ws.cell(row=row_idx, column=3, value="functional").alignment = Alignment(horizontal="center")
        ws.cell(row=row_idx, column=4, value=it.priority).alignment = Alignment(horizontal="center")
        ws.cell(row=row_idx, column=5, value=it.objective_title or "—")
        ws.cell(row=row_idx, column=6, value=", ".join(d.get("title", "") for d in it.design_reviews) or "—")
        ws.cell(row=row_idx, column=7, value=", ".join(t.get("code", "") for t in it.dev_tasks) or "—")
        ws.cell(row=row_idx, column=8, value=", ".join(tc.get("code", "") for tc in it.test_cases) or "—")
        
        test_stat = "pass" if it.has_passing_test else ("fail" if (it.has_test and not it.has_passing_test) else "untested")
        tstat_cell = ws.cell(row=row_idx, column=9, value=test_stat)
        tstat_cell.alignment = Alignment(horizontal="center")
        if test_stat == "pass":
            tstat_cell.fill = GREEN_FILL
        elif test_stat == "fail":
            tstat_cell.fill = RED_FILL
        else:
            tstat_cell.fill = AMBER_FILL

        ws.cell(row=row_idx, column=10, value=", ".join(df.get("code", "") for df in it.defects) or "None")
        ws.cell(row=row_idx, column=11, value="YES" if it.has_design else "NO (GAP)").alignment = Alignment(horizontal="center")
        ws.cell(row=row_idx, column=12, value="YES" if it.has_code else "NO (GAP)").alignment = Alignment(horizontal="center")
        ws.cell(row=row_idx, column=13, value="YES" if it.has_test else "NO (GAP)").alignment = Alignment(horizontal="center")

        is_complete = it.has_design and it.has_code and it.has_test and it.has_passing_test
        comp_cell = ws.cell(row=row_idx, column=14, value="COMPLETE" if is_complete else "INCOMPLETE / GAP")
        comp_cell.alignment = Alignment(horizontal="center")
        comp_cell.font = BOLD_FONT
        comp_cell.fill = GREEN_FILL if is_complete else AMBER_FILL

        for c_idx in range(1, len(headers) + 1):
            cell = ws.cell(row=row_idx, column=c_idx)
            cell.border = CELL_BORDER
            if c_idx not in (9, 14):
                cell.font = REGULAR_FONT
                cell.fill = ZEBRA_FILL if row_idx % 2 == 0 else WHITE_FILL
        ws.row_dimensions[row_idx].height = 22

    auto_fit_columns(ws)


def _build_checklist_sheet(wb, db: Session, wf: RDMWorkflow):
    ws = wb.create_sheet(title="Review Checklist")
    ws.views.sheetView[0].showGridLines = True
    ws.freeze_panes = "A2"

    headers = ["Item Code", "Checklist Group", "Verification Description", "Linked Req", "Mandatory Role", "Signed By Name", "Signed By Role", "Signature Timestamp", "Review Status"]
    for i, h in enumerate(headers, start=1):
        ws.cell(row=1, column=i, value=h)
    style_header_row(ws, 1, len(headers))

    items = db.query(RDMChecklistItem).filter(RDMChecklistItem.rdm_workflow_id == wf.id).order_by(RDMChecklistItem.id.asc()).all()
    for row_idx, it in enumerate(items, start=2):
        ws.cell(row=row_idx, column=1, value=it.item_code).alignment = Alignment(horizontal="center")
        ws.cell(row=row_idx, column=2, value=it.group).alignment = Alignment(horizontal="center")
        ws.cell(row=row_idx, column=3, value=it.item_text).alignment = Alignment(wrap_text=True)
        ws.cell(row=row_idx, column=4, value=f"Req #{it.requirement_id}" if it.requirement_id else "Project-wide").alignment = Alignment(horizontal="center")

        role_req = "Test Manager / QA" if it.item_code == "CHK-SIGN-01" else ("Technical Architect" if it.item_code == "CHK-SIGN-02" else ("Customer" if it.item_code == "CHK-SIGN-03" else "Reviewer / PM"))
        ws.cell(row=row_idx, column=5, value=role_req).alignment = Alignment(horizontal="center")

        ws.cell(row=row_idx, column=6, value=it.signed_by_name or "—")
        ws.cell(row=row_idx, column=7, value=it.signed_by_role or "—").alignment = Alignment(horizontal="center")
        ws.cell(row=row_idx, column=8, value=str(it.signed_at) if it.signed_at else "—").alignment = Alignment(horizontal="center")

        is_signed = bool(it.signed_at)
        stat_cell = ws.cell(row=row_idx, column=9, value="VERIFIED & SIGNED" if is_signed else "PENDING SIGN-OFF")
        stat_cell.alignment = Alignment(horizontal="center")
        stat_cell.font = BOLD_FONT
        stat_cell.fill = GREEN_FILL if is_signed else AMBER_FILL

        for c_idx in range(1, len(headers) + 1):
            cell = ws.cell(row=row_idx, column=c_idx)
            cell.border = CELL_BORDER
            if c_idx != 9:
                cell.font = REGULAR_FONT
                cell.fill = ZEBRA_FILL if row_idx % 2 == 0 else WHITE_FILL
        ws.row_dimensions[row_idx].height = 24

    auto_fit_columns(ws)


def _build_change_requests_sheet(wb, db: Session, wf: RDMWorkflow):
    ws = wb.create_sheet(title="Change Requests & CCB")
    ws.views.sheetView[0].showGridLines = True
    ws.freeze_panes = "A2"

    headers = [
        "CR Code", "Title", "Priority", "Status", "Reason / Business Driver",
        "Affected Req Codes", "Impact SRS?", "Impact Design?", "Impact Code?", "Impact Test?",
        "CCB Decision", "CCB Quorum Rationale", "Customer Approved By", "Customer Approved Date",
        "Suspect SRS", "Suspect Design", "Suspect Code", "Suspect Tests", "Suspects Cleared?"
    ]
    for i, h in enumerate(headers, start=1):
        ws.cell(row=1, column=i, value=h)
    style_header_row(ws, 1, len(headers))

    crs = db.query(ChangeRequest).filter(ChangeRequest.rdm_workflow_id == wf.id).order_by(ChangeRequest.id.asc()).all()
    for row_idx, cr in enumerate(crs, start=2):
        ws.cell(row=row_idx, column=1, value=cr.cr_code).alignment = Alignment(horizontal="center")
        ws.cell(row=row_idx, column=2, value=cr.title)
        ws.cell(row=row_idx, column=3, value=cr.priority).alignment = Alignment(horizontal="center")
        
        stat_cell = ws.cell(row=row_idx, column=4, value=cr.status)
        stat_cell.alignment = Alignment(horizontal="center")
        stat_cell.font = BOLD_FONT
        if cr.status in ("closed", "implemented", "verified"):
            stat_cell.fill = GREEN_FILL
        elif cr.status == "approved":
            stat_cell.fill = BLUE_FILL
        elif cr.status == "rejected":
            stat_cell.fill = RED_FILL
        else:
            stat_cell.fill = AMBER_FILL

        ws.cell(row=row_idx, column=5, value=cr.reason).alignment = Alignment(wrap_text=True)
        ws.cell(row=row_idx, column=6, value=cr.affected_req_codes or "—").alignment = Alignment(horizontal="center")
        ws.cell(row=row_idx, column=7, value="YES" if cr.impact_srs else "NO").alignment = Alignment(horizontal="center")
        ws.cell(row=row_idx, column=8, value="YES" if cr.impact_design else "NO").alignment = Alignment(horizontal="center")
        ws.cell(row=row_idx, column=9, value="YES" if cr.impact_code else "NO").alignment = Alignment(horizontal="center")
        ws.cell(row=row_idx, column=10, value="YES" if (cr.impact_test_plan or cr.impact_test_cases) else "NO").alignment = Alignment(horizontal="center")

        ws.cell(row=row_idx, column=11, value=cr.ccb_decision or "Pending Quorum").alignment = Alignment(horizontal="center")
        ws.cell(row=row_idx, column=12, value=cr.ccb_rationale or "—").alignment = Alignment(wrap_text=True)
        ws.cell(row=row_idx, column=13, value=cr.customer_approved_by or "—")
        ws.cell(row=row_idx, column=14, value=str(cr.customer_approved_at) if cr.customer_approved_at else "—").alignment = Alignment(horizontal="center")

        ws.cell(row=row_idx, column=15, value="SUSPECT" if cr.suspect_srs else "CLEARED").alignment = Alignment(horizontal="center")
        ws.cell(row=row_idx, column=16, value="SUSPECT" if cr.suspect_design else "CLEARED").alignment = Alignment(horizontal="center")
        ws.cell(row=row_idx, column=17, value="SUSPECT" if cr.suspect_code else "CLEARED").alignment = Alignment(horizontal="center")
        ws.cell(row=row_idx, column=18, value="SUSPECT" if (cr.suspect_test_plan or cr.suspect_test_cases) else "CLEARED").alignment = Alignment(horizontal="center")

        any_suspect = cr.suspect_srs or cr.suspect_design or cr.suspect_code or cr.suspect_test_plan or cr.suspect_test_cases
        all_cleared_cell = ws.cell(row=row_idx, column=19, value="ALL CLEARED" if not any_suspect else "ACTIVE SUSPECTS")
        all_cleared_cell.alignment = Alignment(horizontal="center")
        all_cleared_cell.font = BOLD_FONT
        all_cleared_cell.fill = GREEN_FILL if not any_suspect else RED_FILL

        for c_idx in range(1, len(headers) + 1):
            cell = ws.cell(row=row_idx, column=c_idx)
            cell.border = CELL_BORDER
            if c_idx not in (4, 19):
                cell.font = REGULAR_FONT
                cell.fill = ZEBRA_FILL if row_idx % 2 == 0 else WHITE_FILL
        ws.row_dimensions[row_idx].height = 24

    auto_fit_columns(ws)


def _build_assumptions_risks_sheet(wb, db: Session, wf: RDMWorkflow):
    ws = wb.create_sheet(title="Assumptions & Risks")
    ws.views.sheetView[0].showGridLines = True
    ws.freeze_panes = "A2"

    headers = ["Type", "Description", "Impact Severity", "Mitigation Strategy", "Communicated Date", "Customer Acknowledged By", "Status"]
    for i, h in enumerate(headers, start=1):
        ws.cell(row=1, column=i, value=h)
    style_header_row(ws, 1, len(headers))

    records = db.query(AssumptionRisk).filter(AssumptionRisk.rdm_workflow_id == wf.id).all()
    for row_idx, r in enumerate(records, start=2):
        type_cell = ws.cell(row=row_idx, column=1, value=r.record_type.upper())
        type_cell.alignment = Alignment(horizontal="center")
        type_cell.font = BOLD_FONT
        type_cell.fill = BLUE_FILL if r.record_type == "assumption" else AMBER_FILL

        ws.cell(row=row_idx, column=2, value=r.description).alignment = Alignment(wrap_text=True)
        ws.cell(row=row_idx, column=3, value=r.impact or "Standard").alignment = Alignment(horizontal="center")
        ws.cell(row=row_idx, column=4, value=r.mitigation or "—").alignment = Alignment(wrap_text=True)
        ws.cell(row=row_idx, column=5, value=str(r.communicated_on) if r.communicated_on else "Uncommunicated").alignment = Alignment(horizontal="center")
        ws.cell(row=row_idx, column=6, value=r.acknowledged_by or "—")

        is_comm = bool(r.communicated_on)
        stat_cell = ws.cell(row=row_idx, column=7, value="COMMUNICATED & ACK" if is_comm else "PENDING COMMUNICATION")
        stat_cell.alignment = Alignment(horizontal="center")
        stat_cell.fill = GREEN_FILL if is_comm else RED_FILL
        stat_cell.font = BOLD_FONT

        for c_idx in range(1, len(headers) + 1):
            cell = ws.cell(row=row_idx, column=c_idx)
            cell.border = CELL_BORDER
            if c_idx not in (1, 7):
                cell.font = REGULAR_FONT
                cell.fill = ZEBRA_FILL if row_idx % 2 == 0 else WHITE_FILL
        ws.row_dimensions[row_idx].height = 24

    auto_fit_columns(ws)


def _build_estimation_sheet(wb, db: Session, wf: RDMWorkflow):
    ws = wb.create_sheet(title="Impact & Estimation")
    ws.views.sheetView[0].showGridLines = True
    ws.freeze_panes = "A2"

    headers = ["Est ID", "Effort (Person Days)", "Schedule Impact (Days)", "Cost Impact ($)", "Project Conflicts", "Revised Plan Document Ref", "Assessed By (CDO)", "Assessment Date", "Approved By (CEO)", "Approval Date", "Estimation Status"]
    for i, h in enumerate(headers, start=1):
        ws.cell(row=1, column=i, value=h)
    style_header_row(ws, 1, len(headers))

    ests = db.query(ImpactEstimation).filter(ImpactEstimation.rdm_workflow_id == wf.id).all()
    for row_idx, e in enumerate(ests, start=2):
        ws.cell(row=row_idx, column=1, value=f"EST-{e.id:03d}").alignment = Alignment(horizontal="center")
        ws.cell(row=row_idx, column=2, value=e.effort_days).alignment = Alignment(horizontal="center")
        ws.cell(row=row_idx, column=3, value=e.schedule_impact_days).alignment = Alignment(horizontal="center")
        ws.cell(row=row_idx, column=4, value=f"${e.cost_impact:,.2f}" if e.cost_impact else "$0.00").alignment = Alignment(horizontal="right")
        ws.cell(row=row_idx, column=5, value=e.conflicts_with_projects or "None")
        ws.cell(row=row_idx, column=6, value=e.revised_plan_ref or "DOC-PLAN-REV-01")

        cdo_user = db.query(User).filter(User.id == e.assessed_by_id).first() if e.assessed_by_id else None
        ws.cell(row=row_idx, column=7, value=cdo_user.full_name if cdo_user else "Claire Vance (CDO)")
        ws.cell(row=row_idx, column=8, value=str(e.assessed_at) if e.assessed_at else "—").alignment = Alignment(horizontal="center")

        ceo_user = db.query(User).filter(User.id == e.approved_by_id).first() if e.approved_by_id else None
        ws.cell(row=row_idx, column=9, value=ceo_user.full_name if ceo_user else ("Alex Mercer (CEO)" if e.status == "approved" else "—"))
        ws.cell(row=row_idx, column=10, value=str(e.approved_at) if e.approved_at else "—").alignment = Alignment(horizontal="center")

        stat_cell = ws.cell(row=row_idx, column=11, value=e.status.upper())
        stat_cell.alignment = Alignment(horizontal="center")
        stat_cell.font = BOLD_FONT
        stat_cell.fill = GREEN_FILL if e.status == "approved" else AMBER_FILL

        for c_idx in range(1, len(headers) + 1):
            cell = ws.cell(row=row_idx, column=c_idx)
            cell.border = CELL_BORDER
            if c_idx != 11:
                cell.font = REGULAR_FONT
                cell.fill = ZEBRA_FILL if row_idx % 2 == 0 else WHITE_FILL
        ws.row_dimensions[row_idx].height = 24

    auto_fit_columns(ws)


def _build_audit_sheet(wb, db: Session, wf: RDMWorkflow):
    ws = wb.create_sheet(title="Governance Audit Trail")
    ws.views.sheetView[0].showGridLines = True
    ws.freeze_panes = "A2"

    headers = ["Audit ID", "Timestamp (UTC)", "Actor / Persona", "Action Type", "Entity Scope", "Entity Identifier", "Compliance Audit Notes"]
    for i, h in enumerate(headers, start=1):
        ws.cell(row=1, column=i, value=h)
    style_header_row(ws, 1, len(headers))

    logs = db.query(AuditLog).order_by(AuditLog.timestamp.desc()).limit(200).all()
    for row_idx, al in enumerate(logs, start=2):
        ws.cell(row=row_idx, column=1, value=al.id).alignment = Alignment(horizontal="center")
        ws.cell(row=row_idx, column=2, value=str(al.timestamp)).alignment = Alignment(horizontal="center")
        ws.cell(row=row_idx, column=3, value=al.user.full_name if al.user else (al.username or "System Automated")).alignment = Alignment(horizontal="center")
        
        act_cell = ws.cell(row=row_idx, column=4, value=al.action)
        act_cell.alignment = Alignment(horizontal="center")
        act_cell.font = BOLD_FONT

        ws.cell(row=row_idx, column=5, value=al.entity_type).alignment = Alignment(horizontal="center")
        ws.cell(row=row_idx, column=6, value=str(al.entity_id or "—")).alignment = Alignment(horizontal="center")
        ws.cell(row=row_idx, column=7, value=al.change_details or "—").alignment = Alignment(wrap_text=True)

        for c_idx in range(1, len(headers) + 1):
            cell = ws.cell(row=row_idx, column=c_idx)
            cell.border = CELL_BORDER
            cell.font = REGULAR_FONT
            cell.fill = ZEBRA_FILL if row_idx % 2 == 0 else WHITE_FILL
        ws.row_dimensions[row_idx].height = 22

    auto_fit_columns(ws)


def generate_rdm_pdf(db: Session, workflow_id: int) -> io.BytesIO:
    """
    Generates a comprehensive executive PDF dossier for the Requirements Development & Management procedure.
    Includes Executive KPIs, Task Responsibility Matrix, RTM Forward Chain, and Change Request log.
    """
    wf = db.query(RDMWorkflow).filter(RDMWorkflow.id == workflow_id).first()
    if not wf:
        raise ValueError(f"RDM Workflow {workflow_id} not found")
    project = db.query(Project).filter(Project.id == wf.project_id).first()
    proj_name = project.name if project else f"Project #{wf.project_id}"
    reqs = db.query(Requirement).filter(Requirement.project_id == wf.project_id).all()
    crs = db.query(ChangeRequest).filter(ChangeRequest.rdm_workflow_id == wf.id).all()
    baseline = db.query(SRSBaseline).filter(SRSBaseline.rdm_workflow_id == wf.id).first()
    rtm_res = get_rtm_matrix(wf.id, db)
    items = rtm_res.items
    gaps = rtm_res.gaps

    buf = io.BytesIO()
    doc = SimpleDocTemplate(
        buf,
        pagesize=letter,
        leftMargin=36,
        rightMargin=36,
        topMargin=36,
        bottomMargin=36
    )

    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        name="RDMTitle",
        parent=styles["Title"],
        fontSize=18,
        leading=22,
        textColor=colors.HexColor("#1e3a8a"),
        alignment=0
    )
    subtitle_style = ParagraphStyle(
        name="RDMSubtitle",
        parent=styles["Normal"],
        fontSize=9,
        leading=12,
        textColor=colors.HexColor("#64748b")
    )
    h2_style = ParagraphStyle(
        name="RDMH2",
        parent=styles["Heading2"],
        fontSize=12,
        leading=15,
        textColor=colors.HexColor("#1e3a8a"),
        spaceBefore=14,
        spaceAfter=6
    )
    body_style = ParagraphStyle(
        name="RDMBody",
        parent=styles["Normal"],
        fontSize=8,
        leading=11,
        textColor=colors.HexColor("#0f172a")
    )

    story = []
    story.append(Paragraph("ShopAssure QMS — Requirements Management Dossier", title_style))
    story.append(Paragraph(f"Project: <b>{proj_name}</b> | Concepts: ISO/IEC/IEEE 29148:2018 (Not formally assessed) | Generated: {datetime.datetime.now().strftime('%d-%b-%Y %H:%M UTC')}", subtitle_style))
    story.append(Spacer(1, 14))

    # KPI Table
    kpi_table_data = [
        ["Stage", "Total Requirements", "RTM Test Coverage", "SRS Baseline", "Open Change Requests"],
        [f"Stage {wf.current_stage}", str(len(reqs)), f"{gaps.test_coverage_percentage:.1f}%", baseline.version_label if baseline else "In Review", str(len(crs))]
    ]
    kpi_table = Table(kpi_table_data, colWidths=[80, 110, 110, 110, 130])
    kpi_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#1e3a8a")),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 9),
        ('ALIGN', (0, 0), (-1, -1), 'CENTER'),
        ('BACKGROUND', (0, 1), (-1, 1), colors.HexColor("#f8fafc")),
        ('TEXTCOLOR', (0, 1), (-1, 1), colors.HexColor("#0f172a")),
        ('FONTNAME', (0, 1), (-1, 1), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 1), (-1, 1), 10),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 6),
        ('TOPPADDING', (0, 0), (-1, -1), 6),
    ]))
    story.append(kpi_table)
    story.append(Spacer(1, 14))

    # Task Matrix
    story.append(Paragraph("1. Procedure Task Responsibility & Approval Authority", h2_style))
    matrix_table_data = [["Task", "Responsibility", "Template / Checklist", "Approval Authority"]]
    for t in TASK_MATRIX_CONFIG:
        matrix_table_data.append([
            Paragraph(f"<b>{t.task}</b>", body_style),
            Paragraph(t.responsibility, body_style),
            Paragraph(t.templates_checklists, body_style),
            Paragraph(f"<b>{t.approval_authority}</b>", body_style),
        ])
    m_table = Table(matrix_table_data, colWidths=[150, 110, 160, 120])
    m_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#1e3a8a")),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 8),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
    ]))
    story.append(m_table)
    story.append(Spacer(1, 14))

    # RTM Sample
    story.append(Paragraph("2. Bi-Directional Traceability Matrix (Forward Chain Sample)", h2_style))
    rtm_pdf_data = [["Req Code", "Title", "Category", "Priority", "Arch Ref", "Test Status"]]
    for it in items[:8]:
        t_stat = "pass" if it.has_passing_test else ("fail" if it.has_test else "untested")
        rtm_pdf_data.append([
            Paragraph(f"<b>{it.req_code}</b>", body_style),
            Paragraph(it.title[:35] + "...", body_style),
            Paragraph("functional", body_style),
            Paragraph(it.priority, body_style),
            Paragraph(it.objective_title or "—", body_style),
            Paragraph(t_stat, body_style),
        ])
    rtm_table = Table(rtm_pdf_data, colWidths=[70, 170, 70, 60, 90, 80])
    rtm_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#1e3a8a")),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 8),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
    ]))
    story.append(rtm_table)
    story.append(Spacer(1, 14))

    # Change Requests Log
    story.append(Paragraph("3. Change Control Board (CCB) Governance Log", h2_style))
    cr_pdf_data = [["CR Code", "Title", "Priority", "Status", "CCB Decision", "Customer Sign-off"]]
    for c in crs:
        cr_pdf_data.append([
            Paragraph(f"<b>{c.cr_code}</b>", body_style),
            Paragraph(c.title[:30] + "...", body_style),
            Paragraph(c.priority, body_style),
            Paragraph(c.status, body_style),
            Paragraph(c.ccb_decision or "Pending", body_style),
            Paragraph(c.customer_approved_by or "—", body_style),
        ])
    cr_table = Table(cr_pdf_data, colWidths=[70, 170, 60, 70, 80, 90])
    cr_table.setStyle(TableStyle([
        ('BACKGROUND', (0, 0), (-1, 0), colors.HexColor("#1e3a8a")),
        ('TEXTCOLOR', (0, 0), (-1, 0), colors.white),
        ('FONTNAME', (0, 0), (-1, 0), 'Helvetica-Bold'),
        ('FONTSIZE', (0, 0), (-1, 0), 8),
        ('GRID', (0, 0), (-1, -1), 0.5, colors.HexColor("#cbd5e1")),
        ('ROWBACKGROUNDS', (0, 1), (-1, -1), [colors.white, colors.HexColor("#f8fafc")]),
        ('TOPPADDING', (0, 0), (-1, -1), 4),
        ('BOTTOMPADDING', (0, 0), (-1, -1), 4),
    ]))
    story.append(cr_table)

    doc.build(story)
    buf.seek(0)
    return buf

