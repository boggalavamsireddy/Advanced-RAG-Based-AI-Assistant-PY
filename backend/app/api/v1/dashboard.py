"""Module 2: Intelligent Command Center Dashboard endpoints."""

from collections import Counter
from typing import Dict, List

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.models import (
    ActivityLog,
    CareerApplication,
    JobDescription,
    MatchAnalysis,
    Resume,
    Skill,
    User,
)
from app.schemas.schemas import (
    ActivityItemSchema,
    DashboardSummaryResponse,
    MatchBreakdownSchema,
    MatchResponse,
)

router = APIRouter(prefix="/dashboard", tags=["Dashboard"])


@router.get("/summary", response_model=DashboardSummaryResponse)
def get_dashboard_summary(
    search: str | None = Query(default=None, max_length=120),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    resumes = (
        db.query(Resume)
        .filter(Resume.user_id == current_user.id)
        .order_by(Resume.is_primary.desc(), Resume.created_at.desc())
        .all()
    )
    primary_resume = resumes[0] if resumes else None
    primary_ats_score = (
        primary_resume.ats_analysis.get("estimated_ats_score")
        if primary_resume and primary_resume.ats_analysis
        else None
    )

    skills = db.query(Skill).filter(Skill.user_id == current_user.id).all()
    cat_counts = Counter(s.category for s in skills)
    skill_coverage_top = [
        {"category": cat, "count": count} for cat, count in cat_counts.most_common(6)
    ]

    jobs = db.query(JobDescription).filter(JobDescription.user_id == current_user.id).all()
    job_lookup = {j.id: j for j in jobs}
    resume_lookup = {r.id: r for r in resumes}

    matches_query = (
        db.query(MatchAnalysis)
        .filter(MatchAnalysis.user_id == current_user.id)
        .order_by(MatchAnalysis.created_at.desc())
    )
    all_matches = matches_query.all()
    avg_match = (
        round(sum(m.overall_score for m in all_matches) / len(all_matches), 1)
        if all_matches
        else None
    )

    filtered_matches = all_matches
    if search:
        q = search.lower()
        filtered_matches = [
            m
            for m in all_matches
            if (job_lookup.get(m.job_id) and (q in job_lookup[m.job_id].title.lower() or q in job_lookup[m.job_id].company.lower()))
            or (resume_lookup.get(m.resume_id) and q in resume_lookup[m.resume_id].filename.lower())
        ]

    recent_matches: List[MatchResponse] = []
    for m in filtered_matches[:5]:
        job = job_lookup.get(m.job_id)
        res = resume_lookup.get(m.resume_id)
        recent_matches.append(
            MatchResponse(
                id=m.id,
                resume_id=m.resume_id,
                job_id=m.job_id,
                resume_filename=res.filename if res else None,
                job_title=job.title if job else None,
                job_company=job.company if job else None,
                overall_score=m.overall_score,
                breakdown=MatchBreakdownSchema(**m.breakdown),
                matched_skills=m.matched_skills,
                missing_skills=m.missing_skills,
                partial_matches=m.partial_matches,
                missing_qualifications=m.missing_qualifications,
                supporting_evidence=m.supporting_evidence,
                recommendations=m.recommendations,
                limitations=m.limitations,
                analysis_method=m.analysis_method,
                disclaimer=m.disclaimer,
                created_at=m.created_at,
            )
        )

    applications = (
        db.query(CareerApplication).filter(CareerApplication.user_id == current_user.id).all()
    )
    status_counts: Dict[str, int] = {
        "saved": 0,
        "applied": 0,
        "screening": 0,
        "interview": 0,
        "offer": 0,
        "rejected": 0,
        "withdrawn": 0,
    }
    for app in applications:
        status_counts[app.status] = status_counts.get(app.status, 0) + 1

    act_query = (
        db.query(ActivityLog)
        .filter(ActivityLog.user_id == current_user.id)
        .order_by(ActivityLog.created_at.desc())
    )
    activities = act_query.limit(20).all()
    if search:
        q = search.lower()
        activities = [a for a in activities if q in a.description.lower() or q in a.action_type.lower()]
    recent_activities = [ActivityItemSchema.model_validate(a) for a in activities[:8]]

    # Derived Career Readiness Score (0-100) from real user data
    resume_factor = min(30.0, (primary_ats_score or 0.0) * 0.30) if resumes else 0.0
    skill_factor = min(20.0, (len(skills) / 10.0) * 20.0)
    match_factor = min(25.0, ((avg_match or 0.0) / 100.0) * 25.0) if all_matches else 0.0
    pipeline_factor = min(25.0, (len(applications) / 5.0) * 25.0)
    readiness_score = round(resume_factor + skill_factor + match_factor + pipeline_factor, 1)

    action_recommendations: List[str] = []
    if not resumes:
        action_recommendations.append("Upload your PDF or DOCX resume in Resume Intelligence to unlock ATS diagnostics and matching.")
    elif primary_ats_score is not None and primary_ats_score < 75:
        action_recommendations.append(f"Review ATS diagnostics on '{primary_resume.filename}' (currently {primary_ats_score}%) to tighten bullets and sections.")
    if not jobs:
        action_recommendations.append("Save at least one target job description in Job Intelligence to parse required and preferred skills.")
    if resumes and jobs and not all_matches:
        action_recommendations.append("Run your first Career Match analysis to benchmark skill coverage and identify gaps.")
    if not applications:
        action_recommendations.append("Log active opportunities in Application Control to track pipeline conversion and interviews.")
    if not action_recommendations:
        action_recommendations.append("Explore AI Career Mentor for interview answer practice and gap-closing portfolio projects.")

    return DashboardSummaryResponse(
        resume_count=len(resumes),
        primary_resume_ats_score=primary_ats_score,
        total_skills_tracked=len(skills),
        saved_jobs_count=len(jobs),
        match_analyses_count=len(all_matches),
        average_match_score=avg_match,
        applications_count=len(applications),
        active_interviews_count=status_counts.get("interview", 0),
        career_readiness_score=readiness_score,
        career_readiness_breakdown={
            "resume_quality": round(resume_factor, 1),
            "skill_inventory": round(skill_factor, 1),
            "job_alignment": round(match_factor, 1),
            "pipeline_momentum": round(pipeline_factor, 1),
        },
        skill_coverage_top=skill_coverage_top,
        application_status_counts=status_counts,
        recent_matches=recent_matches,
        recent_activities=recent_activities,
        action_recommendations=action_recommendations,
    )
