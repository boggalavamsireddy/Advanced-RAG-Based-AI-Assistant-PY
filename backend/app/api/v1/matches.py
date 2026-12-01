"""Module 5: Career Match Intelligence API endpoints."""

from typing import List

from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.models import JobDescription, MatchAnalysis, Resume, User
from app.schemas.schemas import MatchBreakdownSchema, MatchRequest, MatchResponse, ResumeExtractionData
from app.services.activity_service import log_activity
from app.services.match_engine import compute_explainable_match

router = APIRouter(prefix="/matches", tags=["Matches"])


def _to_match_response(match: MatchAnalysis, resume: Resume | None, job: JobDescription | None) -> MatchResponse:
    return MatchResponse(
        id=match.id,
        resume_id=match.resume_id,
        job_id=match.job_id,
        resume_filename=resume.filename if resume else None,
        job_title=job.title if job else None,
        job_company=job.company if job else None,
        overall_score=match.overall_score,
        breakdown=MatchBreakdownSchema(**match.breakdown),
        matched_skills=match.matched_skills,
        missing_skills=match.missing_skills,
        partial_matches=match.partial_matches,
        missing_qualifications=match.missing_qualifications,
        supporting_evidence=match.supporting_evidence,
        recommendations=match.recommendations,
        limitations=match.limitations,
        analysis_method=match.analysis_method,
        disclaimer=match.disclaimer,
        created_at=match.created_at,
    )


@router.post("", response_model=MatchResponse, status_code=status.HTTP_201_CREATED)
def run_match_analysis(
    payload: MatchRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    resume = (
        db.query(Resume)
        .filter(Resume.id == payload.resume_id, Resume.user_id == current_user.id)
        .first()
    )
    if not resume:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")

    job = (
        db.query(JobDescription)
        .filter(JobDescription.id == payload.job_id, JobDescription.user_id == current_user.id)
        .first()
    )
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job description not found.")

    if resume.extraction:
        extraction = ResumeExtractionData(
            personal_info=resume.extraction.personal_info,
            summary=resume.extraction.summary,
            education=resume.extraction.education,
            experience=resume.extraction.experience,
            projects=resume.extraction.projects,
            skills=resume.extraction.skills,
            certifications=resume.extraction.certifications,
        )
    else:
        extraction = ResumeExtractionData()

    result = compute_explainable_match(
        raw_text=resume.raw_text,
        extraction=extraction,
        job_title=job.title,
        job_raw_text=job.raw_text,
        required_skills=job.required_skills,
        preferred_skills=job.preferred_skills,
        qualifications=job.qualifications,
        responsibilities=job.responsibilities,
        experience_years_min=job.experience_years_min,
    )

    match = MatchAnalysis(
        user_id=current_user.id,
        resume_id=resume.id,
        job_id=job.id,
        **result,
    )
    db.add(match)
    db.flush()

    log_activity(
        db,
        current_user.id,
        "match_analyzed",
        f"Evaluated match between '{resume.filename}' and '{job.title}' ({result['overall_score']}%).",
        "match",
        match.id,
    )
    db.commit()
    db.refresh(match)
    return _to_match_response(match, resume, job)


@router.get("", response_model=List[MatchResponse])
def list_matches(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    matches = (
        db.query(MatchAnalysis)
        .filter(MatchAnalysis.user_id == current_user.id)
        .order_by(MatchAnalysis.created_at.desc())
        .all()
    )
    res_map = {r.id: r for r in db.query(Resume).filter(Resume.user_id == current_user.id).all()}
    job_map = {
        j.id: j for j in db.query(JobDescription).filter(JobDescription.user_id == current_user.id).all()
    }
    return [_to_match_response(m, res_map.get(m.resume_id), job_map.get(m.job_id)) for m in matches]


@router.get("/{match_id}", response_model=MatchResponse)
def get_match(
    match_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    match = (
        db.query(MatchAnalysis)
        .filter(MatchAnalysis.id == match_id, MatchAnalysis.user_id == current_user.id)
        .first()
    )
    if not match:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Match analysis not found.")
    res = db.query(Resume).filter(Resume.id == match.resume_id).first()
    job = db.query(JobDescription).filter(JobDescription.id == match.job_id).first()
    return _to_match_response(match, res, job)


@router.delete("/{match_id}", status_code=status.HTTP_200_OK)
def delete_match(
    match_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    match = (
        db.query(MatchAnalysis)
        .filter(MatchAnalysis.id == match_id, MatchAnalysis.user_id == current_user.id)
        .first()
    )
    if not match:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Match analysis not found.")
    db.delete(match)
    db.commit()
    return {"message": "Match analysis deleted."}
