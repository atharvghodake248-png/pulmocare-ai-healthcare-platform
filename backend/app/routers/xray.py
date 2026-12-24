"""Chest X-ray upload, ConvNeXtV2 AI preliminary analysis, and private report download routes."""

from pathlib import Path

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile, status
from fastapi.responses import FileResponse, HTMLResponse
from sqlalchemy.orm import Session

from app.database import get_db
from app.models import Appointment, DoctorProfile, MedicalFile, PatientProfile, User, XrayAnalysis
from app.security import get_current_user, require_roles
from app.services.pdf_docs import render_xray_report_html
from app.services.storage import save_generated_document, validate_and_save_xray_image
from app.services.xray_inference import analyze_with_model, densenet_service, xray_service

router = APIRouter(prefix="/api/xray", tags=["X-Ray AI Analysis"])


def _can_access_xray(db: Session, user: User, patient_id: int) -> bool:
    if user.role == "patient":
        p = db.query(PatientProfile).filter(PatientProfile.user_id == user.id).first()
        return p is not None and p.id == patient_id
    if user.role == "doctor":
        doc = db.query(DoctorProfile).filter(DoctorProfile.user_id == user.id).first()
        if not doc:
            return False
        return (
            db.query(Appointment.id)
            .filter(
                Appointment.doctor_id == doc.id,
                Appointment.patient_id == patient_id,
                Appointment.status.in_(["requested", "confirmed", "rescheduled", "completed"]),
            )
            .first()
            is not None
        )
    return user.role == "admin"


@router.get("/model-status")
def get_model_status(current_user: User = Depends(get_current_user)):
    conv_status = xray_service.get_status()
    dense_status = densenet_service.get_status()
    return {
        **conv_status,
        "models": {
            "convnextv2": conv_status,
            "densenet121": dense_status,
        },
    }


@router.post("/analyze", status_code=status.HTTP_201_CREATED)
def upload_and_analyze_xray(
    file: UploadFile = File(...),
    model_choice: str = Form("convnextv2"),
    current_user: User = Depends(require_roles("patient")),
    db: Session = Depends(get_db),
):
    patient = db.query(PatientProfile).filter(PatientProfile.user_id == current_user.id).first()
    if not patient:
        patient = PatientProfile(user_id=current_user.id)
        db.add(patient)
        db.flush()

    stored_path, mime_type, size_bytes, sha256_hash = validate_and_save_xray_image(
        file, current_user.id
    )

    med_file = MedicalFile(
        owner_user_id=current_user.id,
        file_category="xray_image",
        original_filename=Path(file.filename or "xray.png").name,
        stored_path=str(stored_path),
        mime_type=mime_type,
        file_size_bytes=size_bytes,
        sha256_hash=sha256_hash,
    )
    db.add(med_file)
    db.flush()

    result = analyze_with_model(stored_path, model_choice=model_choice)

    report_file_id = None
    if result.status == "completed" and result.scores is not None:
        html_bytes = render_xray_report_html(
            analysis_id=med_file.id,
            patient_name=current_user.full_name,
            model_name=result.model_name,
            model_version=result.model_version,
            analyzed_at=result.analyzed_at,
            scores=result.scores,
            top_finding=result.top_finding,
            limitations_notice=result.limitations_notice,
        )
        rep_path = save_generated_document(
            "xray_reports", f"xray_report_{med_file.id}.html", html_bytes
        )
        rep_file = MedicalFile(
            owner_user_id=current_user.id,
            file_category="xray_report",
            original_filename=f"xray_report_{med_file.id}.html",
            stored_path=str(rep_path),
            mime_type="text/html",
            file_size_bytes=len(html_bytes),
        )
        db.add(rep_file)
        db.flush()
        report_file_id = rep_file.id

    analysis = XrayAnalysis(
        patient_id=patient.id,
        medical_file_id=med_file.id,
        model_name=result.model_name,
        model_version=result.model_version,
        analysis_status=result.status,
        predictions_json=result.scores,
        top_finding=result.top_finding,
        limitations_notice=result.limitations_notice,
        error_message=result.error_message,
        report_file_id=report_file_id,
        analyzed_at=result.analyzed_at,
    )
    db.add(analysis)
    db.commit()
    db.refresh(analysis)

    return {
        "id": analysis.id,
        "analysis_status": analysis.analysis_status,
        "model_name": analysis.model_name,
        "model_version": analysis.model_version,
        "labels": result.labels,
        "predictions": analysis.predictions_json,
        "top_finding": analysis.top_finding,
        "limitations_notice": analysis.limitations_notice,
        "error_message": analysis.error_message,
        "analyzed_at": analysis.analyzed_at,
        "original_filename": med_file.original_filename,
    }


@router.get("/my-analyses")
def list_my_analyses(
    current_user: User = Depends(require_roles("patient")),
    db: Session = Depends(get_db),
):
    patient = db.query(PatientProfile).filter(PatientProfile.user_id == current_user.id).first()
    if not patient:
        return {"items": []}
    rows = (
        db.query(XrayAnalysis)
        .filter(XrayAnalysis.patient_id == patient.id)
        .order_by(XrayAnalysis.created_at.desc())
        .all()
    )
    return {
        "items": [
            {
                "id": a.id,
                "original_filename": a.medical_file.original_filename if a.medical_file else "xray",
                "analysis_status": a.analysis_status,
                "model_name": a.model_name,
                "model_version": a.model_version,
                "predictions": a.predictions_json,
                "top_finding": a.top_finding,
                "limitations_notice": a.limitations_notice,
                "error_message": a.error_message,
                "analyzed_at": a.analyzed_at,
                "created_at": a.created_at,
            }
            for a in rows
        ]
    }


@router.get("/{analysis_id}/image")
def get_xray_image(
    analysis_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    analysis = db.get(XrayAnalysis, analysis_id)
    if not analysis:
        raise HTTPException(status_code=404, detail="X-ray analysis not found.")
    if not _can_access_xray(db, current_user, analysis.patient_id):
        raise HTTPException(status_code=403, detail="Access denied to this X-ray image.")
    med_file = db.get(MedicalFile, analysis.medical_file_id)
    if not med_file or not Path(med_file.stored_path).is_file():
        raise HTTPException(status_code=404, detail="Image file not found on disk.")
    return FileResponse(med_file.stored_path, media_type=med_file.mime_type)


@router.get("/{analysis_id}/report")
def download_xray_report(
    analysis_id: int,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    analysis = db.get(XrayAnalysis, analysis_id)
    if not analysis:
        raise HTTPException(status_code=404, detail="X-ray analysis not found.")
    if not _can_access_xray(db, current_user, analysis.patient_id):
        raise HTTPException(status_code=403, detail="Access denied to this X-ray report.")
    if analysis.analysis_status != "completed" or not analysis.predictions_json:
        raise HTTPException(
            status_code=400,
            detail="Report is only available for completed analyses.",
        )

    patient = db.get(PatientProfile, analysis.patient_id)
    p_user = db.get(User, patient.user_id) if patient else None
    html_bytes = render_xray_report_html(
        analysis_id=analysis.id,
        patient_name=p_user.full_name if p_user else "Patient",
        model_name=analysis.model_name,
        model_version=analysis.model_version,
        analyzed_at=analysis.analyzed_at or analysis.created_at,
        scores=analysis.predictions_json,
        top_finding=analysis.top_finding,
        limitations_notice=analysis.limitations_notice,
    )
    return HTMLResponse(
        content=html_bytes.decode("utf-8"),
        headers={"Content-Disposition": f'attachment; filename="xray_report_{analysis.id}.html"'},
    )
