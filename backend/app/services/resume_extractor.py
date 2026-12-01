"""Module 3: Resume intelligence extraction (AI + deterministic parser fallback)."""

import re
from typing import Dict, List, Optional, Tuple

from sqlalchemy.orm import Session

from app.models.models import Skill
from app.schemas.schemas import (
    EducationItemSchema,
    ExperienceItemSchema,
    PersonalInfoSchema,
    ProjectItemSchema,
    ResumeExtractionData,
)
from app.services.ai_provider import ai_client
from app.services.skill_taxonomy import extract_skills_from_text, normalize_skill, skill_category

SECTION_HEADERS = {
    "summary": {"summary", "professional summary", "profile", "objective", "about me"},
    "experience": {
        "experience",
        "work experience",
        "professional experience",
        "employment",
        "employment history",
        "career history",
    },
    "education": {"education", "academic background", "academics"},
    "projects": {"projects", "key projects", "personal projects", "selected projects"},
    "skills": {"skills", "technical skills", "core competencies", "technologies", "tech stack"},
    "certifications": {"certifications", "licenses", "certificates", "certifications & awards"},
}


def _detect_section(line: str) -> Optional[str]:
    cleaned = re.sub(r"[:\-–—_|\s]+$", "", line.strip()).lower()
    if len(cleaned) > 45 or len(cleaned.split()) > 5:
        return None
    for section, names in SECTION_HEADERS.items():
        if cleaned in names:
            return section
    return None


def _split_sections(raw_text: str) -> Dict[str, List[str]]:
    sections: Dict[str, List[str]] = {"header": []}
    current = "header"
    for line in raw_text.splitlines():
        stripped = line.strip()
        if not stripped:
            continue
        sec = _detect_section(stripped)
        if sec:
            current = sec
            sections.setdefault(current, [])
        else:
            sections.setdefault(current, []).append(stripped)
    return sections


def _extract_personal_info(raw_text: str, header_lines: List[str]) -> PersonalInfoSchema:
    email_match = re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", raw_text)
    phone_match = re.search(
        r"(?:\+?\d{1,3}[\s.-]?)?(?:\(?\d{3}\)?[\s.-]?)\d{3}[\s.-]?\d{4}", raw_text
    )
    linkedin_match = re.search(r"(?:https?://)?(?:www\.)?linkedin\.com/in/[A-Za-z0-9_-]+", raw_text, re.I)
    github_match = re.search(r"(?:https?://)?(?:www\.)?github\.com/[A-Za-z0-9_-]+", raw_text, re.I)

    full_name: Optional[str] = None
    location: Optional[str] = None
    for line in header_lines[:5]:
        if "@" in line or "http" in line.lower() or "linkedin" in line.lower() or "github" in line.lower():
            continue
        if re.search(r"\d{3}.*\d{4}", line):
            continue
        words = [w for w in re.split(r"\s+", line) if w]
        if 2 <= len(words) <= 4 and all(re.match(r"^[A-Za-z.\-']+$", w) for w in words):
            full_name = " ".join(words)
            break

    loc_match = re.search(
        r"\b([A-Z][a-zA-Z\s]{2,25},\s*(?:[A-Z]{2}|India|UK|Canada|Germany|Remote|USA))\b",
        "\n".join(header_lines[:6]),
    )
    if loc_match:
        location = loc_match.group(1).strip()

    return PersonalInfoSchema(
        full_name=full_name,
        email=email_match.group(0) if email_match else None,
        phone=phone_match.group(0).strip() if phone_match else None,
        location=location,
        linkedin=linkedin_match.group(0) if linkedin_match else None,
        github=github_match.group(0) if github_match else None,
    )


def _extract_education(lines: List[str]) -> List[EducationItemSchema]:
    if not lines:
        return []
    items: List[EducationItemSchema] = []
    date_pattern = re.compile(r"((?:19|20)\d{2})\s*(?:[-–—to]+\s*((?:19|20)\d{2}|Present|Current))?", re.I)
    degree_pattern = re.compile(
        r"\b(B\.?S\.?|B\.?Tech|B\.?E\.?|B\.?A\.?|M\.?S\.?|M\.?Tech|M\.?B\.?A\.?|Ph\.?D\.?|Bachelor|Master|Associate|Diploma)\b",
        re.I,
    )
    i = 0
    while i < len(lines):
        line = lines[i]
        date_m = date_pattern.search(line)
        deg_m = degree_pattern.search(line)
        if deg_m or "university" in line.lower() or "college" in line.lower() or "institute" in line.lower():
            institution = line
            degree = ""
            if deg_m and i + 1 < len(lines) and (
                "university" in lines[i + 1].lower() or "college" in lines[i + 1].lower()
            ):
                degree = line
                institution = lines[i + 1]
                i += 1
            elif "|" in line or " - " in line:
                parts = re.split(r"\s*[|\-–]\s*", line, maxsplit=1)
                if deg_m:
                    degree = parts[0].strip()
                    institution = parts[1].strip() if len(parts) > 1 else ""
                else:
                    institution = parts[0].strip()
                    degree = parts[1].strip() if len(parts) > 1 else ""
            else:
                degree = line if deg_m else ""
            gpa_m = re.search(r"(?:GPA|CGPA)[:\s]*(\d\.\d+(?:/\d+\.?\d*)?)", line, re.I)
            items.append(
                EducationItemSchema(
                    institution=institution[:180],
                    degree=degree[:180],
                    start_date=date_m.group(1) if date_m else None,
                    end_date=date_m.group(2) if date_m and date_m.group(2) else None,
                    gpa=gpa_m.group(1) if gpa_m else None,
                )
            )
        i += 1
    return items[:6]


def _extract_experience(lines: List[str]) -> List[ExperienceItemSchema]:
    if not lines:
        return []
    entries: List[ExperienceItemSchema] = []
    date_range_re = re.compile(
        r"((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+\d{4}|\d{4})\s*[-–—to]+\s*((?:Jan|Feb|Mar|Apr|May|Jun|Jul|Aug|Sep|Oct|Nov|Dec)[a-z]*\.?\s+\d{4}|\d{4}|Present|Current)",
        re.I,
    )
    current: Optional[ExperienceItemSchema] = None

    for line in lines:
        is_bullet = line.startswith(("•", "-", "*", "–", "▪"))
        date_m = date_range_re.search(line)
        if not is_bullet and (date_m or "|" in line or " at " in line.lower() or " — " in line):
            if current:
                entries.append(current)
            cleaned = re.sub(date_range_re, "", line).strip(" |,-–—")
            parts = re.split(r"\s*(?:\||@|\bat\b|—|–)\s*", cleaned, maxsplit=1)
            role = parts[0].strip() if parts else cleaned
            company = parts[1].strip() if len(parts) > 1 else ""
            current = ExperienceItemSchema(
                role=role[:150],
                company=company[:150],
                start_date=date_m.group(1) if date_m else None,
                end_date=date_m.group(2) if date_m else None,
                bullets=[],
            )
        else:
            bullet_text = line.lstrip("•-*–▪ ").strip()
            if current is None:
                current = ExperienceItemSchema(role="Experience Entry", company="", bullets=[])
            if bullet_text:
                current.bullets.append(bullet_text[:500])

    if current:
        entries.append(current)
    return entries[:12]


def _extract_projects(lines: List[str]) -> List[ProjectItemSchema]:
    if not lines:
        return []
    projects: List[ProjectItemSchema] = []
    current: Optional[ProjectItemSchema] = None
    for line in lines:
        is_bullet = line.startswith(("•", "-", "*", "–", "▪"))
        if not is_bullet and len(line) < 120:
            if current:
                projects.append(current)
            parts = re.split(r"\s*[|\-–:]\s*", line, maxsplit=1)
            name = parts[0].strip()
            desc = parts[1].strip() if len(parts) > 1 else None
            techs = extract_skills_from_text(line)
            current = ProjectItemSchema(
                name=name[:150],
                description=desc[:300] if desc else None,
                technologies=techs,
                bullets=[],
            )
        else:
            bullet_text = line.lstrip("•-*–▪ ").strip()
            if current is None:
                current = ProjectItemSchema(name="Project", technologies=[], bullets=[])
            if bullet_text:
                current.bullets.append(bullet_text[:500])
                for sk in extract_skills_from_text(bullet_text):
                    if sk not in current.technologies:
                        current.technologies.append(sk)
    if current:
        projects.append(current)
    return projects[:10]


def deterministic_extract_resume(raw_text: str) -> ResumeExtractionData:
    """Parse resume text deterministically without fabricating any missing information."""
    sections = _split_sections(raw_text)
    personal_info = _extract_personal_info(raw_text, sections.get("header", []))
    summary_lines = sections.get("summary", [])
    summary = " ".join(summary_lines)[:1500] if summary_lines else None
    education = _extract_education(sections.get("education", []))
    experience = _extract_experience(sections.get("experience", []))
    projects = _extract_projects(sections.get("projects", []))

    skills = extract_skills_from_text(raw_text)
    # Also parse explicit comma/pipe-separated tokens in the Skills section
    for line in sections.get("skills", []):
        cleaned = re.sub(r"^[A-Za-z\s/&]+:\s*", "", line)
        for token in re.split(r"[,|•/]+", cleaned):
            tok = token.strip()
            if 2 <= len(tok) <= 35:
                norm = normalize_skill(tok)
                if norm and norm not in skills and len(tok.split()) <= 3:
                    skills.append(norm)

    certifications = [
        line.lstrip("•-*–▪ ").strip()[:180]
        for line in sections.get("certifications", [])
        if line.strip()
    ][:12]

    return ResumeExtractionData(
        personal_info=personal_info,
        summary=summary,
        education=education,
        experience=experience,
        projects=projects,
        skills=skills[:50],
        certifications=certifications,
        extraction_method="deterministic",
        user_edited=False,
    )


def extract_resume_structured(
    raw_text: str,
    user_preferred_provider: str = "system",
    user_preferred_model: Optional[str] = None,
) -> Tuple[ResumeExtractionData, str]:
    """Extract structured resume profile using AI when enabled, else deterministic parser."""
    if not raw_text.strip():
        return ResumeExtractionData(extraction_method="deterministic"), "deterministic"

    ai_result = ai_client.generate_structured(
        system_prompt=(
            "You are a strict resume parser. Extract ONLY facts explicitly stated in the resume text. "
            "NEVER invent experience, skills, dates, degrees, or metrics. Return valid JSON matching ResumeExtractionData."
        ),
        user_prompt=f"Parse this resume text into JSON:\n\n{raw_text[:18000]}",
        schema_cls=ResumeExtractionData,
        user_preferred_provider=user_preferred_provider,
        user_preferred_model=user_preferred_model,
    )
    if ai_result is not None:
        ai_result.extraction_method = "ai"
        ai_result.skills = list(dict.fromkeys(normalize_skill(s) for s in ai_result.skills if s.strip()))
        return ai_result, "ai"

    return deterministic_extract_resume(raw_text), "deterministic"


def sync_user_skills_from_resume(db: Session, user_id: str, skills: List[str]) -> None:
    """Upsert normalized resume skills into the user's Skill inventory."""
    existing = {
        s.normalized_name: s
        for s in db.query(Skill).filter(Skill.user_id == user_id).all()
    }
    for skill_name in skills:
        canonical = normalize_skill(skill_name)
        if not canonical:
            continue
        norm_key = canonical.lower()
        if norm_key not in existing:
            new_skill = Skill(
                user_id=user_id,
                name=canonical[:100],
                normalized_name=norm_key[:100],
                category=skill_category(canonical),
                proficiency="Demonstrated",
                source="resume",
            )
            db.add(new_skill)
            existing[norm_key] = new_skill
