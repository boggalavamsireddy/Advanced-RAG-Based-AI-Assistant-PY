"""Module 3 & 7: Resume Intelligence Engine & ATS Quality endpoints."""

from pathlib import Path
from typing import List

from fastapi import APIRouter, Depends, File, HTTPException, UploadFile, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.core.config import get_settings
from app.core.database import get_db
from app.models.models import Resume, ResumeExtraction, User
from app.schemas.schemas import (
    ATSAnalysisSchema,
    ResumeExtractionData,
    ResumeExtractionUpdateRequest,
    ResumeListItem,
    ResumeResponse,
)
from app.services.activity_service import log_activity
from app.services.ats_analyzer import analyze_resume_ats
from app.services.document_parser import extract_text_from_document, validate_and_store_resume
from app.services.resume_extractor import extract_resume_structured, sync_user_skills_from_resume
from app.services.skill_taxonomy import normalize_skill

router = APIRouter(prefix="/resumes", tags=["Resumes"])


def _to_resume_response(resume: Resume) -> ResumeResponse:
    ext = None
    if resume.extraction:
        ext = ResumeExtractionData(
            personal_info=resume.extraction.personal_info,
            summary=resume.extraction.summary,
            education=resume.extraction.education,
            experience=resume.extraction.experience,
            projects=resume.extraction.projects,
            skills=resume.extraction.skills,
            certifications=resume.extraction.certifications,
            extraction_method=resume.extraction.extraction_method,
            user_edited=resume.extraction.user_edited,
            updated_at=resume.extraction.updated_at,
        )
    ats = ATSAnalysisSchema(**resume.ats_analysis) if resume.ats_analysis else None
    return ResumeResponse(
        id=resume.id,
        filename=resume.filename,
        file_type=resume.file_type,
        file_size_bytes=resume.file_size_bytes,
        extraction_status=resume.extraction_status,
        extraction_warnings=resume.extraction_warnings,
        is_primary=resume.is_primary,
        raw_text=resume.raw_text,
        extraction=ext,
        ats_analysis=ats,
        created_at=resume.created_at,
        updated_at=resume.updated_at,
    )


@router.post("/upload", response_model=ResumeResponse, status_code=status.HTTP_201_CREATED)
async def upload_resume(
    file: UploadFile = File(...),
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    orig_name, stored_name, file_type, size_bytes, file_hash, dest_path = (
        await validate_and_store_resume(file, current_user.id)
    )

    raw_text, extraction_status, warnings = extract_text_from_document(dest_path, file_type)
    extracted_data, method = extract_resume_structured(
        raw_text,
        user_preferred_provider=current_user.preferred_ai_provider,
        user_preferred_model=current_user.preferred_ai_model,
    )
    ats_result = analyze_resume_ats(raw_text, extracted_data, warnings)

    existing_count = db.query(Resume).filter(Resume.user_id == current_user.id).count()
    resume = Resume(
        user_id=current_user.id,
        filename=orig_name,
        stored_filename=stored_name,
        file_type=file_type,
        file_size_bytes=size_bytes,
        file_hash=file_hash,
        raw_text=raw_text,
        extraction_status=extraction_status,
        extraction_warnings=warnings,
        ats_analysis=ats_result.model_dump(),
        is_primary=(existing_count == 0),
    )
    db.add(resume)
    db.flush()

    extraction_row = ResumeExtraction(
        resume_id=resume.id,
        user_id=current_user.id,
        personal_info=extracted_data.personal_info.model_dump(),
        summary=extracted_data.summary,
        education=[e.model_dump() for e in extracted_data.education],
        experience=[e.model_dump() for e in extracted_data.experience],
        projects=[p.model_dump() for p in extracted_data.projects],
        skills=extracted_data.skills,
        certifications=extracted_data.certifications,
        extraction_method=method,
        user_edited=False,
    )
    db.add(extraction_row)

    if extracted_data.skills:
        sync_user_skills_from_resume(db, current_user.id, extracted_data.skills)

    log_activity(
        db,
        current_user.id,
        "resume_uploaded",
        f"Uploaded and analyzed resume '{orig_name}' ({extraction_status}).",
        "resume",
        resume.id,
    )
    db.commit()
    db.refresh(resume)
    return _to_resume_response(resume)


@router.get("", response_model=List[ResumeListItem])
def list_resumes(
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    resumes = (
        db.query(Resume)
        .filter(Resume.user_id == current_user.id)
        .order_by(Resume.is_primary.desc(), Resume.created_at.desc())
        .all()
    )
    items: List[ResumeListItem] = []
    for r in resumes:
        skill_count = len(r.extraction.skills) if r.extraction else 0
        ats_score = r.ats_analysis.get("estimated_ats_score") if r.ats_analysis else None
        items.append(
            ResumeListItem(
                id=r.id,
                filename=r.filename,
                file_type=r.file_type,
                file_size_bytes=r.file_size_bytes,
                extraction_status=r.extraction_status,
                is_primary=r.is_primary,
                skill_count=skill_count,
                estimated_ats_score=ats_score,
                created_at=r.created_at,
                updated_at=r.updated_at,
            )
        )
    return items


@router.get("/{resume_id}", response_model=ResumeResponse)
def get_resume(
    resume_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    resume = (
        db.query(Resume)
        .filter(Resume.id == resume_id, Resume.user_id == current_user.id)
        .first()
    )
    if not resume:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")
    return _to_resume_response(resume)


@router.put("/{resume_id}/extraction", response_model=ResumeResponse)
def update_resume_extraction(
    resume_id: str,
    payload: ResumeExtractionUpdateRequest,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    resume = (
        db.query(Resume)
        .filter(Resume.id == resume_id, Resume.user_id == current_user.id)
        .first()
    )
    if not resume or not resume.extraction:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")

    normalized_skills = list(
        dict.fromkeys(normalize_skill(s) for s in payload.skills if s.strip())
    )
    ext = resume.extraction
    ext.personal_info = payload.personal_info.model_dump()
    ext.summary = payload.summary
    ext.education = [e.model_dump() for e in payload.education]
    ext.experience = [e.model_dump() for e in payload.experience]
    ext.projects = [p.model_dump() for p in payload.projects]
    ext.skills = normalized_skills
    ext.certifications = [c.strip() for c in payload.certifications if c.strip()]
    ext.user_edited = True

    updated_data = ResumeExtractionData(
        personal_info=payload.personal_info,
        summary=payload.summary,
        education=payload.education,
        experience=payload.experience,
        projects=payload.projects,
        skills=normalized_skills,
        certifications=ext.certifications,
        extraction_method=ext.extraction_method,
        user_edited=True,
    )
    resume.ats_analysis = analyze_resume_ats(
        resume.raw_text, updated_data, resume.extraction_warnings
    ).model_dump()

    sync_user_skills_from_resume(db, current_user.id, normalized_skills)
    log_activity(
        db,
        current_user.id,
        "resume_updated",
        f"Reviewed and saved extracted profile for '{resume.filename}'.",
        "resume",
        resume.id,
    )
    db.commit()
    db.refresh(resume)
    return _to_resume_response(resume)


@router.post("/{resume_id}/primary", response_model=ResumeResponse)
def set_primary_resume(
    resume_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    target = (
        db.query(Resume)
        .filter(Resume.id == resume_id, Resume.user_id == current_user.id)
        .first()
    )
    if not target:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")

    db.query(Resume).filter(Resume.user_id == current_user.id).update({"is_primary": False})
    target.is_primary = True
    log_activity(
        db,
        current_user.id,
        "resume_primary_set",
        f"Set '{target.filename}' as primary active resume.",
        "resume",
        target.id,
    )
    db.commit()
    db.refresh(target)
    return _to_resume_response(target)


@router.delete("/{resume_id}", status_code=status.HTTP_200_OK)
def delete_resume(
    resume_id: str,
    current_user: User = Depends(get_current_user),
    db: Session = Depends(get_db),
):
    resume = (
        db.query(Resume)
        .filter(Resume.id == resume_id, Resume.user_id == current_user.id)
        .first()
    )
    if not resume:
        raise HTTPException(status_code=status.HTTP_404_NOT_FOUND, detail="Resume not found.")

    settings = get_settings()
    file_path: Path = settings.resumes_dir / current_user.id / resume.stored_filename
    if file_path.exists():
        file_path.unlink(missing_ok=True)

    was_primary = resume.is_primary
    filename = resume.filename
    db.delete(resume)
    db.flush()

    if was_primary:
        next_resume = (
            db.query(Resume)
            .filter(Resume.user_id == current_user.id)
            .order_by(Resume.created_at.desc())
            .first()
        )
        if next_resume:
            next_resume.is_primary = True

    log_activity(
        db,
        current_user.id,
        "resume_deleted",
        f"Deleted resume '{filename}'.",
        "resume",
        resume_id,
    )
    db.commit()
    return {"message": f"Resume '{filename}' deleted."}
