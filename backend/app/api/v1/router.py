"""Combined API v1 router."""

from fastapi import APIRouter

from app.api.v1 import (
    account,
    applications,
    auth,
    dashboard,
    jobs,
    matches,
    mentor,
    reports,
    resumes,
)

api_router = APIRouter()
api_router.include_router(auth.router)
api_router.include_router(dashboard.router)
api_router.include_router(resumes.router)
api_router.include_router(jobs.router)
api_router.include_router(matches.router)
api_router.include_router(mentor.router)
api_router.include_router(applications.router)
api_router.include_router(reports.router)
api_router.include_router(account.router)
