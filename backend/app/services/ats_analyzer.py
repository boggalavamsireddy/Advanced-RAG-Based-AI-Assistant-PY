"""Module 7: Deterministic ATS & Resume Quality Heuristic Analyzer."""

from collections import Counter
import re
from typing import Any, Dict, List

from app.schemas.schemas import ATSAnalysisSchema, ResumeExtractionData
from app.services.skill_taxonomy import STOP_WORDS, WEAK_ACTION_VERBS


def analyze_resume_ats(
    raw_text: str,
    extraction: ResumeExtractionData,
    extraction_warnings: List[str] | None = None,
) -> ATSAnalysisSchema:
    """Evaluate resume quality, readability, structure, and heuristic ATS readiness."""
    warnings = list(extraction_warnings or [])
    lowered = raw_text.lower()

    section_completeness = {
        "contact_info": bool(
            extraction.personal_info.email
            or extraction.personal_info.phone
            or re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", raw_text)
        ),
        "summary": bool(extraction.summary and len(extraction.summary.strip()) > 20),
        "experience": len(extraction.experience) > 0
        or bool(re.search(r"\b(experience|employment|work history)\b", lowered)),
        "education": len(extraction.education) > 0
        or bool(re.search(r"\b(education|university|bachelor|master|b\.tech|b\.s\.|m\.s\.)\b", lowered)),
        "skills": len(extraction.skills) >= 3
        or bool(re.search(r"\b(skills|technologies|technical skills)\b", lowered)),
        "projects_or_certs": len(extraction.projects) > 0 or len(extraction.certifications) > 0,
    }

    words = re.findall(r"\b[A-Za-z][A-Za-z0-9+#.-]*\b", raw_text)
    word_count = len(words)

    sentences = [
        s.strip()
        for s in re.split(r"[.!?\n]+", raw_text)
        if len(s.strip().split()) >= 3
    ]
    avg_sentence_length = round(
        sum(len(s.split()) for s in sentences) / max(len(sentences), 1), 1
    )

    if word_count < 120:
        readability_band = "Too Brief"
        warnings.append("Resume text is very brief (< 120 words), which may omit key context.")
    elif word_count > 1200:
        readability_band = "Dense / Long"
        warnings.append("Resume exceeds 1,200 words. Consider tightening bullets for 1–2 page scannability.")
    elif avg_sentence_length > 26:
        readability_band = "Verbose"
    else:
        readability_band = "Concise & Scannable"

    # Weak action verbs check
    weak_verbs_found: List[Dict[str, str]] = []
    for phrase, suggestion in WEAK_ACTION_VERBS.items():
        if re.search(rf"\b{re.escape(phrase)}\b", lowered):
            weak_verbs_found.append({"phrase": phrase, "suggestion": suggestion})

    # Repeated terms (length >= 4, not stop words, frequency >= 5)
    normalized_tokens = [
        w.lower() for w in words if len(w) >= 4 and w.lower() not in STOP_WORDS
    ]
    counts = Counter(normalized_tokens)
    repeated_terms = [
        {"term": term, "count": count}
        for term, count in counts.most_common(10)
        if count >= 5
    ]

    keyword_density_top = [
        {"term": term, "count": count} for term, count in counts.most_common(8)
    ]

    # Clarity checks
    clarity_issues: List[str] = []
    first_person_hits = len(re.findall(r"\b(i|my|me|mine)\b", lowered))
    if first_person_hits >= 3:
        clarity_issues.append(
            f"Detected {first_person_hits} first-person pronouns ('I', 'my', 'me'). Standard resumes use implied first-person action verbs."
        )
    long_sentences = [s for s in sentences if len(s.split()) > 35]
    if long_sentences:
        clarity_issues.append(
            f"Found {len(long_sentences)} bullet(s)/sentence(s) longer than 35 words. Break dense statements into crisp single-impact bullets."
        )
    quantified_hits = len(re.findall(r"\b\d+(?:\.\d+)?%|\$\d+|\b\d+\+?\s*(?:users|requests|ms|days|months|engineers|clients)\b", lowered))
    if word_count >= 120 and quantified_hits == 0:
        clarity_issues.append(
            "No quantified metrics (%, $, latency, scale) detected. Adding verifiable numbers strengthens impact."
        )

    if not section_completeness["contact_info"]:
        warnings.append("Missing clear contact email or phone number.")
    if not section_completeness["skills"]:
        warnings.append("Fewer than 3 structured skills detected. Include a dedicated Skills section.")

    # Compute heuristic score (0-100)
    completeness_score = (sum(1 for v in section_completeness.values() if v) / 6.0) * 45.0
    length_score = 20.0 if 200 <= word_count <= 1050 else (12.0 if 120 <= word_count <= 1300 else 5.0)
    verb_penalty = min(len(weak_verbs_found) * 3.5, 15.0)
    clarity_penalty = min(len(clarity_issues) * 4.0, 12.0)
    warning_penalty = min(len(warnings) * 3.0, 12.0)
    metric_bonus = 10.0 if quantified_hits >= 2 else (5.0 if quantified_hits == 1 else 0.0)
    skill_bonus = 10.0 if len(extraction.skills) >= 6 else (5.0 if len(extraction.skills) >= 3 else 0.0)

    raw_score = completeness_score + length_score + metric_bonus + skill_bonus + 15.0 - (
        verb_penalty + clarity_penalty + warning_penalty
    )
    estimated_score = round(max(5.0, min(98.0, raw_score)), 1)

    recommendations: List[str] = []
    if not section_completeness["summary"]:
        recommendations.append("Add a concise 2–3 line professional summary tailored to your target role.")
    if weak_verbs_found:
        recommendations.append(
            f"Replace weak phrasing such as '{weak_verbs_found[0]['phrase']}' with stronger action verbs ({weak_verbs_found[0]['suggestion']})."
        )
    if quantified_hits == 0:
        recommendations.append(
            "Add measurable outcomes where genuinely applicable (e.g., latency reduced, users served, error rate lowered)."
        )
    if len(extraction.skills) < 5:
        recommendations.append("List core languages, frameworks, and tools in a clean Skills section for keyword scannability.")
    if not recommendations:
        recommendations.append("Strong baseline structure. Tailor top summary and project bullets to each target job description.")

    return ATSAnalysisSchema(
        estimated_ats_score=estimated_score,
        section_completeness=section_completeness,
        word_count=word_count,
        avg_sentence_length=avg_sentence_length,
        readability_band=readability_band,
        weak_action_verbs=weak_verbs_found,
        repeated_terms=repeated_terms,
        clarity_issues=clarity_issues,
        formatting_warnings=warnings,
        keyword_density_top=keyword_density_top,
        recommendations=recommendations,
    )
