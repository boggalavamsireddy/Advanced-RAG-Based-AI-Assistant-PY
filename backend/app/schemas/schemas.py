"""Pydantic v2 request and response schemas for NEXUS AI."""

from datetime import datetime
from typing import Any, Dict, List, Literal, Optional

from pydantic import BaseModel, ConfigDict, EmailStr, Field, field_validator


# ---------------------------------------------------------------------------
# Module 1 & 10: Identity, Access, Profile & AI Configuration
# ---------------------------------------------------------------------------


class UserRegisterRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=8, max_length=128)
    full_name: str = Field(min_length=2, max_length=150)
    headline: Optional[str] = Field(default=None, max_length=200)
    target_role: Optional[str] = Field(default=None, max_length=150)
    location: Optional[str] = Field(default=None, max_length=150)

    @field_validator("password")
    @classmethod
    def password_strength(cls, value: str) -> str:
        if not any(ch.isalpha() for ch in value) or not any(ch.isdigit() for ch in value):
            raise ValueError("Password must contain at least one letter and one number.")
        return value


class UserLoginRequest(BaseModel):
    email: EmailStr
    password: str = Field(min_length=1, max_length=128)


class UserProfileResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    email: EmailStr
    full_name: str
    headline: Optional[str] = None
    target_role: Optional[str] = None
    location: Optional[str] = None
    preferred_ai_provider: str = "system"
    preferred_ai_model: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class UserProfileUpdateRequest(BaseModel):
    full_name: Optional[str] = Field(default=None, min_length=2, max_length=150)
    headline: Optional[str] = Field(default=None, max_length=200)
    target_role: Optional[str] = Field(default=None, max_length=150)
    location: Optional[str] = Field(default=None, max_length=150)


class AIConfigUpdateRequest(BaseModel):
    preferred_ai_provider: Literal["system", "deterministic", "openai", "gemini", "openai_compatible"]
    preferred_ai_model: Optional[str] = Field(default=None, max_length=100)


class AIConfigStatusResponse(BaseModel):
    active_mode: Literal["ai", "deterministic_fallback"]
    server_provider: str
    server_ai_configured: bool
    user_preferred_provider: str
    user_preferred_model: Optional[str] = None
    fallback_note: str


class TokenResponse(BaseModel):
    access_token: str
    token_type: str = "bearer"
    expires_in_seconds: int
    user: UserProfileResponse


class DeleteAccountRequest(BaseModel):
    confirm_email: EmailStr
    password: str = Field(min_length=1, max_length=128)


# ---------------------------------------------------------------------------
# Module 3 & 7: Resume Intelligence & ATS Quality
# ---------------------------------------------------------------------------


class PersonalInfoSchema(BaseModel):
    full_name: Optional[str] = None
    email: Optional[str] = None
    phone: Optional[str] = None
    location: Optional[str] = None
    linkedin: Optional[str] = None
    github: Optional[str] = None
    portfolio: Optional[str] = None


class EducationItemSchema(BaseModel):
    institution: str = ""
    degree: str = ""
    field_of_study: Optional[str] = None
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    gpa: Optional[str] = None


class ExperienceItemSchema(BaseModel):
    company: str = ""
    role: str = ""
    start_date: Optional[str] = None
    end_date: Optional[str] = None
    location: Optional[str] = None
    bullets: List[str] = Field(default_factory=list)


class ProjectItemSchema(BaseModel):
    name: str = ""
    description: Optional[str] = None
    technologies: List[str] = Field(default_factory=list)
    bullets: List[str] = Field(default_factory=list)


class ResumeExtractionData(BaseModel):
    personal_info: PersonalInfoSchema = Field(default_factory=PersonalInfoSchema)
    summary: Optional[str] = None
    education: List[EducationItemSchema] = Field(default_factory=list)
    experience: List[ExperienceItemSchema] = Field(default_factory=list)
    projects: List[ProjectItemSchema] = Field(default_factory=list)
    skills: List[str] = Field(default_factory=list)
    certifications: List[str] = Field(default_factory=list)
    extraction_method: str = "deterministic"
    user_edited: bool = False
    updated_at: Optional[datetime] = None


class ResumeExtractionUpdateRequest(BaseModel):
    personal_info: PersonalInfoSchema
    summary: Optional[str] = Field(default=None, max_length=3000)
    education: List[EducationItemSchema] = Field(default_factory=list)
    experience: List[ExperienceItemSchema] = Field(default_factory=list)
    projects: List[ProjectItemSchema] = Field(default_factory=list)
    skills: List[str] = Field(default_factory=list)
    certifications: List[str] = Field(default_factory=list)


class ATSAnalysisSchema(BaseModel):
    estimated_ats_score: float
    label: str = "Estimated ATS Readiness (Heuristic Analysis)"
    section_completeness: Dict[str, bool] = Field(default_factory=dict)
    word_count: int = 0
    avg_sentence_length: float = 0.0
    readability_band: str = "Standard"
    weak_action_verbs: List[Dict[str, str]] = Field(default_factory=list)
    repeated_terms: List[Dict[str, Any]] = Field(default_factory=list)
    clarity_issues: List[str] = Field(default_factory=list)
    formatting_warnings: List[str] = Field(default_factory=list)
    keyword_density_top: List[Dict[str, Any]] = Field(default_factory=list)
    recommendations: List[str] = Field(default_factory=list)
    disclaimer: str = (
        "This ATS score is an automated heuristic estimate of formatting, completeness, and "
        "clarity. Different employers configure Applicant Tracking Systems differently."
    )


class ResumeListItem(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    filename: str
    file_type: str
    file_size_bytes: int
    extraction_status: str
    is_primary: bool
    skill_count: int = 0
    estimated_ats_score: Optional[float] = None
    created_at: datetime
    updated_at: datetime


class ResumeResponse(BaseModel):
    id: str
    filename: str
    file_type: str
    file_size_bytes: int
    extraction_status: str
    extraction_warnings: List[str] = Field(default_factory=list)
    is_primary: bool
    raw_text: str
    extraction: Optional[ResumeExtractionData] = None
    ats_analysis: Optional[ATSAnalysisSchema] = None
    created_at: datetime
    updated_at: datetime


# ---------------------------------------------------------------------------
# Module 4: Job Intelligence Engine
# ---------------------------------------------------------------------------


class JobCreateRequest(BaseModel):
    title: str = Field(min_length=2, max_length=200)
    company: str = Field(default="Unspecified Company", min_length=1, max_length=150)
    location: Optional[str] = Field(default=None, max_length=150)
    employment_type: Optional[str] = Field(default=None, max_length=60)
    source_url: Optional[str] = Field(default=None, max_length=500)
    raw_text: str = Field(min_length=30, max_length=50000)


class JobUpdateRequest(BaseModel):
    title: Optional[str] = Field(default=None, min_length=2, max_length=200)
    company: Optional[str] = Field(default=None, min_length=1, max_length=150)
    location: Optional[str] = Field(default=None, max_length=150)
    employment_type: Optional[str] = Field(default=None, max_length=60)
    source_url: Optional[str] = Field(default=None, max_length=500)
    responsibilities: Optional[List[str]] = None
    required_skills: Optional[List[str]] = None
    preferred_skills: Optional[List[str]] = None
    qualifications: Optional[List[str]] = None
    experience_years_min: Optional[float] = Field(default=None, ge=0, le=40)
    experience_level: Optional[str] = Field(default=None, max_length=60)


class JobResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    title: str
    company: str
    location: Optional[str] = None
    employment_type: Optional[str] = None
    source_url: Optional[str] = None
    raw_text: str
    responsibilities: List[str] = Field(default_factory=list)
    required_skills: List[str] = Field(default_factory=list)
    preferred_skills: List[str] = Field(default_factory=list)
    qualifications: List[str] = Field(default_factory=list)
    experience_years_min: Optional[float] = None
    experience_level: Optional[str] = None
    extraction_method: str
    created_at: datetime
    updated_at: datetime


class JobCompareRequest(BaseModel):
    job_ids: List[str] = Field(min_length=2, max_length=4)
    resume_id: Optional[str] = None


class JobCompareItem(BaseModel):
    job: JobResponse
    shared_skills_with_resume: List[str] = Field(default_factory=list)
    missing_skills_from_resume: List[str] = Field(default_factory=list)
    estimated_fit_score: Optional[float] = None


class JobCompareResponse(BaseModel):
    jobs: List[JobCompareItem]
    common_required_skills: List[str] = Field(default_factory=list)
    unique_skills_by_job: Dict[str, List[str]] = Field(default_factory=dict)


# ---------------------------------------------------------------------------
# Module 5: Career Match Intelligence
# ---------------------------------------------------------------------------


class MatchRequest(BaseModel):
    resume_id: str
    job_id: str


class MatchBreakdownSchema(BaseModel):
    technical_skill_coverage: float
    preferred_skill_coverage: float
    relevant_experience: float
    project_relevance: float
    education_requirements: float
    keyword_coverage: float


class PartialMatchSchema(BaseModel):
    required_skill: str
    matched_via: str
    reason: str


class EvidenceItemSchema(BaseModel):
    criterion: str
    evidence_snippet: str


class MatchResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    resume_id: str
    job_id: str
    resume_filename: Optional[str] = None
    job_title: Optional[str] = None
    job_company: Optional[str] = None
    overall_score: float
    breakdown: MatchBreakdownSchema
    matched_skills: List[str] = Field(default_factory=list)
    missing_skills: List[str] = Field(default_factory=list)
    partial_matches: List[PartialMatchSchema] = Field(default_factory=list)
    missing_qualifications: List[str] = Field(default_factory=list)
    supporting_evidence: List[EvidenceItemSchema] = Field(default_factory=list)
    recommendations: List[str] = Field(default_factory=list)
    limitations: List[str] = Field(default_factory=list)
    analysis_method: str
    disclaimer: str
    created_at: datetime


# ---------------------------------------------------------------------------
# Module 6: AI Career Mentor
# ---------------------------------------------------------------------------


class MentorRequest(BaseModel):
    resume_id: Optional[str] = None
    job_id: Optional[str] = None
    category: Literal[
        "bullet_improvement",
        "skill_roadmap",
        "interview_prep",
        "project_idea",
        "general_guidance",
    ]
    focus_notes: Optional[str] = Field(default=None, max_length=1500)


class AnswerPracticeRequest(BaseModel):
    question: str = Field(min_length=5, max_length=1000)
    user_answer: str = Field(min_length=10, max_length=5000)
    job_id: Optional[str] = None
    resume_id: Optional[str] = None


class RecommendationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    resume_id: Optional[str] = None
    job_id: Optional[str] = None
    category: str
    title: str
    content: Dict[str, Any]
    generation_method: str
    created_at: datetime


# ---------------------------------------------------------------------------
# Module 8: Career Application Control
# ---------------------------------------------------------------------------

ApplicationStatus = Literal[
    "saved", "applied", "screening", "interview", "offer", "rejected", "withdrawn"
]


class ApplicationCreateRequest(BaseModel):
    company: str = Field(min_length=1, max_length=150)
    position: str = Field(min_length=2, max_length=200)
    location: Optional[str] = Field(default=None, max_length=150)
    status: ApplicationStatus = "saved"
    job_id: Optional[str] = None
    resume_id: Optional[str] = None
    applied_date: Optional[datetime] = None
    interview_date: Optional[datetime] = None
    interview_notes: Optional[str] = Field(default=None, max_length=5000)
    salary_range: Optional[str] = Field(default=None, max_length=100)
    job_url: Optional[str] = Field(default=None, max_length=500)
    notes: Optional[str] = Field(default=None, max_length=5000)


class ApplicationUpdateRequest(BaseModel):
    company: Optional[str] = Field(default=None, min_length=1, max_length=150)
    position: Optional[str] = Field(default=None, min_length=2, max_length=200)
    location: Optional[str] = Field(default=None, max_length=150)
    status: Optional[ApplicationStatus] = None
    job_id: Optional[str] = None
    resume_id: Optional[str] = None
    applied_date: Optional[datetime] = None
    interview_date: Optional[datetime] = None
    interview_notes: Optional[str] = Field(default=None, max_length=5000)
    salary_range: Optional[str] = Field(default=None, max_length=100)
    job_url: Optional[str] = Field(default=None, max_length=500)
    notes: Optional[str] = Field(default=None, max_length=5000)


class ApplicationResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    job_id: Optional[str] = None
    resume_id: Optional[str] = None
    company: str
    position: str
    location: Optional[str] = None
    status: str
    applied_date: Optional[datetime] = None
    interview_date: Optional[datetime] = None
    interview_notes: Optional[str] = None
    salary_range: Optional[str] = None
    job_url: Optional[str] = None
    notes: Optional[str] = None
    created_at: datetime
    updated_at: datetime


class ApplicationAnalyticsResponse(BaseModel):
    total_applications: int
    by_status: Dict[str, int]
    response_rate_pct: float
    interview_rate_pct: float
    upcoming_interviews: List[ApplicationResponse]


# ---------------------------------------------------------------------------
# Module 2: Command Center Dashboard
# ---------------------------------------------------------------------------


class ActivityItemSchema(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    action_type: str
    description: str
    entity_type: Optional[str] = None
    entity_id: Optional[str] = None
    created_at: datetime


class DashboardSummaryResponse(BaseModel):
    resume_count: int
    primary_resume_ats_score: Optional[float] = None
    total_skills_tracked: int
    saved_jobs_count: int
    match_analyses_count: int
    average_match_score: Optional[float] = None
    applications_count: int
    active_interviews_count: int
    career_readiness_score: float
    career_readiness_breakdown: Dict[str, float]
    skill_coverage_top: List[Dict[str, Any]]
    application_status_counts: Dict[str, int]
    recent_matches: List[MatchResponse]
    recent_activities: List[ActivityItemSchema]
    action_recommendations: List[str]


# ---------------------------------------------------------------------------
# Module 9: Report Intelligence
# ---------------------------------------------------------------------------


class ReportGenerateRequest(BaseModel):
    report_type: Literal["resume_analysis", "job_match", "skill_gap", "career_recommendations"]
    reference_id: Optional[str] = None
    title: Optional[str] = Field(default=None, max_length=200)


class ReportResponse(BaseModel):
    model_config = ConfigDict(from_attributes=True)

    id: str
    report_type: str
    title: str
    reference_id: Optional[str] = None
    file_size_bytes: int
    created_at: datetime
