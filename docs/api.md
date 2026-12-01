# NEXUS AI API Reference

Base URL: `/api/v1` (Interactive OpenAPI docs available at `/docs` when backend is running).

## Authentication (`/auth`)
- `POST /auth/register` — Create user account and return Bearer JWT.
- `POST /auth/login` — Authenticate email/password and return Bearer JWT.
- `POST /auth/logout` — Revoke current JWT `jti` server-side.
- `GET /auth/me` — Retrieve authenticated user profile.

## Dashboard (`/dashboard`)
- `GET /dashboard/summary?search=` — Real-time career readiness, ATS summary, skill category counts, match history, application status breakdown, and recommendations.

## Resumes (`/resumes`)
- `POST /resumes/upload` — Upload `.pdf` or `.docx` (`multipart/form-data`), extract text & structured fields, compute ATS heuristics.
- `GET /resumes` — List user's uploaded resumes.
- `GET /resumes/{resume_id}` — Fetch full extracted JSON, raw text, and ATS analysis.
- `PUT /resumes/{resume_id}/extraction` — Save user-reviewed/edited extraction and recalculate ATS metrics.
- `POST /resumes/{resume_id}/primary` — Set primary active resume.
- `DELETE /resumes/{resume_id}` — Delete resume record and private file.

## Jobs (`/jobs`)
- `POST /jobs` — Parse and save a job description.
- `GET /jobs?search=` — List saved jobs.
- `GET /jobs/{job_id}` — Retrieve job details.
- `PATCH /jobs/{job_id}` — Edit extracted requirements/skills.
- `DELETE /jobs/{job_id}` — Delete saved job.
- `POST /jobs/compare` — Compare 2–4 saved jobs side-by-side against an optional resume.

## Matches (`/matches`)
- `POST /matches` — Run explainable match analysis (`resume_id`, `job_id`).
- `GET /matches` — List match history.
- `GET /matches/{match_id}` — Inspect match details.
- `DELETE /matches/{match_id}` — Delete match analysis.

## AI Career Mentor (`/mentor`)
- `POST /mentor/recommendations` — Generate guidance (`bullet_improvement`, `skill_roadmap`, `interview_prep`, `project_idea`, `general_guidance`).
- `GET /mentor/recommendations` — List saved mentor sessions.
- `POST /mentor/practice-answer` — Evaluate a candidate's draft interview answer.
- `DELETE /mentor/recommendations/{rec_id}` — Delete saved recommendation.

## Career Applications (`/applications`)
- `POST /applications` — Create application entry.
- `GET /applications?status=&search=` — List and filter applications.
- `GET /applications/analytics` — Pipeline status counts, response rate, interview rate, upcoming interviews.
- `PATCH /applications/{app_id}` — Update status, interview date, or notes.
- `DELETE /applications/{app_id}` — Remove application.

## Reports (`/reports`)
- `POST /reports` — Compile and persist a PDF report (`resume_analysis`, `job_match`, `skill_gap`, `career_recommendations`).
- `GET /reports` — List generated reports.
- `GET /reports/{report_id}/download` — Stream private PDF file (`application/pdf`).
- `DELETE /reports/{report_id}` — Delete report metadata and file.

## Account & Privacy (`/account`)
- `GET /account/ai-config` — View active runtime AI mode and user preferences.
- `PATCH /account/ai-config` — Update preferred provider/model or force deterministic fallback.
- `PATCH /account/profile` — Update user profile fields.
- `GET /account/export` — Download full JSON export of all user records.
- `DELETE /account` — Permanently purge user account, database rows, and uploaded/generated files.
