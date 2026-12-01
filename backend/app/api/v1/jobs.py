"""Module 4: Job Intelligence Engine endpoints."""

from typing import Dict, List

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.models import JobDescription, Resume, User
from app.schemas.schemas import (
    JobCompareItem,
    JobCompareRequest,
    JobCompareResponse,
    JobCreateRequest,
    JobResponse,
    JobUpdateRequest,
)
from app.services.activity_service import log_activity
from app.services.job_parser import parse_job_description
from app.services.skill_taxonomy import normalize_skill

router = APIRouter(prefix="/jobs", tags=["Jobs"])


@router.post("", response_model=JobResponse, status_code=status.HTTP_201_CREATED)
def create_job(
    payload: JobCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    parsed, method = parse_job_description(
        title=payload.title.strip(),
        raw_text=payload.raw_text.strip(),
        user_preferred_provider=current_user.preferred_ai_provider,
        user_preferred_model=current_user.preferred_ai_model,
    )

    job = JobDescription(
        user_id=current_user.id,
        title=payload.title.strip(),
        company=payload.company.strip(),
        location=payload.location.strip() if payload.location else None,
        employment_type=payload.employment_type.strip() if payload.employment_type else None,
        source_url=payload.source_url.strip() if payload.source_url else None,
        raw_text=payload.raw_text.strip(),
        responsibilities=parsed.responsibilities,
        required_skills=parsed.required_skills,
        preferred_skills=parsed.preferred_skills,
        qualifications=parsed.qualifications,
        experience_years_min=parsed.experience_years_min,
        experience_level=parsed.experience_level,
        extraction_method=method,
    )
    db.add(job)
    db.flush()
    log_activity(
        db,
        current_user.id,
        "job_saved",
        f"Analyzed and saved job '{job.title}' at {job.company}.",
        "job",
        job.id,
    )
    db.commit()
    db.refresh(job)
    return JobResponse.model_validate(job)


@router.get("", response_model=List[JobResponse])
def list_jobs(
    search: str | None = Query(default=None, max_length=120),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    jobs = (
        db.query(JobDescription)
        .filter(JobDescription.user_id == current_user.id)
        .order_by(JobDescription.created_at.desc())
        .all()
    )
    if search:
        q = search.lower()
        jobs = [j for j in jobs if q in j.title.lower() or q in j.company.lower()]
    return [JobResponse.model_validate(j) for j in jobs]


@router.get("/{job_id}", response_model=JobResponse)
def get_job(
    job_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    job = (
        db.query(JobDescription)
        .filter(JobDescription.id == job_id, JobDescription.user_id == current_user.id)
        .first()
    )
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job description not found.")
    return JobResponse.model_validate(job)


@router.patch("/{job_id}", response_model=JobResponse)
def update_job(
    job_id: str,
    payload: JobUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    job = (
        db.query(JobDescription)
        .filter(JobDescription.id == job_id, JobDescription.user_id == current_user.id)
        .first()
    )
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job description not found.")

    if payload.title is not None:
        job.title = payload.title.strip()
    if payload.company is not None:
        job.company = payload.company.strip()
    if payload.location is not None:
        job.location = payload.location.strip() or None
    if payload.employment_type is not None:
        job.employment_type = payload.employment_type.strip() or None
    if payload.source_url is not None:
        job.source_url = payload.source_url.strip() or None
    if payload.responsibilities is not None:
        job.responsibilities = [r.strip() for r in payload.responsibilities if r.strip()]
    if payload.required_skills is not None:
        job.required_skills = list(
            dict.fromkeys(normalize_skill(s) for s in payload.required_skills if s.strip())
        )
    if payload.preferred_skills is not None:
        job.preferred_skills = list(
            dict.fromkeys(normalize_skill(s) for s in payload.preferred_skills if s.strip())
        )
    if payload.qualifications is not None:
        job.qualifications = [q.strip() for q in payload.qualifications if q.strip()]
    if payload.experience_years_min is not None:
        job.experience_years_min = payload.experience_years_min
    if payload.experience_level is not None:
        job.experience_level = payload.experience_level.strip() or None

    log_activity(
        db,
        current_user.id,
        "job_updated",
        f"Updated extracted requirements for '{job.title}'.",
        "job",
        job.id,
    )
    db.commit()
    db.refresh(job)
    return JobResponse.model_validate(job)


@router.delete("/{job_id}", status_code=status.HTTP_200_OK)
def delete_job(
    job_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    job = (
        db.query(JobDescription)
        .filter(JobDescription.id == job_id, JobDescription.user_id == current_user.id)
        .first()
    )
    if not job:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Job description not found.")
    title = job.title
    db.delete(job)
    log_activity(db, current_user.id, "job_deleted", f"Deleted job '{title}'.", "job", job_id)
    db.commit()
    return {"message": f"Job '{title}' deleted."}


@router.post("/compare", response_model=JobCompareResponse)
def compare_jobs(
    payload: JobCompareRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    jobs = (
        db.query(JobDescription)
        .filter(JobDescription.id.in_(payload.job_ids), JobDescription.user_id == current_user.id)
        .all()
    )
    if len(jobs) < 2:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Please select at least 2 saved jobs that belong to your account.",
        )

    resume_skills_set = set()
    if payload.resume_id:
        res = (
            db.query(Resume)
            .filter(Resume.id == payload.resume_id, Resume.user_id == current_user.id)
            .first()
        )
        if not res:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")
        if res.extraction:
            resume_skills_set = {normalize_skill(s).lower() for s in res.extraction.skills}

    req_sets = [set(j.required_skills) for j in jobs]
    common_required = sorted(set.intersection(*req_sets)) if req_sets else []

    unique_by_job: Dict[str, List[str]] = {}
    items: List[JobCompareItem] = []
    for j in jobs:
        others = set().union(*(set(o.required_skills) for o in jobs if o.id != j.id))
        unique_by_job[j.id] = sorted(set(j.required_skills) - others)

        shared = []
        missing = []
        fit_score = None
        if resume_skills_set:
            for sk in j.required_skills:
                if normalize_skill(sk).lower() in resume_skills_set:
                    shared.append(sk)
                else:
                    missing.append(sk)
            fit_score = (
                round((len(shared) / len(j.required_skills)) * 100.0, 1)
                if j.required_skills
                else 70.0
            )
        items.append(
            JobCompareItem(
                job=JobResponse.model_validate(j),
                shared_skills_with_resume=shared,
                missing_skills_from_resume=missing,
                estimated_fit_score=fit_score,
            )
        )

    return JobCompareResponse(
        jobs=items,
        common_required_skills=common_required,
        unique_skills_by_job=unique_by_job,
    )
