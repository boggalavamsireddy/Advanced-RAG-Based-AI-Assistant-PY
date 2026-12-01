"""Module 10: Account, Privacy, AI Configuration, and Data Export endpoints."""

from datetime import datetime, timezone
import shutil

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import verify_password
from app.models.models import (
    AIRecommendation,
    CareerApplication,
    GeneratedReport,
    JobDescription,
    MatchAnalysis,
    Resume,
    Skill,
    User,
)
from app.schemas.schemas import (
    AIConfigStatusResponse,
    AIConfigUpdateRequest,
    DeleteAccountRequest,
    UserProfileResponse,
    UserProfileUpdateRequest,
)
from app.services.activity_service import log_activity

router = APIRouter(prefix="/account", tags=["Account & Privacy"])


def _build_ai_status(user: User) -> AIConfigStatusResponse:
    settings = get_settings()
    ai_active = (
        settings.ai_configured and user.preferred_ai_provider != "deterministic"
    )
    return AIConfigStatusResponse(
        active_mode="ai" if ai_active else "deterministic_fallback",
        server_provider=settings.AI_PROVIDER if settings.ai_configured else "none",
        server_ai_configured=settings.ai_configured,
        user_preferred_provider=user.preferred_ai_provider,
        user_preferred_model=user.preferred_ai_model,
        fallback_note=(
            "Live LLM provider is configured and active for structured intelligence."
            if ai_active
            else "No LLM API key is configured (or deterministic mode selected). NEXUS AI runs its documented deterministic analysis & heuristic fallback engine locally."
        ),
    )


@router.get("/ai-config", response_model=AIConfigStatusResponse)
def get_ai_config(current_user: User = Depends(get_current_user)):
    return _build_ai_status(current_user)


@router.patch("/ai-config", response_model=AIConfigStatusResponse)
def update_ai_config(
    payload: AIConfigUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    current_user.preferred_ai_provider = payload.preferred_ai_provider
    current_user.preferred_ai_model = (
        payload.preferred_ai_model.strip() if payload.preferred_ai_model else None
    )
    log_activity(
        db,
        current_user.id,
        "ai_config_updated",
        f"Updated AI preference to '{payload.preferred_ai_provider}'.",
    )
    db.commit()
    db.refresh(current_user)
    return _build_ai_status(current_user)


@router.patch("/profile", response_model=UserProfileResponse)
def update_profile(
    payload: UserProfileUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.full_name is not None:
        current_user.full_name = payload.full_name.strip()
    if payload.headline is not None:
        current_user.headline = payload.headline.strip() or None
    if payload.target_role is not None:
        current_user.target_role = payload.target_role.strip() or None
    if payload.location is not None:
        current_user.location = payload.location.strip() or None

    log_activity(db, current_user.id, "profile_updated", "Updated career profile details.")
    db.commit()
    db.refresh(current_user)
    return UserProfileResponse.model_validate(current_user)


@router.get("/export")
def export_user_data(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    resumes = db.query(Resume).filter(Resume.user_id == current_user.id).all()
    skills = db.query(Skill).filter(Skill.user_id == current_user.id).all()
    jobs = db.query(JobDescription).filter(JobDescription.user_id == current_user.id).all()
    matches = db.query(MatchAnalysis).filter(MatchAnalysis.user_id == current_user.id).all()
    applications = db.query(CareerApplication).filter(CareerApplication.user_id == current_user.id).all()
    recommendations = db.query(AIRecommendation).filter(AIRecommendation.user_id == current_user.id).all()
    reports = db.query(GeneratedReport).filter(GeneratedReport.user_id == current_user.id).all()

    return {
        "exported_at": datetime.now(timezone.utc).isoformat(),
        "platform": "NEXUS AI",
        "profile": UserProfileResponse.model_validate(current_user).model_dump(mode="json"),
        "skills": [{"name": s.name, "category": s.category, "source": s.source} for s in skills],
        "resumes": [
            {
                "id": r.id,
                "filename": r.filename,
                "file_type": r.file_type,
                "extraction_status": r.extraction_status,
                "ats_analysis": r.ats_analysis,
                "extraction": (
                    {
                        "personal_info": r.extraction.personal_info,
                        "summary": r.extraction.summary,
                        "education": r.extraction.education,
                        "experience": r.extraction.experience,
                        "projects": r.extraction.projects,
                        "skills": r.extraction.skills,
                        "certifications": r.extraction.certifications,
                    }
                    if r.extraction
                    else None
                ),
                "created_at": r.created_at.isoformat(),
            }
            for r in resumes
        ],
        "jobs": [
            {
                "id": j.id,
                "title": j.title,
                "company": j.company,
                "required_skills": j.required_skills,
                "preferred_skills": j.preferred_skills,
                "qualifications": j.qualifications,
                "created_at": j.created_at.isoformat(),
            }
            for j in jobs
        ],
        "matches": [
            {
                "id": m.id,
                "resume_id": m.resume_id,
                "job_id": m.job_id,
                "overall_score": m.overall_score,
                "breakdown": m.breakdown,
                "matched_skills": m.matched_skills,
                "missing_skills": m.missing_skills,
                "created_at": m.created_at.isoformat(),
            }
            for m in matches
        ],
        "applications": [
            {
                "id": a.id,
                "company": a.company,
                "position": a.position,
                "status": a.status,
                "notes": a.notes,
                "created_at": a.created_at.isoformat(),
            }
            for a in applications
        ],
        "recommendations": [
            {"id": rec.id, "category": rec.category, "title": rec.title, "content": rec.content}
            for rec in recommendations
        ],
        "reports": [
            {"id": rep.id, "report_type": rep.report_type, "title": rep.title, "created_at": rep.created_at.isoformat()}
            for rep in reports
        ],
    }


@router.delete("", status_code=status.HTTP_200_OK)
def delete_account(
    payload: DeleteAccountRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.confirm_email.strip().lower() != current_user.email.lower():
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Confirmation email does not match your account email.",
        )
    if not verify_password(payload.password, current_user.hashed_password):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Incorrect password.",
        )

    settings = get_settings()
    user_resume_dir = settings.resumes_dir / current_user.id
    user_report_dir = settings.reports_dir / current_user.id
    shutil.rmtree(user_resume_dir, ignore_errors=True)
    shutil.rmtree(user_report_dir, ignore_errors=True)

    db.delete(current_user)
    db.commit()
    return {"message": "Account and all associated documents and records have been permanently deleted."}
