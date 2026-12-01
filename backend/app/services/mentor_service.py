"""Module 6: AI Career Mentor (Structured AI + Deterministic Fallback)."""

import re
from typing import Any, Dict, List, Optional, Tuple

from pydantic import BaseModel, Field

from app.schemas.schemas import ResumeExtractionData
from app.services.ai_provider import ai_client
from app.services.skill_taxonomy import WEAK_ACTION_VERBS, normalize_skill, skill_category


class MentorStructuredOutput(BaseModel):
    title: str
    summary: str
    items: List[Dict[str, Any]] = Field(default_factory=list)
    integrity_note: str = (
        "All suggestions build strictly on your recorded experience and target skills without inventing facts."
    )


class AnswerEvaluationOutput(BaseModel):
    clarity_score: int = Field(ge=0, le=100)
    structure_feedback: str
    strengths: List[str] = Field(default_factory=list)
    improvements: List[str] = Field(default_factory=list)
    follow_up_tip: str


def _improve_bullet_deterministically(bullet: str) -> Dict[str, str]:
    text = bullet.strip()
    improved = text
    reason_notes: List[str] = []

    for weak, suggestion in WEAK_ACTION_VERBS.items():
        if re.match(rf"^{re.escape(weak)}\b", text, re.I):
            strong_verb = suggestion.split(",")[0].strip()
            improved = re.sub(rf"^{re.escape(weak)}\b", strong_verb, text, count=1, flags=re.I)
            reason_notes.append(f"Replaced weak starter '{weak}' with stronger verb '{strong_verb}'.")
            break

    has_number = bool(re.search(r"\d+", improved))
    if not has_number:
        improved = f"{improved.rstrip('.')} — [add measurable outcome if verified, e.g., latency/throughput/users]."
        reason_notes.append("Added a placeholder for measurable impact without inventing unverified metrics.")

    if not reason_notes:
        reason_notes.append("Ensure bullet follows Action + Context + Measurable Result framing.")

    return {
        "original": text,
        "suggested_revision": improved,
        "rationale": " ".join(reason_notes),
    }


def generate_career_guidance(
    category: str,
    extraction: Optional[ResumeExtractionData],
    job_title: Optional[str],
    job_company: Optional[str],
    required_skills: List[str],
    missing_skills: List[str],
    focus_notes: Optional[str],
    user_preferred_provider: str = "system",
    user_preferred_model: Optional[str] = None,
) -> Tuple[str, Dict[str, Any], str]:
    """Generate personalized mentor guidance using AI if active, else deterministic logic."""
    resume_summary = ""
    user_bullets: List[str] = []
    user_skills: List[str] = []
    if extraction:
        user_skills = extraction.skills[:20]
        for exp in extraction.experience[:4]:
            user_bullets.extend(exp.bullets[:3])
        resume_summary = f"Skills: {', '.join(user_skills)}. Roles: {', '.join(e.role for e in extraction.experience[:3])}."

    ai_out = ai_client.generate_structured(
        system_prompt=(
            "You are NEXUS AI Career Mentor. Provide truthful, structured career guidance for the requested category. "
            "CRITICAL RULE: NEVER fabricate user jobs, degrees, metrics, or achievements. If metrics are missing in bullets, "
            "use bracketed placeholders like [insert verified metric]. Return JSON matching MentorStructuredOutput."
        ),
        user_prompt=(
            f"Category: {category}\n"
            f"Target Job: {job_title or 'General Career Growth'} at {job_company or 'Target Employer'}\n"
            f"Required Skills: {', '.join(required_skills)}\n"
            f"Missing Skills: {', '.join(missing_skills)}\n"
            f"User Resume Summary: {resume_summary}\n"
            f"Sample User Bullets: {user_bullets[:6]}\n"
            f"Focus Notes: {focus_notes or 'None'}"
        ),
        schema_cls=MentorStructuredOutput,
        user_preferred_provider=user_preferred_provider,
        user_preferred_model=user_preferred_model,
    )
    if ai_out is not None:
        return ai_out.title, ai_out.model_dump(), "ai"

    # Deterministic fallback engine
    role_label = job_title or "your target role"
    target_gaps = missing_skills or [
        s for s in required_skills if normalize_skill(s) not in {normalize_skill(u) for u in user_skills}
    ]

    if category == "bullet_improvement":
        rewrites = [_improve_bullet_deterministically(b) for b in user_bullets[:6]]
        if not rewrites:
            rewrites = [
                {
                    "original": "No experience bullet points found in selected resume.",
                    "suggested_revision": "Upload or add experience bullets in Resume Intelligence to receive tailored rewrites.",
                    "rationale": "NEXUS AI never fabricates experience bullets.",
                }
            ]
        payload = MentorStructuredOutput(
            title=f"Resume Bullet Strengthening — {role_label}",
            summary=(
                "Evaluated your existing resume bullets for action-verb strength and measurable impact placeholders "
                "(deterministic heuristic engine)."
            ),
            items=rewrites,
        )
        return payload.title, payload.model_dump(), "deterministic"

    if category == "skill_roadmap":
        gaps = target_gaps[:6] or ["System Design", "Testing", "CI/CD"]
        roadmap_items = []
        for idx, skill in enumerate(gaps, start=1):
            cat = skill_category(skill)
            roadmap_items.append(
                {
                    "phase": f"Week {idx * 2 - 1}–{idx * 2}",
                    "skill": skill,
                    "category": cat,
                    "goal": f"Build foundational fluency in {skill} aligned with {role_label} requirements.",
                    "milestone": f"Implement one verifiable mini-module using {skill} with automated tests and documentation.",
                }
            )
        payload = MentorStructuredOutput(
            title=f"Skill Acquisition Roadmap — {role_label}",
            summary=f"Structured learning plan prioritizing {len(roadmap_items)} identified skill gaps.",
            items=roadmap_items,
        )
        return payload.title, payload.model_dump(), "deterministic"

    if category == "interview_prep":
        questions: List[Dict[str, str]] = [
            {
                "type": "Behavioral (STAR)",
                "question": "Tell me about a technically challenging problem you solved in one of your listed projects or roles. What trade-offs did you evaluate?",
                "focus": "Situation, your individual actions, trade-offs, and verified outcome.",
            },
            {
                "type": "Collaboration",
                "question": "Describe a time you received critical code or design feedback. How did you respond and improve the outcome?",
                "focus": "Coachability, engineering standards, and communication.",
            },
        ]
        for skill in (required_skills[:3] or user_skills[:3] or ["System Design"]):
            questions.append(
                {
                    "type": f"Technical ({skill})",
                    "question": f"How have you applied {skill} in production or project work, and what pitfalls would you watch out for when scaling it for {role_label}?",
                    "focus": f"Practical architectural understanding and edge cases in {skill}.",
                }
            )
        if target_gaps:
            questions.append(
                {
                    "type": "Gap Readiness",
                    "question": f"This role expects familiarity with {target_gaps[0]}. How would your existing background help you ramp up quickly?",
                    "focus": "Honest framing of transferable skills and active learning plan.",
                }
            )
        payload = MentorStructuredOutput(
            title=f"Interview Preparation Kit — {role_label}",
            summary="Targeted technical and behavioral questions grounded in the job requirements and your background.",
            items=questions,
        )
        return payload.title, payload.model_dump(), "deterministic"

    if category == "project_idea":
        focus_skills = (target_gaps[:3] + user_skills[:2])[:4] or ["Python", "FastAPI", "React"]
        ideas = [
            {
                "project_name": f"{role_label} Portfolio Case Study ({', '.join(focus_skills[:2])})",
                "addresses_gaps": target_gaps[:3],
                "scope": f"Build an end-to-end service demonstrating {focus_skills[0]} integration, input validation, and automated tests.",
                "deliverables": [
                    "Clean repository with architecture diagram",
                    "Integration test suite covering edge cases",
                    "Benchmark/evaluation notes documenting real measured behavior",
                ],
            },
            {
                "project_name": f"Production Observability & Reliability Add-on ({focus_skills[-1]})",
                "addresses_gaps": target_gaps[1:4] or focus_skills[:2],
                "scope": "Extend an existing project with structured logging, rate limiting, and CI checks.",
                "deliverables": [
                    "Automated test pipeline",
                    "Error handling & security review checklist",
                ],
            },
        ]
        payload = MentorStructuredOutput(
            title=f"Gap-Closing Project Recommendations — {role_label}",
            summary="Practical portfolio projects designed to demonstrate missing capabilities with verifiable artifacts.",
            items=ideas,
        )
        return payload.title, payload.model_dump(), "deterministic"

    # general_guidance
    guidance_items = [
        {
            "area": "Application Positioning",
            "guidance": (
                f"Lead your resume with your strongest verified skills ({', '.join(user_skills[:5]) or 'add skills in Resume Intelligence'}) "
                f"and tailor your summary directly to {role_label}."
            ),
        },
        {
            "area": "Gap Mitigation",
            "guidance": (
                f"Prioritize hands-on proof for missing skills: {', '.join(target_gaps[:4])}."
                if target_gaps
                else "Your listed skills cover the extracted core requirements; focus on deep interview readiness and measurable project stories."
            ),
        },
        {
            "area": "Interview Narrative",
            "guidance": "Prepare 3 concise STAR stories grounded strictly in your real roles and projects.",
        },
    ]
    payload = MentorStructuredOutput(
        title=f"Personalized Career Strategy — {role_label}",
        summary="Actionable guidance synthesized from your saved profile, resume evidence, and target job.",
        items=guidance_items,
    )
    return payload.title, payload.model_dump(), "deterministic"


def evaluate_interview_answer(
    question: str,
    user_answer: str,
    required_skills: List[str],
    user_preferred_provider: str = "system",
    user_preferred_model: Optional[str] = None,
) -> Tuple[Dict[str, Any], str]:
    """Evaluate a user's practice interview answer with structured rubric feedback."""
    ai_eval = ai_client.generate_structured(
        system_prompt=(
            "You are a constructive technical interview coach. Evaluate the candidate's draft answer honestly "
            "for clarity, STAR structure, specificity, and alignment. Never invent experiences for them."
        ),
        user_prompt=f"Question: {question}\nTarget skills: {', '.join(required_skills)}\nCandidate Answer:\n{user_answer}",
        schema_cls=AnswerEvaluationOutput,
        user_preferred_provider=user_preferred_provider,
        user_preferred_model=user_preferred_model,
    )
    if ai_eval is not None:
        return ai_eval.model_dump(), "ai"

    words = user_answer.split()
    word_count = len(words)
    lower = user_answer.lower()

    has_action = any(
        k in lower for k in ["built", "designed", "implemented", "led", "analyzed", "debugged", "created", "reduced", "improved"]
    )
    has_result = any(k in lower for k in ["result", "outcome", "impact", "reduced", "increased", "%", "faster", "saved"])
    has_context = any(k in lower for k in ["when", "during", "project", "team", "problem", "challenge", "because"])
    matched_terms = [sk for sk in required_skills if sk.lower() in lower]

    score = 45
    if 60 <= word_count <= 260:
        score += 18
    elif word_count >= 30:
        score += 8
    if has_context:
        score += 12
    if has_action:
        score += 12
    if has_result:
        score += 10
    if matched_terms:
        score += min(8, len(matched_terms) * 4)
    score = max(20, min(96, score))

    strengths: List[str] = []
    improvements: List[str] = []
    if has_context:
        strengths.append("Includes clear situational context.")
    else:
        improvements.append("Open with 1–2 sentences setting the Situation/Task before diving into implementation.")
    if has_action:
        strengths.append("Uses concrete ownership/action phrasing.")
    else:
        improvements.append("Specify your direct individual actions ('I designed...', 'I implemented...').")
    if has_result:
        strengths.append("References an outcome or impact.")
    else:
        improvements.append("Close with a concrete, truthful Result (reliability, speed, user clarity, or team velocity).")
    if word_count < 45:
        improvements.append("Expand slightly (aim for 90–180 words, ~60–90 seconds spoken) with technical trade-offs.")
    elif word_count > 300:
        improvements.append("Trim to the core 90-second narrative so interviewers can follow the key decision points.")
    if matched_terms:
        strengths.append(f"Naturally integrates relevant terminology: {', '.join(matched_terms)}.")

    eval_data = AnswerEvaluationOutput(
        clarity_score=score,
        structure_feedback=(
            "Strong STAR coverage." if (has_context and has_action and has_result) else "Partial STAR structure — strengthen missing Situation/Result framing."
        ),
        strengths=strengths or ["Answer addresses the prompt directly."],
        improvements=improvements or ["Practice delivering concisely in under 90 seconds."],
        follow_up_tip="Be ready for a follow-up question on why you chose that approach over alternatives.",
    )
    return eval_data.model_dump(), "deterministic"
