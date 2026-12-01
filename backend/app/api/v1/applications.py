"""Module 8: Career Application Control endpoints."""

from datetime import datetime, timezone
from typing import Dict, List

from fastapi import APIRouter, Depends, HTTPException, Query, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.database import get_db
from app.models.models import CareerApplication, JobDescription, Resume, User
from app.schemas.schemas import (
    ApplicationAnalyticsResponse,
    ApplicationCreateRequest,
    ApplicationResponse,
    ApplicationUpdateRequest,
)
from app.services.activity_service import log_activity

router = APIRouter(prefix="/applications", tags=["Applications"])


@router.post("", response_model=ApplicationResponse, status_code=status.HTTP_201_CREATED)
def create_application(
    payload: ApplicationCreateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    if payload.job_id:
        job = (
            db.query(JobDescription)
            .filter(JobDescription.id == payload.job_id, JobDescription.user_id == current_user.id)
            .first()
        )
        if not job:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Referenced job not found.")

    if payload.resume_id:
        resume = (
            db.query(Resume)
            .filter(Resume.id == payload.resume_id, Resume.user_id == current_user.id)
            .first()
        )
        if not resume:
            raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Referenced resume not found.")

    applied_dt = payload.applied_date
    if payload.status == "applied" and applied_dt is None:
        applied_dt = datetime.now(timezone.utc)

    app_row = CareerApplication(
        user_id=current_user.id,
        job_id=payload.job_id,
        resume_id=payload.resume_id,
        company=payload.company.strip(),
        position=payload.position.strip(),
        location=payload.location.strip() if payload.location else None,
        status=payload.status,
        applied_date=applied_dt,
        interview_date=payload.interview_date,
        interview_notes=payload.interview_notes,
        salary_range=payload.salary_range,
        job_url=payload.job_url,
        notes=payload.notes,
    )
    db.add(app_row)
    db.flush()
    log_activity(
        db,
        current_user.id,
        "application_created",
        f"Added application for {app_row.position} at {app_row.company} ({app_row.status}).",
        "application",
        app_row.id,
    )
    db.commit()
    db.refresh(app_row)
    return ApplicationResponse.model_validate(app_row)


@router.get("", response_model=List[ApplicationResponse])
def list_applications(
    status_filter: str | None = Query(default=None, alias="status"),
    search: str | None = Query(default=None, max_length=120),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    query = db.query(CareerApplication).filter(CareerApplication.user_id == current_user.id)
    if status_filter and status_filter != "all":
        query = query.filter(CareerApplication.status == status_filter)
    apps = query.order_by(CareerApplication.updated_at.desc()).all()
    if search:
        q = search.lower()
        apps = [
            a
            for a in apps
            if q in a.company.lower()
            or q in a.position.lower()
            or (a.location and q in a.location.lower())
        ]
    return [ApplicationResponse.model_validate(a) for a in apps]


@router.get("/analytics", response_model=ApplicationAnalyticsResponse)
def get_application_analytics(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    apps = (
        db.query(CareerApplication)
        .filter(CareerApplication.user_id == current_user.id)
        .all()
    )
    by_status: Dict[str, int] = {
        "saved": 0,
        "applied": 0,
        "screening": 0,
        "interview": 0,
        "offer": 0,
        "rejected": 0,
        "withdrawn": 0,
    }
    for app in apps:
        by_status[app.status] = by_status.get(app.status, 0) + 1

    submitted = len([a for a in apps if a.status != "saved"])
    responded = len([a for a in apps if a.status in {"screening", "interview", "offer", "rejected"}])
    interviewed = len([a for a in apps if a.status in {"interview", "offer"}])

    response_rate = round((responded / submitted) * 100.0, 1) if submitted else 0.0
    interview_rate = round((interviewed / submitted) * 100.0, 1) if submitted else 0.0

    now = datetime.now(timezone.utc)
    upcoming = [
        ApplicationResponse.model_validate(a)
        for a in sorted(
            [
                x
                for x in apps
                if x.interview_date
                and (x.interview_date.replace(tzinfo=timezone.utc) if x.interview_date.tzinfo is None else x.interview_date) >= now
            ],
            key=lambda x: x.interview_date,
        )
    ]

    return ApplicationAnalyticsResponse(
        total_applications=len(apps),
        by_status=by_status,
        response_rate_pct=response_rate,
        interview_rate_pct=interview_rate,
        upcoming_interviews=upcoming,
    )


@router.patch("/{app_id}", response_model=ApplicationResponse)
def update_application(
    app_id: str,
    payload: ApplicationUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    app_row = (
        db.query(CareerApplication)
        .filter(CareerApplication.id == app_id, CareerApplication.user_id == current_user.id)
        .first()
    )
    if not app_row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Application not found.")

    update_data = payload.model_dump(exclude_unset=True)
    for field, value in update_data.items():
        setattr(app_row, field, value)

    if payload.status == "applied" and app_row.applied_date is None:
        app_row.applied_date = datetime.now(timezone.utc)

    log_activity(
        db,
        current_user.id,
        "application_updated",
        f"Updated '{app_row.position}' at {app_row.company} → status '{app_row.status}'.",
        "application",
        app_row.id,
    )
    db.commit()
    db.refresh(app_row)
    return ApplicationResponse.model_validate(app_row)


@router.delete("/{app_id}", status_code=status.HTTP_200_OK)
def delete_application(
    app_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    app_row = (
        db.query(CareerApplication)
        .filter(CareerApplication.id == app_id, CareerApplication.user_id == current_user.id)
        .first()
    )
    if not app_row:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Application not found.")
    label = f"{app_row.position} at {app_row.company}"
    db.delete(app_row)
    log_activity(
        db, current_user.id, "application_deleted", f"Removed application '{label}'.", "application", app_id
    )
    db.commit()
    return {"message": f"Application '{label}' deleted."}
