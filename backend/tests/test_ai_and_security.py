"""Unit, module-coverage, and security tests for NEXUS AI."""

import io
import zipfile

from app.core.config import get_settings
from app.schemas.schemas import PersonalInfoSchema, ResumeExtractionData
from app.services.ai_provider import AIProviderClient
from app.services.ats_analyzer import analyze_resume_ats


def _register_and_headers(client, email: str = "tester@example.com") -> dict[str, str]:
    res = client.post(
        "/api/v1/auth/register",
        json={"email": email, "password": "Password123", "full_name": "Test User"},
    )
    assert res.status_code == 201
    return {"Authorization": f"Bearer {res.json()['access_token']}"}


def test_ai_provider_fallback_on_malformed_json(monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "openai")
    monkeypatch.setenv("AI_API_KEY", "sk-test-dummy-key-never-logged")
    get_settings.cache_clear()

    client = AIProviderClient()
    monkeypatch.setattr(client, "_call_openai_compatible", lambda **_kw: "{bad json")
    result = client.generate_structured("sys", "user", ResumeExtractionData)
    assert result is None
    get_settings.cache_clear()


def test_ai_provider_structured_success(monkeypatch):
    monkeypatch.setenv("AI_PROVIDER", "openai")
    monkeypatch.setenv("AI_API_KEY", "sk-test-dummy-key")
    get_settings.cache_clear()

    client = AIProviderClient()
    monkeypatch.setattr(
        client,
        "_call_openai_compatible",
        lambda **_kw: '{"personal_info": {"full_name": "Ada Lovelace"}, "skills": ["Python"]}',
    )
    result = client.generate_structured("sys", "user", ResumeExtractionData)
    assert result is not None
    assert result.personal_info.full_name == "Ada Lovelace"
    assert result.skills == ["Python"]
    get_settings.cache_clear()


def test_ats_detects_weak_verbs_and_missing_sections():
    raw = "I worked on a team project. I helped with backend tasks and did testing."
    ext = ResumeExtractionData(personal_info=PersonalInfoSchema(), skills=["Python"])
    ats = analyze_resume_ats(raw, ext)
    phrases = {w["phrase"] for w in ats.weak_action_verbs}
    assert "worked on" in phrases
    assert "helped with" in phrases
    assert ats.section_completeness["contact_info"] is False
    assert ats.estimated_ats_score < 60


def test_auth_duplicate_email_wrong_password_and_weak_password(test_client):
    weak = test_client.post(
        "/api/v1/auth/register",
        json={"email": "weak@example.com", "password": "onlyletters", "full_name": "Weak User"},
    )
    assert weak.status_code == 422

    _register_and_headers(test_client, "dup@example.com")
    dup = test_client.post(
        "/api/v1/auth/register",
        json={"email": "dup@example.com", "password": "Password123", "full_name": "Dup User"},
    )
    assert dup.status_code == 409

    bad_pw = test_client.post(
        "/api/v1/auth/login",
        json={"email": "dup@example.com", "password": "WrongPassword99"},
    )
    assert bad_pw.status_code == 401


def test_rate_limiter_blocks_excessive_auth_requests(test_client, monkeypatch):
    monkeypatch.setenv("RATE_LIMIT_AUTH_PER_MINUTE", "2")
    get_settings.cache_clear()

    assert (
        test_client.post(
            "/api/v1/auth/login", json={"email": "nobody@example.com", "password": "Password123"}
        ).status_code
        == 401
    )
    assert (
        test_client.post(
            "/api/v1/auth/login", json={"email": "nobody@example.com", "password": "Password123"}
        ).status_code
        == 401
    )
    third = test_client.post(
        "/api/v1/auth/login", json={"email": "nobody@example.com", "password": "Password123"}
    )
    assert third.status_code == 429
    get_settings.cache_clear()


def test_file_upload_validation_and_resume_lifecycle(test_client):
    headers = _register_and_headers(test_client, "files@example.com")

    # Unsupported extension
    bad_ext = test_client.post(
        "/api/v1/resumes/upload",
        headers=headers,
        files={"file": ("script.exe", b"MZ...", "application/octet-stream")},
    )
    assert bad_ext.status_code == 400

    # Spoofed DOCX (zip without word/document.xml)
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w") as zf:
        zf.writestr("hello.txt", "not a docx")
    bad_docx = test_client.post(
        "/api/v1/resumes/upload",
        headers=headers,
        files={"file": ("fake.docx", buf.getvalue(), "application/octet-stream")},
    )
    assert bad_docx.status_code == 400

    # Empty PDF rejected
    empty_file = test_client.post(
        "/api/v1/resumes/upload",
        headers=headers,
        files={"file": ("empty.pdf", b"", "application/pdf")},
    )
    assert empty_file.status_code == 400


def test_jobs_mentor_applications_analytics_and_account_controls(test_client):
    headers = _register_and_headers(test_client, "controls@example.com")

    # Job CRUD & invalid comparison count
    j1 = test_client.post(
        "/api/v1/jobs",
        headers=headers,
        json={
            "title": "Data Engineer",
            "company": "DataCorp",
            "raw_text": "Build ETL pipelines in Python and SQL with PostgreSQL and Docker.",
        },
    )
    assert j1.status_code == 201
    j1_id = j1.json()["id"]

    patched = test_client.patch(
        f"/api/v1/jobs/{j1_id}",
        headers=headers,
        json={"required_skills": ["Python", "SQL", "Airflow"]},
    )
    assert patched.status_code == 200
    assert "Airflow" in patched.json()["required_skills"]

    bad_cmp = test_client.post(
        "/api/v1/jobs/compare", headers=headers, json={"job_ids": [j1_id]}
    )
    assert bad_cmp.status_code == 422

    # Mentor categories
    for cat in ("interview_prep", "project_idea", "general_guidance"):
        rec = test_client.post(
            "/api/v1/mentor/recommendations",
            headers=headers,
            json={"job_id": j1_id, "category": cat},
        )
        assert rec.status_code == 201
        assert len(rec.json()["content"]["items"]) >= 1

    # Applications filtering & analytics
    test_client.post(
        "/api/v1/applications",
        headers=headers,
        json={
            "company": "Alpha",
            "position": "Backend Engineer",
            "status": "interview",
            "interview_date": "2030-05-01T10:00:00Z",
        },
    )
    test_client.post(
        "/api/v1/applications",
        headers=headers,
        json={"company": "Beta", "position": "Platform Engineer", "status": "applied"},
    )
    filtered = test_client.get("/api/v1/applications?status=interview&search=Alpha", headers=headers)
    assert filtered.status_code == 200
    assert len(filtered.json()) == 1

    analytics = test_client.get("/api/v1/applications/analytics", headers=headers)
    assert analytics.status_code == 200
    assert analytics.json()["total_applications"] == 2
    assert analytics.json()["response_rate_pct"] == 50.0
    assert analytics.json()["interview_rate_pct"] == 50.0
    assert len(analytics.json()["upcoming_interviews"]) == 1

    # Account profile & AI preferences
    prof = test_client.patch(
        "/api/v1/account/profile",
        headers=headers,
        json={"full_name": "Updated Name", "target_role": "Staff Engineer"},
    )
    assert prof.status_code == 200
    assert prof.json()["full_name"] == "Updated Name"

    ai_upd = test_client.patch(
        "/api/v1/account/ai-config",
        headers=headers,
        json={"preferred_ai_provider": "deterministic"},
    )
    assert ai_upd.status_code == 200
    assert ai_upd.json()["user_preferred_provider"] == "deterministic"

    # Delete account fails with wrong email or password
    bad_del = test_client.request(
        "DELETE",
        "/api/v1/account",
        headers=headers,
        json={"confirm_email": "wrong@example.com", "password": "Password123"},
    )
    assert bad_del.status_code == 400
