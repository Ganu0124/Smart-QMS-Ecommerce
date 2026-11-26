r"""
Script to generate and save all reports and Excel sheets for the
"Requirements Development & Management" (RDM) topic in ShopAssure QMS.
Outputs are saved into d:\E-comm\exports\
"""

import os
import sys
import io
import csv
import json
import datetime
from pathlib import Path

# Add backend directory to sys.path
backend_dir = Path(__file__).resolve().parent.parent / "backend"
sys.path.insert(0, str(backend_dir))

from app.database.connection import SessionLocal
from app.models.project import Project
from app.models.requirement import Requirement
from app.models.rdm import (
    RDMWorkflow, RequirementProvider, ElicitationPlan, ConflictLog,
    AssumptionRisk, PrototypeRecord, RDMChecklistItem, SRSBaseline,
    AnalysisFlag, ImpactEstimation, ChangeRequest
)
from app.models.audit import AuditLog
from app.routers.rdm import TASK_MATRIX_CONFIG, get_rtm_matrix
from app.services.rdm_excel_export import (
    generate_rdm_master_excel, generate_rtm_excel, generate_srs_excel, generate_cr_excel
)

# ReportLab imports for PDF dossier
from reportlab.lib.pagesizes import letter
from reportlab.lib import colors
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer, Table, TableStyle, PageBreak, KeepTogether
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle


def export_all():
    exports_dir = Path("D:/E-comm/exports")
    exports_dir.mkdir(parents=True, exist_ok=True)
    print(f"[*] Export destination directory: {exports_dir}")

    db = SessionLocal()
    try:
        wf = db.query(RDMWorkflow).first()
        if not wf:
            print("[!] No RDMWorkflow found in database. Initializing seed...")
            from app.database.init_db import init_db
            init_db(drop_all=False, session=db)
            wf = db.query(RDMWorkflow).first()

        wf_id = wf.id
        project_id = wf.project_id
        project = db.query(Project).filter(Project.id == project_id).first()
        proj_name = project.name if project else f"Project #{project_id}"
        print(f"[*] Exporting data for Project: {proj_name} (Workflow ID: {wf_id})")

        # ─────────────────────────────────────────────────────────────────────
        # 1. EXCEL WORKBOOKS (.XLSX)
        # ─────────────────────────────────────────────────────────────────────
        print("[1/4] Generating Excel workbooks (.xlsx)...")

        # Master Consolidated Excel
        master_buf = generate_rdm_master_excel(db, wf_id)
        master_path = exports_dir / "ShopAssure_QMS_Requirements_Management_Master.xlsx"
        with open(master_path, "wb") as f:
            f.write(master_buf.getvalue())
        print(f"  [+] Created: {master_path.name} ({len(master_buf.getvalue()):,} bytes)")

        # Standalone RTM Excel
        rtm_buf = generate_rtm_excel(db, wf_id)
        rtm_xlsx_path = exports_dir / "Requirements_Traceability_Matrix_RTM.xlsx"
        with open(rtm_xlsx_path, "wb") as f:
            f.write(rtm_buf.getvalue())
        print(f"  [+] Created: {rtm_xlsx_path.name} ({len(rtm_buf.getvalue()):,} bytes)")

        # Standalone SRS Excel
        srs_buf = generate_srs_excel(db, wf_id)
        srs_xlsx_path = exports_dir / "Software_Requirements_Specification_SRS.xlsx"
        with open(srs_xlsx_path, "wb") as f:
            f.write(srs_buf.getvalue())
        print(f"  [+] Created: {srs_xlsx_path.name} ({len(srs_buf.getvalue()):,} bytes)")

        # Standalone Change Requests & CCB Excel
        cr_buf = generate_cr_excel(db, wf_id)
        cr_xlsx_path = exports_dir / "Change_Requests_and_CCB_Log.xlsx"
        with open(cr_xlsx_path, "wb") as f:
            f.write(cr_buf.getvalue())
        print(f"  [+] Created: {cr_xlsx_path.name} ({len(cr_buf.getvalue()):,} bytes)")

        # ─────────────────────────────────────────────────────────────────────
        # 2. CSV DATA SHEETS (.CSV)
        # ─────────────────────────────────────────────────────────────────────
        print("[2/4] Generating CSV spreadsheet exports...")

        # RTM CSV
        rtm_res = get_rtm_matrix(wf_id, db)
        items = rtm_res.items
        gaps = rtm_res.gaps
        rtm_csv_path = exports_dir / "Requirements_Traceability_Matrix_RTM.csv"
        with open(rtm_csv_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["Req Code", "Title", "Category", "Priority", "Objective Ref", "Design Reviews", "Code Tasks", "Test Cases", "Test Status", "Defects", "Has Design", "Has Code", "Has Test", "Status"])
            for it in items:
                writer.writerow([
                    it.req_code, it.title, "functional", it.priority,
                    it.objective_title or "", "; ".join(d.get("title", "") for d in it.design_reviews),
                    "; ".join(t.get("code", "") for t in it.dev_tasks), "; ".join(tc.get("code", "") for tc in it.test_cases),
                    "pass" if it.has_passing_test else ("fail" if (it.has_test and not it.has_passing_test) else "untested"),
                    "; ".join(df.get("code", "") for df in it.defects),
                    "Yes" if it.has_design else "No", "Yes" if it.has_code else "No", "Yes" if it.has_test else "No",
                    "Complete" if (it.has_design and it.has_code and it.has_test) else "Gap"
                ])
        print(f"  [+] Created: {rtm_csv_path.name}")

        # SRS CSV
        srs_csv_path = exports_dir / "Software_Requirements_Specification_SRS.csv"
        reqs = db.query(Requirement).filter(Requirement.project_id == project_id).order_by(Requirement.requirement_code.asc()).all()
        with open(srs_csv_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["Req Code", "Title", "Category", "Priority", "Risk Level", "Quality Factor", "Version", "Approval Status", "Review Status", "Acceptance Criteria", "Description"])
            for r in reqs:
                writer.writerow([r.requirement_code, r.title, r.category, r.priority, r.risk_level, r.quality_factor, r.current_version, r.approval_status, r.review_status, r.acceptance_criteria, r.description])
        print(f"  [+] Created: {srs_csv_path.name}")

        # Change Requests CSV
        cr_csv_path = exports_dir / "Change_Requests_and_CCB_Log.csv"
        crs = db.query(ChangeRequest).filter(ChangeRequest.rdm_workflow_id == wf_id).order_by(ChangeRequest.id.asc()).all()
        with open(cr_csv_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["CR Code", "Title", "Priority", "Status", "Reason", "Affected Req Codes", "Impact SRS", "Impact Design", "Impact Code", "Impact Tests", "CCB Decision", "Quorum Rationale", "Customer Approved By", "Suspect SRS", "Suspect Design", "Suspect Code"])
            for cr in crs:
                writer.writerow([
                    cr.cr_code, cr.title, cr.priority, cr.status, cr.reason, cr.affected_req_codes or "",
                    "Yes" if cr.impact_srs else "No", "Yes" if cr.impact_design else "No", "Yes" if cr.impact_code else "No", "Yes" if (cr.impact_test_plan or cr.impact_test_cases) else "No",
                    cr.ccb_decision or "Pending", cr.ccb_rationale or "", cr.customer_approved_by or "",
                    "Suspect" if cr.suspect_srs else "Cleared", "Suspect" if cr.suspect_design else "Cleared", "Suspect" if cr.suspect_code else "Cleared"
                ])
        print(f"  [+] Created: {cr_csv_path.name}")

        # Review Checklist CSV
        chk_csv_path = exports_dir / "Requirements_Review_Checklist.csv"
        chks = db.query(RDMChecklistItem).filter(RDMChecklistItem.rdm_workflow_id == wf_id).order_by(RDMChecklistItem.id.asc()).all()
        with open(chk_csv_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["Item Code", "Group", "Verification Text", "Signed By Name", "Signed By Role", "Signed Timestamp", "Status"])
            for it in chks:
                writer.writerow([it.item_code, it.group, it.item_text, it.signed_by_name or "", it.signed_by_role or "", str(it.signed_at or ""), "Signed" if it.signed_at else "Pending"])
        print(f"  [+] Created: {chk_csv_path.name}")

        # Assumptions & Risks CSV
        ar_csv_path = exports_dir / "Assumptions_and_Risk_Register.csv"
        ars = db.query(AssumptionRisk).filter(AssumptionRisk.rdm_workflow_id == wf_id).all()
        with open(ar_csv_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["Type", "Description", "Impact", "Mitigation", "Communicated Date", "Customer Acknowledged By"])
            for r in ars:
                writer.writerow([r.record_type, r.description, r.impact or "", r.mitigation or "", str(r.communicated_on or ""), r.acknowledged_by or ""])
        print(f"  [+] Created: {ar_csv_path.name}")

        # Audit Trail CSV
        audit_csv_path = exports_dir / "Requirements_Governance_Audit_Trail.csv"
        logs = db.query(AuditLog).order_by(AuditLog.timestamp.desc()).limit(500).all()
        with open(audit_csv_path, "w", newline="", encoding="utf-8") as f:
            writer = csv.writer(f)
            writer.writerow(["Audit ID", "Timestamp UTC", "User", "Action", "Entity Type", "Entity ID", "Details"])
            for al in logs:
                u_str = al.user.full_name if al.user else (al.username or "System")
                writer.writerow([al.id, str(al.timestamp), u_str, al.action, al.entity_type, al.entity_id or "", al.change_details or ""])
        print(f"  [+] Created: {audit_csv_path.name}")

        # ─────────────────────────────────────────────────────────────────────
        # 3. EXECUTIVE PRINTABLE HTML REPORT (.HTML)
        # ─────────────────────────────────────────────────────────────────────
        print("[3/4] Generating standalone Executive Printable HTML Report...")
        html_path = exports_dir / "ShopAssure_QMS_Requirements_Management_Dossier.html"
        baseline = db.query(SRSBaseline).filter(SRSBaseline.rdm_workflow_id == wf_id).first()

        html_content = f"""<!DOCTYPE html>
<html lang="en">
<head>
  <meta charset="UTF-8">
  <title>ShopAssure QMS — Requirements Development & Management Dossier</title>
  <style>
    @media print {{
      body {{ font-size: 10pt; }}
      .no-print {{ display: none; }}
      .page-break {{ page-break-before: always; }}
    }}
    body {{
      font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Arial, sans-serif;
      color: #0f172a;
      background: #f8fafc;
      margin: 0;
      padding: 24px;
    }}
    .container {{
      max-width: 1100px;
      margin: 0 auto;
      background: #ffffff;
      padding: 40px;
      border-radius: 8px;
      box-shadow: 0 4px 6px -1px rgba(0,0,0,0.1);
    }}
    .header {{
      border-bottom: 3px solid #1e3a8a;
      padding-bottom: 20px;
      margin-bottom: 28px;
      display: flex;
      justify-content: space-between;
      align-items: flex-start;
    }}
    h1 {{ color: #1e3a8a; margin: 0 0 6px 0; font-size: 24px; }}
    .subtitle {{ color: #64748b; font-size: 13px; }}
    .badge {{
      display: inline-block;
      padding: 3px 8px;
      font-size: 11px;
      font-weight: 600;
      border-radius: 4px;
      text-transform: uppercase;
    }}
    .badge-green {{ background: #dcfce7; color: #166534; }}
    .badge-blue {{ background: #dbeafe; color: #1e40af; }}
    .badge-amber {{ background: #fef3c7; color: #92400e; }}
    .kpi-grid {{
      display: grid;
      grid-template-columns: repeat(4, 1fr);
      gap: 16px;
      margin-bottom: 28px;
    }}
    .kpi-card {{
      background: #f8fafc;
      border: 1px solid #e2e8f0;
      border-radius: 6px;
      padding: 16px;
      text-align: center;
    }}
    .kpi-value {{ font-size: 22px; font-weight: 700; color: #1e3a8a; margin-bottom: 4px; }}
    .kpi-label {{ font-size: 11px; text-transform: uppercase; color: #64748b; font-weight: 600; }}
    h2 {{
      color: #1e3a8a;
      font-size: 16px;
      border-left: 4px solid #3b82f6;
      padding-left: 10px;
      margin: 28px 0 14px 0;
    }}
    table {{
      width: 100%;
      border-collapse: collapse;
      font-size: 12px;
      margin-bottom: 24px;
    }}
    th {{
      background: #1e3a8a;
      color: #ffffff;
      text-align: left;
      padding: 8px 10px;
      font-weight: 600;
    }}
    td {{
      padding: 8px 10px;
      border-bottom: 1px solid #e2e8f0;
    }}
    tr:nth-child(even) {{ background: #f8fafc; }}
    .footer {{
      margin-top: 40px;
      padding-top: 16px;
      border-top: 1px solid #e2e8f0;
      color: #94a3b8;
      font-size: 11px;
      text-align: center;
    }}
  </style>
</head>
<body>
  <div class="container">
    <div class="header">
      <div>
        <h1>ShopAssure QMS — Requirements Management Dossier</h1>
        <div class="subtitle">Project: <strong>{proj_name}</strong> | Scope: Full Requirements Development & Management Lifecycle</div>
        <div class="subtitle">Process Model: Uses concepts from ISO/IEC/IEEE 29148:2018 (Not formally assessed against this standard)</div>
      </div>
      <div style="text-align: right;">
        <span class="badge badge-green">Stage {wf.current_stage} Active</span>
        <div style="font-size: 11px; color: #64748b; margin-top: 6px;">Generated: {datetime.datetime.now().strftime('%d-%b-%Y %H:%M UTC')}</div>
      </div>
    </div>

    <!-- KPI Grid -->
    <div class="kpi-grid">
      <div class="kpi-card">
        <div class="kpi-value">{len(reqs)}</div>
        <div class="kpi-label">Total Requirements</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-value">{gaps.test_coverage_percentage:.1f}%</div>
        <div class="kpi-label">RTM Test Coverage</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-value">{baseline.version_label if baseline else 'In Review'}</div>
        <div class="kpi-label">SRS Baseline</div>
      </div>
      <div class="kpi-card">
        <div class="kpi-value">{len(crs)}</div>
        <div class="kpi-label">Change Requests (CCB)</div>
      </div>
    </div>

    <!-- Section: Procedure Task Responsibility Matrix -->
    <h2>1. Procedure Task Responsibility & Governance Matrix</h2>
    <table>
      <thead>
        <tr>
          <th>Task</th>
          <th>Responsibility</th>
          <th>Template / Checklist</th>
          <th>Verification Mechanism</th>
          <th>Approval Authority</th>
        </tr>
      </thead>
      <tbody>
        {"".join(f"<tr><td><strong>{t.task}</strong></td><td>{t.responsibility}</td><td>{t.templates_checklists}</td><td>{t.verification_validation}</td><td><span class='badge badge-blue'>{t.approval_authority}</span></td></tr>" for t in TASK_MATRIX_CONFIG)}
      </tbody>
    </table>

    <!-- Section: SRS Baselined Requirements Snapshot -->
    <h2>2. Software Requirements Specification (SRS) Snapshot</h2>
    <table>
      <thead>
        <tr>
          <th style="width: 120px;">Code</th>
          <th>Requirement Title</th>
          <th style="width: 90px;">Category</th>
          <th style="width: 70px;">Priority</th>
          <th style="width: 90px;">Status</th>
        </tr>
      </thead>
      <tbody>
        {"".join(f"<tr><td><code>{r.requirement_code}</code></td><td><strong>{r.title}</strong><br><span style='color: #64748b; font-size: 11px;'>{r.acceptance_criteria[:100]}...</span></td><td>{r.category}</td><td><span class='badge badge-amber'>{r.priority}</span></td><td><span class='badge badge-green'>{r.approval_status}</span></td></tr>" for r in reqs[:10])}
      </tbody>
    </table>
    <div style="font-size: 11px; color: #64748b; margin-top: -16px; margin-bottom: 24px;">* Showing top 10 requirements of {len(reqs)}. Complete register available in Excel spreadsheet.</div>

    <!-- Section: Bi-directional RTM Matrix -->
    <div class="page-break"></div>
    <h2>3. Bi-Directional Traceability Matrix (RTM) Forward & Backward View</h2>
    <table>
      <thead>
        <tr>
          <th>Req Code</th>
          <th>Requirement Title</th>
          <th>Architecture Ref</th>
          <th>Test Cases</th>
          <th>Test Status</th>
          <th>Traceability Status</th>
        </tr>
      </thead>
      <tbody>
        {"".join(f"<tr><td><code>{it.req_code}</code></td><td>{it.title}</td><td>{it.objective_title or '—'}</td><td>{', '.join(tc.get('code', '') for tc in it.test_cases) or 'None'}</td><td><span class='badge {'badge-green' if it.has_passing_test else ('badge-amber' if it.has_test else 'badge-blue')}'>{'pass' if it.has_passing_test else ('fail' if it.has_test else 'untested')}</span></td><td><span class='badge {'badge-green' if (it.has_design and it.has_code and it.has_test) else 'badge-amber'}'>{'Complete' if (it.has_design and it.has_code and it.has_test) else 'Gap'}</span></td></tr>" for it in items[:10])}
      </tbody>
    </table>

    <!-- Section: Change Control Board (CCB) Log -->
    <h2>4. Change Request Control & CCB Governance Log</h2>
    <table>
      <thead>
        <tr>
          <th>CR Code</th>
          <th>Title</th>
          <th>Priority</th>
          <th>Status</th>
          <th>CCB Decision</th>
          <th>Customer Approval</th>
          <th>Suspect Links</th>
        </tr>
      </thead>
      <tbody>
        {"".join(f"<tr><td><code>{c.cr_code}</code></td><td>{c.title}</td><td>{c.priority}</td><td><span class='badge badge-blue'>{c.status}</span></td><td>{c.ccb_decision or 'Pending Quorum'}</td><td>{c.customer_approved_by or '—'}</td><td><span class='badge {'badge-amber' if (c.suspect_srs or c.suspect_design or c.suspect_code) else 'badge-green'}'>{'Active' if (c.suspect_srs or c.suspect_design or c.suspect_code) else 'All Cleared'}</span></td></tr>" for c in crs)}
      </tbody>
    </table>

    <div class="footer">
      ShopAssure Software Quality Management System (QMS) | Generated for {proj_name} | Immutable Audit Hash: {baseline.content_hash[:20] if baseline else 'N/A'}...
    </div>
  </div>
</body>
</html>
"""
        with open(html_path, "w", encoding="utf-8") as f:
            f.write(html_content)
        print(f"  [+] Created: {html_path.name} ({len(html_content):,} characters)")

        # ─────────────────────────────────────────────────────────────────────
        # 4. COMPREHENSIVE PDF REPORT (.PDF)
        # ─────────────────────────────────────────────────────────────────────
        print("[4/4] Generating executive PDF dossier via ReportLab...")
        pdf_path = exports_dir / "ShopAssure_QMS_Requirements_Management_Dossier.pdf"

        doc = SimpleDocTemplate(
            str(pdf_path),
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

        # Document Header
        story.append(Paragraph("ShopAssure QMS — Requirements Management Dossier", title_style))
        story.append(Paragraph(f"Project: <b>{proj_name}</b> | Concepts: ISO/IEC/IEEE 29148:2018 (Not formally assessed) | Generated: {datetime.datetime.now().strftime('%d-%b-%Y %H:%M UTC')}", subtitle_style))
        story.append(Spacer(1, 14))

        # KPI Metrics Table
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

        # 1. Procedure Task Matrix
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

        # 2. RTM Sample Forward Chain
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

        # 3. Change Requests Log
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
        print(f"  [+] Created: {pdf_path.name} ({pdf_path.stat().st_size:,} bytes)")

        print("\n[SUCCESS] All reports and Excel sheets generated successfully in D:\\E-comm\\exports\\!")

    finally:
        db.close()


if __name__ == "__main__":
    export_all()
