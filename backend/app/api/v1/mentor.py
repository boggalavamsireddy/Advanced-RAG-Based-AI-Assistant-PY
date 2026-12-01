"""Module 6: AI Career Mentor endpoints."""

from typing import List

from fastapi import APIRouter, Depends, HTTPException, Request, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.core.database import get_db
from app.core.security import rate_limiter
from app.models.models import AIRecommendation, JobDescription, MatchAnalysis, Resume, User
from app.schemas.schemas import (
    AnswerPracticeRequest,
    MentorRequest,
    RecommendationResponse,
    ResumeExtractionData,
)
from app.services.activity_service import log_activity
from app.services.mentor_service import evaluate_interview_answer, generate_career_guidance

router = APIRouter(prefix="/mentor", tags=["AI Career Mentor"])


@router.post("/recommendations", response_model=RecommendationResponse, status_code=status.HTTP_201_CREATED)
def create_recommendation(
    payload: MentorRequest,
    request: Request,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    rate_limiter.check(f"mentor:{current_user.id}", settings.RATE_LIMIT_AI_PER_MINUTE)

    extraction = None
    if payload.resume_id:
        resume = (
            db.query(Resume)
            .filter(Resume.id == payload.resume_id, Resume.user_id == current_user.id)
            .first()
        )
        if not resume:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")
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

    job = None
    required_skills: List[str] = []
    missing_skills: List[str] = []
    if payload.job_id:
        job = (
            db.query(JobDescription)
            .filter(JobDescription.id == payload.job_id, JobDescription.user_id == current_user.id)
            .first()
        )
        if not job:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job description not found.")
        required_skills = job.required_skills
        latest_match = (
            db.query(MatchAnalysis)
            .filter(
                MatchAnalysis.user_id == current_user.id,
                MatchAnalysis.job_id == job.id,
            )
            .order_by(MatchAnalysis.created_at.desc())
            .first()
        )
        if latest_match:
            missing_skills = latest_match.missing_skills

    title, content, method = generate_career_guidance(
        category=payload.category,
        extraction=extraction,
        job_title=job.title if job else current_user.target_role,
        job_company=job.company if job else None,
        required_skills=required_skills,
        missing_skills=missing_skills,
        focus_notes=payload.focus_notes,
        user_preferred_provider=current_user.preferred_ai_provider,
        user_preferred_model=current_user.preferred_ai_model,
    )

    rec = AIRecommendation(
        user_id=current_user.id,
        resume_id=payload.resume_id,
        job_id=payload.job_id,
        category=payload.category,
        title=title[:200],
        input_context={"focus_notes": payload.focus_notes},
        content=content,
        generation_method=method,
    )
    db.add(rec)
    db.flush()

    log_activity(
        db,
        current_user.id,
        "mentor_guidance",
        f"Generated {payload.category.replace('_', ' ')} guidance ({method}).",
        "recommendation",
        rec.id,
    )
    db.commit()
    db.refresh(rec)
    return RecommendationResponse.model_validate(rec)


@router.get("/recommendations", response_model=List[RecommendationResponse])
def list_recommendations(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    recs = (
        db.query(AIRecommendation)
        .filter(AIRecommendation.user_id == current_user.id)
        .order_by(AIRecommendation.created_at.desc())
        .all()
    )
    return [RecommendationResponse.model_validate(r) for r in recs]


@router.post("/practice-answer")
def practice_interview_answer(
    payload: AnswerPracticeRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    settings = get_settings()
    rate_limiter.check(f"mentor_practice:{current_user.id}", settings.RATE_LIMIT_AI_PER_MINUTE)

    required_skills: List[str] = []
    if payload.job_id:
        job = (
            db.query(JobDescription)
            .filter(JobDescription.id == payload.job_id, JobDescription.user_id == current_user.id)
            .first()
        )
        if not job:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job description not found.")
        required_skills = job.required_skills

    evaluation, method = evaluate_interview_answer(
        question=payload.question,
        user_answer=payload.user_answer,
        required_skills=required_skills,
        user_preferred_provider=current_user.preferred_ai_provider,
        user_preferred_model=current_user.preferred_ai_model,
    )
    log_activity(
        db,
        current_user.id,
        "interview_practiced",
        f"Evaluated interview practice answer (clarity {evaluation['clarity_score']}/100).",
    )
    db.commit()
    return {"evaluation": evaluation, "generation_method": method}


@router.delete("/recommendations/{rec_id}", status_code=status.HTTP_200_OK)
def delete_recommendation(
    rec_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    rec = (
        db.query(AIRecommendation)
        .filter(AIRecommendation.id == rec_id, AIRecommendation.user_id == current_user.id)
        .first()
    )
    if not rec:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Recommendation not found.")
    db.delete(rec)
    db.commit()
    return {"message": "Recommendation deleted."}
