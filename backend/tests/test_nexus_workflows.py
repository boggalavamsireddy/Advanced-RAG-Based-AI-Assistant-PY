"""Comprehensive integration tests for all 9 NEXUS AI user journeys and security controls."""

import io
import docx
import fitz


def _build_sample_pdf(text: str) -> bytes:
    doc = fitz.open()
    page = doc.new_page()
    page.insert_text((50, 50), text, fontsize=11)
    data = doc.tobytes()
    doc.close()
    return data


def _build_blank_pdf() -> bytes:
    doc = fitz.open()
    doc.new_page()
    data = doc.tobytes()
    doc.close()
    return data


def _build_sample_docx(lines: list[str]) -> bytes:
    d = docx.Document()
    for ln in lines:
        d.add_paragraph(ln)
    buf = io.BytesIO()
    d.save(buf)
    return buf.getvalue()


SAMPLE_RESUME_TEXT = """Jordan Taylor
jordan.taylor@example.com | (555) 123-4567 | Austin, TX | github.com/jordantaylor

SUMMARY
Backend software engineer with 4 years of experience building scalable REST APIs and data services.

EXPERIENCE
Senior Software Engineer | FinCore Systems | Jan 2022 - Present
- Engineered FastAPI and Python microservices serving 120,000+ daily requests with PostgreSQL.
- Reduced API latency by 35% through Redis caching and SQL indexing.
- Built CI/CD workflows with Docker and Pytest.

Software Developer | DataWave | Jun 2020 - Dec 2021
- Worked on React dashboards and TypeScript frontend components.

EDUCATION
B.S. in Computer Science | University of Texas | 2020

PROJECTS
CareerGraph | Python, FastAPI, SQLAlchemy, React
- Built an explainable document parsing and matching service.

SKILLS
Python, FastAPI, PostgreSQL, Redis, Docker, React, TypeScript, Pytest, Git, SQL
"""

SAMPLE_JOB_TEXT = """Senior Backend Engineer — CloudPlatform
Responsibilities:
- Design and maintain high-throughput backend services using Python and FastAPI.
- Model relational schemas in PostgreSQL and deploy containerized workloads with Docker and Kubernetes.
- Collaborate on CI/CD automation and automated testing.

Required Skills & Qualifications:
- Bachelor's degree in Computer Science or related field.
- 3+ years of experience in backend software engineering.
- Strong proficiency in Python, FastAPI, PostgreSQL, Docker, Kubernetes, and AWS.

Preferred Skills:
- Experience with Redis, Terraform, and React.
"""


def _auth_headers(token: str) -> dict[str, str]:
    return {"Authorization": f"Bearer {token}"}


def test_journey_a_register_login_dashboard_logout(test_client):
    reg = test_client.post(
        "/api/v1/auth/register",
        json={
            "email": "jordan@example.com",
            "password": "Password123",
            "full_name": "Jordan Taylor",
            "target_role": "Backend Engineer",
        },
    )
    assert reg.status_code == 201
    token = reg.json()["access_token"]

    # Login
    login = test_client.post(
        "/api/v1/auth/login",
        json={"email": "jordan@example.com", "password": "Password123"},
    )
    assert login.status_code == 200
    login_token = login.json()["access_token"]

    # Dashboard access
    dash = test_client.get("/api/v1/dashboard/summary", headers=_auth_headers(login_token))
    assert dash.status_code == 200
    assert dash.json()["resume_count"] == 0
    assert dash.json()["career_readiness_score"] == 0.0

    # Logout invalidates token server-side
    out = test_client.post("/api/v1/auth/logout", headers=_auth_headers(login_token))
    assert out.status_code == 200

    blocked = test_client.get("/api/v1/auth/me", headers=_auth_headers(login_token))
    assert blocked.status_code == 401
    assert token != login_token


def test_journeys_b_through_i_end_to_end(test_client):
    # Journey I check: verify fallback mode is active without API key
    health = test_client.get("/health")
    assert health.status_code == 200
    assert health.json()["ai_mode"] == "deterministic_fallback"

    # Register primary user A
    reg_a = test_client.post(
        "/api/v1/auth/register",
        json={
            "email": "alice@example.com",
            "password": "Password123",
            "full_name": "Alice Mercer",
            "target_role": "Senior Backend Engineer",
        },
    )
    assert reg_a.status_code == 201
    token_a = reg_a.json()["access_token"]
    headers_a = _auth_headers(token_a)

    ai_cfg = test_client.get("/api/v1/account/ai-config", headers=headers_a)
    assert ai_cfg.status_code == 200
    assert ai_cfg.json()["active_mode"] == "deterministic_fallback"

    # Journey B: Upload PDF -> Extract -> Review -> Save
    pdf_bytes = _build_sample_pdf(SAMPLE_RESUME_TEXT)
    up = test_client.post(
        "/api/v1/resumes/upload",
        headers=headers_a,
        files={"file": ("jordan_resume.pdf", pdf_bytes, "application/pdf")},
    )
    assert up.status_code == 201
    resume_data = up.json()
    resume_id = resume_data["id"]
    assert resume_data["extraction_status"] == "completed"
    assert "Python" in resume_data["extraction"]["skills"]
    assert resume_data["ats_analysis"]["estimated_ats_score"] > 0
    assert "weak_action_verbs" in resume_data["ats_analysis"]

    # Edit/save extracted resume info
    ext = resume_data["extraction"]
    ext["summary"] = "Updated verified backend engineer summary."
    ext["skills"] = list(dict.fromkeys(ext["skills"] + ["SQLAlchemy"]))
    save_ext = test_client.put(
        f"/api/v1/resumes/{resume_id}/extraction",
        headers=headers_a,
        json={
            "personal_info": ext["personal_info"],
            "summary": ext["summary"],
            "education": ext["education"],
            "experience": ext["experience"],
            "projects": ext["projects"],
            "skills": ext["skills"],
            "certifications": ext["certifications"],
        },
    )
    assert save_ext.status_code == 200
    assert save_ext.json()["extraction"]["user_edited"] is True
    assert "SQLAlchemy" in save_ext.json()["extraction"]["skills"]

    # Also test DOCX upload + scanned/blank PDF warning + spoofed PDF rejection
    docx_bytes = _build_sample_docx(SAMPLE_RESUME_TEXT.splitlines())
    up_docx = test_client.post(
        "/api/v1/resumes/upload",
        headers=headers_a,
        files={
            "file": (
                "resume.docx",
                docx_bytes,
                "application/vnd.openxmlformats-officedocument.wordprocessingml.document",
            )
        },
    )
    assert up_docx.status_code == 201
    assert up_docx.json()["file_type"] == "docx"

    blank_pdf = _build_blank_pdf()
    up_blank = test_client.post(
        "/api/v1/resumes/upload",
        headers=headers_a,
        files={"file": ("scanned.pdf", blank_pdf, "application/pdf")},
    )
    assert up_blank.status_code == 201
    assert up_blank.json()["extraction_status"] == "scanned_or_empty"

    spoofed = test_client.post(
        "/api/v1/resumes/upload",
        headers=headers_a,
        files={"file": ("evil.pdf", b"not-a-real-pdf", "application/pdf")},
    )
    assert spoofed.status_code == 400

    # Journey C: Paste job description -> Analyze -> Save -> Compare
    job1 = test_client.post(
        "/api/v1/jobs",
        headers=headers_a,
        json={
            "title": "Senior Backend Engineer",
            "company": "CloudPlatform",
            "location": "Remote",
            "raw_text": SAMPLE_JOB_TEXT,
        },
    )
    assert job1.status_code == 201
    job1_id = job1.json()["id"]
    assert "Python" in job1.json()["required_skills"]
    assert "Kubernetes" in job1.json()["required_skills"]

    job2 = test_client.post(
        "/api/v1/jobs",
        headers=headers_a,
        json={
            "title": "Full Stack Engineer",
            "company": "WebFlow Labs",
            "raw_text": "Build React and TypeScript web interfaces with Python REST APIs and PostgreSQL.",
        },
    )
    assert job2.status_code == 201
    cmp_res = test_client.post(
        "/api/v1/jobs/compare",
        headers=headers_a,
        json={"job_ids": [job1_id, job2.json()["id"]], "resume_id": resume_id},
    )
    assert cmp_res.status_code == 200
    assert len(cmp_res.json()["jobs"]) == 2

    # Journey D: Calculate match -> Display explanation
    match_res = test_client.post(
        "/api/v1/matches",
        headers=headers_a,
        json={"resume_id": resume_id, "job_id": job1_id},
    )
    assert match_res.status_code == 201
    m_body = match_res.json()
    match_id = m_body["id"]
    assert 0 <= m_body["overall_score"] <= 100
    assert "Python" in m_body["matched_skills"]
    assert "AWS" in m_body["missing_skills"]
    assert any(
        pm["required_skill"] == "Kubernetes" and pm["matched_via"] == "Docker"
        for pm in m_body["partial_matches"]
    )
    assert len(m_body["supporting_evidence"]) > 0
    assert "never guarantees" in m_body["disclaimer"].lower()

    # Journey E: Missing skills -> Mentor recommendations -> Practice answer
    rec = test_client.post(
        "/api/v1/mentor/recommendations",
        headers=headers_a,
        json={"resume_id": resume_id, "job_id": job1_id, "category": "skill_roadmap"},
    )
    assert rec.status_code == 201
    assert rec.json()["generation_method"] == "deterministic"
    assert len(rec.json()["content"]["items"]) >= 1

    bullet_rec = test_client.post(
        "/api/v1/mentor/recommendations",
        headers=headers_a,
        json={"resume_id": resume_id, "job_id": job1_id, "category": "bullet_improvement"},
    )
    assert bullet_rec.status_code == 201

    practice = test_client.post(
        "/api/v1/mentor/practice-answer",
        headers=headers_a,
        json={
            "question": "Describe a system optimization you led.",
            "user_answer": "During our Q3 traffic spike, I designed a Redis caching layer in Python and reduced API latency by 35%.",
            "job_id": job1_id,
        },
    )
    assert practice.status_code == 200
    assert practice.json()["evaluation"]["clarity_score"] >= 50

    # Journey F: Create application -> Update status -> Verify dashboard stats
    app_create = test_client.post(
        "/api/v1/applications",
        headers=headers_a,
        json={
            "company": "CloudPlatform",
            "position": "Senior Backend Engineer",
            "job_id": job1_id,
            "resume_id": resume_id,
            "status": "applied",
            "notes": "Submitted tailored resume",
        },
    )
    assert app_create.status_code == 201
    app_id = app_create.json()["id"]

    app_patch = test_client.patch(
        f"/api/v1/applications/{app_id}",
        headers=headers_a,
        json={"status": "interview"},
    )
    assert app_patch.status_code == 200
    assert app_patch.json()["status"] == "interview"

    dash = test_client.get("/api/v1/dashboard/summary", headers=headers_a)
    assert dash.status_code == 200
    dash_json = dash.json()
    assert dash_json["resume_count"] == 3
    assert dash_json["saved_jobs_count"] == 2
    assert dash_json["match_analyses_count"] == 1
    assert dash_json["applications_count"] == 1
    assert dash_json["active_interviews_count"] == 1
    assert dash_json["career_readiness_score"] > 0

    # Journey G: Generate PDF reports -> Download -> Verify PDF bytes & readable text
    for rep_type, ref_id in [
        ("resume_analysis", resume_id),
        ("job_match", match_id),
        ("skill_gap", None),
        ("career_recommendations", None),
    ]:
        rep = test_client.post(
            "/api/v1/reports",
            headers=headers_a,
            json={"report_type": rep_type, "reference_id": ref_id},
        )
        assert rep.status_code == 201
        rep_id = rep.json()["id"]

        dl = test_client.get(f"/api/v1/reports/{rep_id}/download", headers=headers_a)
        assert dl.status_code == 200
        assert dl.headers["content-type"] == "application/pdf"
        assert dl.content.startswith(b"%PDF-")
        with fitz.open(stream=dl.content, filetype="pdf") as pdf_doc:
            extracted_pdf_text = "".join(p.get_text() for p in pdf_doc)
            assert "NEXUS AI" in extracted_pdf_text

    # Journey H: Unauthorized cross-user data access must be denied
    reg_b = test_client.post(
        "/api/v1/auth/register",
        json={
            "email": "bob@example.com",
            "password": "Password123",
            "full_name": "Bob Intruder",
        },
    )
    assert reg_b.status_code == 201
    headers_b = _auth_headers(reg_b.json()["access_token"])

    assert test_client.get(f"/api/v1/resumes/{resume_id}", headers=headers_b).status_code == 404
    assert test_client.get(f"/api/v1/jobs/{job1_id}", headers=headers_b).status_code == 404
    assert test_client.get(f"/api/v1/matches/{match_id}", headers=headers_b).status_code == 404
    assert test_client.delete(f"/api/v1/applications/{app_id}", headers=headers_b).status_code == 404
    assert test_client.get("/api/v1/resumes").status_code == 401

    # Module 10: Data Export & Account Deletion
    exp_data = test_client.get("/api/v1/account/export", headers=headers_a)
    assert exp_data.status_code == 200
    assert len(exp_data.json()["resumes"]) == 3

    del_acc = test_client.request(
        "DELETE",
        "/api/v1/account",
        headers=headers_b,
        json={"confirm_email": "bob@example.com", "password": "Password123"},
    )
    assert del_acc.status_code == 200
    assert test_client.get("/api/v1/auth/me", headers=headers_b).status_code == 401
