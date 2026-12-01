"""Module 4: Job description intelligence parser (AI + deterministic fallback)."""

import re
from typing import List, Optional, Tuple

from pydantic import BaseModel, Field

from app.services.ai_provider import ai_client
from app.services.skill_taxonomy import extract_skills_from_text, normalize_skill


class ParsedJobPayload(BaseModel):
    responsibilities: List[str] = Field(default_factory=list)
    required_skills: List[str] = Field(default_factory=list)
    preferred_skills: List[str] = Field(default_factory=list)
    qualifications: List[str] = Field(default_factory=list)
    experience_years_min: Optional[float] = None
    experience_level: Optional[str] = None


def _detect_years_min(text: str) -> Optional[float]:
    matches = re.findall(r"(\d+(?:\.\d+)?)\s*\+?\s*(?:to\s*\d+\s*)?years?\s+(?:of\s+)?experience", text, re.I)
    if not matches:
        matches = re.findall(r"minimum\s+(?:of\s+)?(\d+)\s*\+?\s*years", text, re.I)
    if matches:
        try:
            vals = [float(m) for m in matches]
            return min(vals)
        except ValueError:
            return None
    return None


def _detect_experience_level(title: str, raw_text: str, years_min: Optional[float]) -> str:
    combined = f"{title} {raw_text[:800]}".lower()
    if any(k in combined for k in ["principal", "staff", "architect", "director"]):
        return "Staff / Principal"
    if any(k in combined for k in ["senior", "sr.", "lead"]):
        return "Senior"
    if any(k in combined for k in ["intern", "internship", "entry level", "junior", "new grad", "associate"]):
        return "Entry / Junior"
    if years_min is not None:
        if years_min >= 6:
            return "Senior"
        if years_min >= 2:
            return "Mid-Level"
        return "Entry / Junior"
    return "Mid-Level"


def deterministic_parse_job(title: str, raw_text: str) -> ParsedJobPayload:
    """Parse responsibilities, skills, qualifications, and experience deterministically."""
    lines = [ln.strip() for ln in raw_text.splitlines() if ln.strip()]
    section = "general"
    resp_lines: List[str] = []
    req_lines: List[str] = []
    pref_lines: List[str] = []
    qual_lines: List[str] = []

    for line in lines:
        low = line.lower().rstrip(":")
        if len(low) < 60:
            if any(h in low for h in ["responsibilit", "what you'll do", "what you will do", "your role", "duties"]):
                section = "responsibilities"
                continue
            if any(h in low for h in ["preferred", "nice to have", "bonus", "plus"]):
                section = "preferred"
                continue
            if any(h in low for h in ["requirement", "required", "must have", "qualifications", "what we look for", "minimum"]):
                section = "required"
                continue

        cleaned = line.lstrip("•-*–▪ ").strip()
        if not cleaned:
            continue
        if section == "responsibilities":
            resp_lines.append(cleaned[:300])
        elif section == "preferred":
            pref_lines.append(cleaned[:300])
            if any(k in cleaned.lower() for k in ["degree", "bachelor", "master", "certification", "years"]):
                qual_lines.append(cleaned[:300])
        elif section == "required":
            req_lines.append(cleaned[:300])
            if any(k in cleaned.lower() for k in ["degree", "bachelor", "master", "b.s.", "m.s.", "years", "experience with", "proven"]):
                qual_lines.append(cleaned[:300])
        else:
            if any(k in cleaned.lower() for k in ["bachelor", "master", "degree", "years of experience"]):
                qual_lines.append(cleaned[:300])

    # Extract skills per bucket
    req_text = "\n".join(req_lines)
    pref_text = "\n".join(pref_lines)

    required_skills = extract_skills_from_text(req_text) if req_text else extract_skills_from_text(raw_text)
    preferred_skills = [
        s for s in extract_skills_from_text(pref_text) if s not in required_skills
    ]

    # Ensure all skills from raw_text are captured if required section wasn't explicitly labeled
    if not required_skills:
        required_skills = extract_skills_from_text(raw_text)

    if not resp_lines:
        resp_lines = [
            ln.lstrip("•-*–▪ ").strip()[:300]
            for ln in lines
            if ln.startswith(("•", "-", "*"))
        ][:8]

    years_min = _detect_years_min(raw_text)
    level = _detect_experience_level(title, raw_text, years_min)

    return ParsedJobPayload(
        responsibilities=resp_lines[:12],
        required_skills=required_skills[:30],
        preferred_skills=preferred_skills[:20],
        qualifications=qual_lines[:10],
        experience_years_min=years_min,
        experience_level=level,
    )


def parse_job_description(
    title: str,
    raw_text: str,
    user_preferred_provider: str = "system",
    user_preferred_model: Optional[str] = None,
) -> Tuple[ParsedJobPayload, str]:
    """Parse a job description via AI when configured, else deterministic parser."""
    ai_result = ai_client.generate_structured(
        system_prompt=(
            "You are a precise job description analyzer. Extract ONLY items present in the job description: "
            "responsibilities, required_skills, preferred_skills, qualifications, experience_years_min, experience_level. "
            "Return valid JSON."
        ),
        user_prompt=f"Job Title: {title}\n\nJob Description:\n{raw_text[:16000]}",
        schema_cls=ParsedJobPayload,
        user_preferred_provider=user_preferred_provider,
        user_preferred_model=user_preferred_model,
    )
    if ai_result is not None:
        ai_result.required_skills = list(
            dict.fromkeys(normalize_skill(s) for s in ai_result.required_skills if s.strip())
        )
        ai_result.preferred_skills = list(
            dict.fromkeys(normalize_skill(s) for s in ai_result.preferred_skills if s.strip())
        )
        return ai_result, "ai"

    return deterministic_parse_job(title, raw_text), "deterministic"
