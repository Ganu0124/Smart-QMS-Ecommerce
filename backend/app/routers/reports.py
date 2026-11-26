from fastapi import APIRouter, Depends, HTTPException, Response
from fastapi.responses import StreamingResponse, FileResponse
from sqlalchemy.orm import Session
from app.database import get_db
from app.models.user import User
from app.services.auth import get_optional_current_user
from app.services.reporting import generate_csv_report, generate_pdf_report
from app.services.word_generator import generate_word_report
from app.services.audit import log_audit, get_ledger_head_hash

router = APIRouter(prefix="/api/reports", tags=["Reports"])

@router.get("/export/{report_format}/{report_type}")
def export_report(
    report_format: str, # "docx", "csv", or "pdf"
    report_type: str,   # "quality", "defects", "requirements", "tests", "releases", "capa"
    project_id: int = None,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_optional_current_user)
):
    log_audit(db, current_user, "REPORT_EXPORT", "Report", f"{report_type}.{report_format}", f"Exported {report_type} report in {report_format} format")
    head_hash = get_ledger_head_hash(db)
    
    fmt = report_format.lower().strip()
    if fmt == "csv":
        csv_buffer = generate_csv_report(db, report_type, project_id)
        return Response(
            content=csv_buffer.getvalue(),
            media_type="text/csv",
            headers={
                "Content-Disposition": f"attachment; filename=SmartQMS_{report_type}_report.csv",
                "X-Ledger-Head-Hash": head_hash,
            }
        )
    elif fmt == "pdf":
        pdf_buffer = generate_pdf_report(db, report_type, project_id)
        return StreamingResponse(
            pdf_buffer,
            media_type="application/pdf",
            headers={
                "Content-Disposition": f"attachment; filename=SmartQMS_{report_type}_report.pdf",
                "X-Ledger-Head-Hash": head_hash,
            }
        )
    elif fmt in ("docx", "doc", "word"):
        word_type_map = {
            "quality": "quality_plan",
            "defects": "defect_report",
            "requirements": "rtm_report",
            "tests": "test_report",
            "releases": "release_readiness",
            "capa": "capa_report",
        }
        mapped_type = word_type_map.get(report_type.lower(), report_type.lower())
        file_path, filename, file_size = generate_word_report(
            report_type=mapped_type,
            db=db,
            project_id=project_id or 1,
            user=current_user,
        )
        return FileResponse(
            path=str(file_path),
            filename=f"SmartQMS_{report_type}_report.docx",
            media_type="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            headers={
                "Content-Disposition": f"attachment; filename=SmartQMS_{report_type}_report.docx",
                "X-Ledger-Head-Hash": head_hash,
            }
        )
    else:
        raise HTTPException(status_code=400, detail="Invalid report format. Supported: 'docx', 'csv', 'pdf'")
