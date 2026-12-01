"""Module 5: Explainable Career Match Intelligence Engine."""

import re
from typing import Dict, List, Set

from app.schemas.schemas import (
    EvidenceItemSchema,
    MatchBreakdownSchema,
    PartialMatchSchema,
    ResumeExtractionData,
)
from app.services.skill_taxonomy import STOP_WORDS, find_related_skill, normalize_skill

MATCH_DISCLAIMER = (
    "This compatibility estimate measures keyword, skill, and qualification alignment between your "
    "resume and the saved job description. It is an analytical decision-support aid and never "
    "guarantees hiring outcomes or interview selection."
)


def _estimate_resume_years(extraction: ResumeExtractionData, raw_text: str) -> float:
    """Estimate years of experience from extracted roles or explicit phrasing."""
    explicit = re.findall(r"(\d+(?:\.\d+)?)\+?\s*years?\s+of\s+experience", raw_text, re.I)
    if explicit:
        try:
            return max(float(x) for x in explicit)
        except ValueError:
            pass

    years: List[int] = []
    for exp in extraction.experience:
        for val in (exp.start_date, exp.end_date):
            if val:
                m = re.search(r"(19|20)\d{2}", val)
                if m:
                    years.append(int(m.group(0)))
                elif "present" in val.lower() or "current" in val.lower():
                    years.append(2026)
    if len(years) >= 2:
        span = max(years) - min(years)
        return float(max(0, min(span, 35)))
    return float(len(extraction.experience)) * 1.5


def _find_evidence_snippet(skill_or_term: str, raw_text: str) -> str:
    """Locate a real line in raw_text mentioning the term (never fabricated)."""
    pattern = re.compile(re.escape(skill_or_term), re.I)
    for line in raw_text.splitlines():
        clean = line.strip()
        if clean and pattern.search(clean):
            return clean[:220]
    return f"Listed in extracted resume skills: {skill_or_term}"


def compute_explainable_match(
    raw_text: str,
    extraction: ResumeExtractionData,
    job_title: str,
    job_raw_text: str,
    required_skills: List[str],
    preferred_skills: List[str],
    qualifications: List[str],
    responsibilities: List[str],
    experience_years_min: float | None,
) -> Dict:
    """Compute a deterministic, fully explainable career match analysis."""
    resume_skills_norm: Dict[str, str] = {}
    for sk in extraction.skills:
        norm = normalize_skill(sk)
        if norm:
            resume_skills_norm[norm.lower()] = norm

    # Include skills found directly in raw_text if not yet listed
    resume_skill_set: Set[str] = set(resume_skills_norm.values())
    lower_resume = raw_text.lower()

    matched_skills: List[str] = []
    missing_skills: List[str] = []
    partial_matches: List[PartialMatchSchema] = []
    supporting_evidence: List[EvidenceItemSchema] = []

    req_norm = list(dict.fromkeys(normalize_skill(s) for s in required_skills if s.strip()))
    pref_norm = list(dict.fromkeys(normalize_skill(s) for s in preferred_skills if s.strip()))

    # 1. Technical required skills evaluation (35%)
    for req in req_norm:
        if req.lower() in resume_skills_norm or re.search(rf"(?<![a-z0-9_]){re.escape(req.lower())}(?![a-z0-9_])", lower_resume):
            matched_skills.append(req)
            supporting_evidence.append(
                EvidenceItemSchema(
                    criterion=f"Required skill: {req}",
                    evidence_snippet=_find_evidence_snippet(req, raw_text),
                )
            )
        else:
            related = find_related_skill(req, resume_skill_set)
            if related:
                partial_matches.append(
                    PartialMatchSchema(
                        required_skill=req,
                        matched_via=related,
                        reason=f"Related capability '{related}' present in your resume belongs to the same domain cluster as '{req}'.",
                    )
                )
                supporting_evidence.append(
                    EvidenceItemSchema(
                        criterion=f"Partial match for {req} via {related}",
                        evidence_snippet=_find_evidence_snippet(related, raw_text),
                    )
                )
            else:
                missing_skills.append(req)

    if req_norm:
        tech_credit = len(matched_skills) + 0.5 * len(partial_matches)
        technical_score = min(100.0, round((tech_credit / len(req_norm)) * 100.0, 1))
    else:
        technical_score = 75.0 if resume_skill_set else 35.0

    # 2. Preferred skills evaluation (10%)
    pref_matched = 0
    for pref in pref_norm:
        if pref.lower() in resume_skills_norm or pref.lower() in lower_resume:
            pref_matched += 1
            if pref not in matched_skills:
                matched_skills.append(pref)
    preferred_score = (
        round((pref_matched / len(pref_norm)) * 100.0, 1) if pref_norm else 80.0
    )

    # 3. Relevant experience evaluation (20%)
    est_years = _estimate_resume_years(extraction, raw_text)
    if experience_years_min and experience_years_min > 0:
        ratio = min(1.0, est_years / experience_years_min)
        experience_score = round(ratio * 100.0, 1)
    else:
        experience_score = 85.0 if len(extraction.experience) >= 2 else (65.0 if extraction.experience else 35.0)

    if extraction.experience:
        top_exp = extraction.experience[0]
        supporting_evidence.append(
            EvidenceItemSchema(
                criterion="Relevant experience",
                evidence_snippet=f"{top_exp.role} at {top_exp.company or 'listed employer'} ({top_exp.start_date or 'N/A'} - {top_exp.end_date or 'N/A'})",
            )
        )

    # 4. Project relevance (15%)
    project_hits = 0
    req_lower = {s.lower() for s in req_norm}
    for proj in extraction.projects:
        proj_blob = f"{proj.name} {proj.description or ''} {' '.join(proj.technologies)} {' '.join(proj.bullets)}".lower()
        if any(sk in proj_blob for sk in req_lower) or any(
            w in proj_blob for w in re.findall(r"[a-z]{4,}", job_title.lower())
        ):
            project_hits += 1
            supporting_evidence.append(
                EvidenceItemSchema(
                    criterion=f"Relevant project: {proj.name}",
                    evidence_snippet=(proj.description or (proj.bullets[0] if proj.bullets else proj.name))[:200],
                )
            )
    if extraction.projects:
        project_score = min(100.0, round(40.0 + (project_hits / max(len(extraction.projects), 1)) * 60.0, 1))
    else:
        project_score = 40.0 if len(extraction.experience) >= 2 else 20.0

    # 5. Education requirements (10%)
    missing_qualifications: List[str] = []
    edu_blob = " ".join(
        f"{e.degree} {e.field_of_study or ''} {e.institution}" for e in extraction.education
    ).lower()
    qual_matches = 0
    for qual in qualifications:
        ql = qual.lower()
        if "bachelor" in ql or "b.s" in ql or "b.tech" in ql:
            if any(k in edu_blob or k in lower_resume for k in ["bachelor", "b.s", "b.tech", "b.e", "master", "m.s", "ph.d"]):
                qual_matches += 1
            else:
                missing_qualifications.append(qual)
        elif "master" in ql or "m.s" in ql:
            if any(k in edu_blob or k in lower_resume for k in ["master", "m.s", "m.tech", "ph.d"]):
                qual_matches += 1
            else:
                missing_qualifications.append(qual)
        else:
            tokens = [t for t in re.findall(r"[a-z]{4,}", ql) if t not in STOP_WORDS]
            if tokens and sum(1 for t in tokens if t in lower_resume) >= max(1, len(tokens) // 2):
                qual_matches += 1
            else:
                missing_qualifications.append(qual)

    if qualifications:
        education_score = round((qual_matches / len(qualifications)) * 100.0, 1)
    else:
        education_score = 90.0 if extraction.education else 50.0

    if extraction.education:
        ed = extraction.education[0]
        supporting_evidence.append(
            EvidenceItemSchema(
                criterion="Education background",
                evidence_snippet=f"{ed.degree} — {ed.institution}".strip(" —"),
            )
        )

    # 6. Keyword coverage across responsibilities & job text (10%)
    job_tokens = {
        w.lower()
        for w in re.findall(r"\b[A-Za-z][A-Za-z0-9+#.-]{3,}\b", f"{job_title} {' '.join(responsibilities)} {job_raw_text}")
        if w.lower() not in STOP_WORDS
    }
    resume_tokens = set(re.findall(r"\b[A-Za-z][A-Za-z0-9+#.-]{3,}\b", lower_resume))
    if job_tokens:
        overlap = len(job_tokens & resume_tokens)
        keyword_score = min(100.0, round((overlap / min(len(job_tokens), 45)) * 100.0, 1))
    else:
        keyword_score = 50.0

    # Weighted composite score
    overall_score = round(
        0.35 * technical_score
        + 0.10 * preferred_score
        + 0.20 * experience_score
        + 0.15 * project_score
        + 0.10 * education_score
        + 0.10 * keyword_score,
        1,
    )

    recommendations: List[str] = []
    if missing_skills:
        top_missing = ", ".join(missing_skills[:5])
        recommendations.append(
            f"Close high-priority skill gaps ({top_missing}) through targeted projects or hands-on practice before applying."
        )
    if partial_matches:
        pm = partial_matches[0]
        recommendations.append(
            f"Highlight your '{pm.matched_via}' experience explicitly when framing transferable readiness for '{pm.required_skill}'."
        )
    if experience_years_min and est_years < experience_years_min:
        recommendations.append(
            f"Role lists {experience_years_min:g}+ years experience; emphasize scope, ownership, and production impact in existing projects."
        )
    if keyword_score < 60:
        recommendations.append(
            "Align section wording with authentic domain terminology from the job's responsibilities where truthful to your experience."
        )
    if not recommendations:
        recommendations.append(
            "Strong overall alignment. Focus on tailoring top bullet points to the job's core deliverables and preparing STAR examples."
        )

    limitations = [
        "Automated matching cannot verify depth of mastery, team dynamics, portfolio code quality, or soft-skill communication.",
        "Years of experience are estimated from resume date ranges and may undercount concurrent or academic project work.",
        "This tool does not guarantee interview callbacks or hiring outcomes.",
    ]

    return {
        "overall_score": overall_score,
        "breakdown": MatchBreakdownSchema(
            technical_skill_coverage=technical_score,
            preferred_skill_coverage=preferred_score,
            relevant_experience=experience_score,
            project_relevance=project_score,
            education_requirements=education_score,
            keyword_coverage=keyword_score,
        ).model_dump(),
        "matched_skills": matched_skills,
        "missing_skills": missing_skills,
        "partial_matches": [p.model_dump() for p in partial_matches],
        "missing_qualifications": missing_qualifications,
        "supporting_evidence": [e.model_dump() for e in supporting_evidence[:12]],
        "recommendations": recommendations,
        "limitations": limitations,
        "analysis_method": "deterministic",
        "disclaimer": MATCH_DISCLAIMER,
    }
