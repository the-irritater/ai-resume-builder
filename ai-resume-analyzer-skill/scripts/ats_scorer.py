"""
ats_scorer.py — Weighted ATS compatibility score estimation.

Computes an approximate 0–100 ATS compatibility estimate using 8 weighted factors:
1. Keyword Match Percentage (30%)
2. Required Technical Skills Coverage (20%)
3. Section Completeness (10%)
4. Action Verb Usage (10%)
5. Role Title Alignment (10%)
6. Education Match (8%)
7. Formatting / Readability (5%)
8. Experience Relevance (7%)

IMPORTANT: This score is a transparent heuristic estimate, NOT an official score
from Workday, Taleo, Greenhouse, Lever, or any proprietary ATS platform.
"""

from datetime import datetime
import re
import sys
from pathlib import Path

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

from resume_parser import check_section_completeness  # noqa: E402
from utils import extract_years_experience, normalize_for_matching  # noqa: E402


ATS_DISCLAIMER = (
    "Heuristic Estimate Only: This ATS compatibility score is an approximate "
    "8-factor local calculation. It is NOT an official score from Workday, "
    "Taleo, Greenhouse, Lever, or any employer's proprietary ATS."
)

DEFAULT_WEIGHTS = {
    "keyword_match": 0.30,
    "required_skills": 0.20,
    "section_completeness": 0.10,
    "action_verbs": 0.10,
    "title_alignment": 0.10,
    "education_match": 0.08,
    "formatting": 0.05,
    "experience_relevance": 0.07,
}


def calculate_ats_score(
    match_results: dict,
    parsed_resume: dict,
    parsed_jd: dict,
    jd_keywords: dict,
    weights: dict | None = None,
) -> dict:
    """Calculate the 8-factor weighted ATS compatibility estimate."""
    w = _validate_weights(weights) if weights else dict(DEFAULT_WEIGHTS)

    scores = {
        "keyword_match": _score_keyword_match(match_results),
        "required_skills": _score_required_skills(match_results),
        "section_completeness": _score_section_completeness(parsed_resume),
        "action_verbs": _score_action_verbs(match_results),
        "title_alignment": _score_title_alignment(parsed_resume, parsed_jd),
        "education_match": _score_education(parsed_resume, jd_keywords),
        "formatting": _score_formatting(parsed_resume),
        "experience_relevance": _score_experience(parsed_resume, jd_keywords),
    }

    total = sum(w[key] * scores[key] for key in w if key in scores)
    total_score = round(total * 100, 1)
    grade = _get_grade(total_score)
    suggestions = _generate_suggestions(
        scores, match_results, parsed_resume, parsed_jd, jd_keywords
    )

    return {
        "total_score": total_score,
        "grade": grade,
        "is_estimate": True,
        "disclaimer": ATS_DISCLAIMER,
        "breakdown": {k: round(v * 100, 1) for k, v in scores.items()},
        "weights": w,
        "suggestions": suggestions,
    }


def _validate_weights(weights: dict) -> dict:
    """Validate and normalize custom factor weights."""
    cleaned = {k: float(weights.get(k, DEFAULT_WEIGHTS[k])) for k in DEFAULT_WEIGHTS}
    if any(v < 0 for v in cleaned.values()):
        raise ValueError("ATS factor weights cannot be negative.")
    total = sum(cleaned.values())
    if total <= 0:
        raise ValueError("Sum of ATS factor weights must be greater than zero.")
    return {k: round(v / total, 4) for k, v in cleaned.items()}


def _score_keyword_match(match_results: dict) -> float:
    """Score based on matched vs total JD skill/tool keywords (exact=1.0, partial=0.5)."""
    by_cat = match_results.get("by_category", {})
    total = sum(
        by_cat.get(cat, {}).get("total", 0)
        for cat in ("technical_skills", "soft_skills", "tools_platforms")
    )
    if total == 0:
        total = match_results.get("total_jd_keywords", 0)
    if total == 0:
        return 0.5
    exact_count = len(match_results.get("matched", []))
    partial_count = len(match_results.get("partial", []))
    return min((exact_count + partial_count * 0.5) / total, 1.0)


def _score_required_skills(match_results: dict) -> float:
    """Score based on coverage of JD technical skills."""
    tech_stats = match_results.get("by_category", {}).get("technical_skills", {})
    if tech_stats.get("total", 0) == 0:
        return 0.5
    return min(tech_stats.get("rate", 0.0), 1.0)


def _score_section_completeness(parsed_resume: dict) -> float:
    """Score presence of Summary, Experience, Education, and Skills sections."""
    completeness = check_section_completeness(parsed_resume)
    return completeness.get("score", 0.5)


def _score_action_verbs(match_results: dict) -> float:
    """Score coverage of JD action verbs in the resume."""
    verb_stats = match_results.get("by_category", {}).get("action_verbs", {})
    if verb_stats.get("total", 0) == 0:
        return 0.5
    return min(verb_stats.get("rate", 0.0), 1.0)


def _score_title_alignment(parsed_resume: dict, parsed_jd: dict) -> float:
    """Score alignment between the JD role title and resume text."""
    jd_title = normalize_for_matching(parsed_jd.get("title", ""))
    if not jd_title:
        return 0.5

    resume_text = normalize_for_matching(parsed_resume.get("cleaned", ""))
    if jd_title in resume_text:
        return 1.0

    title_words = set(jd_title.split()) - {"the", "a", "an", "and", "or", "of", "for", "in", "at"}
    if not title_words:
        return 0.5

    matches = sum(1 for w in title_words if w in resume_text)
    return matches / len(title_words)


def _score_education(parsed_resume: dict, jd_keywords: dict) -> float:
    """Score alignment with JD education mentions."""
    education_reqs = jd_keywords.get("education", [])
    if not education_reqs:
        return 0.8

    resume_text = normalize_for_matching(parsed_resume.get("cleaned", ""))
    degree_patterns = {
        "bachelor": 0.7,
        "master": 0.9,
        "phd": 1.0,
        "doctorate": 1.0,
        "b.s.": 0.7,
        "b.a.": 0.7,
        "m.s.": 0.9,
        "m.b.a.": 0.9,
        "associate": 0.5,
    }

    max_degree_score = 0.0
    for degree, score in degree_patterns.items():
        if degree in resume_text:
            max_degree_score = max(max_degree_score, score)

    if max_degree_score == 0.0:
        return 0.3

    common_fields = [
        "statistics", "mathematics", "computer science", "data science",
        "economics", "business", "finance", "engineering", "information",
        "analytics", "quantitative",
    ]
    field_match = 1.0 if any(field in resume_text for field in common_fields) else 0.0
    return (max_degree_score * 0.6) + (field_match * 0.4)


def _score_formatting(parsed_resume: dict) -> float:
    """Score basic ATS-friendly length, structure, bullet usage, and vocabulary diversity."""
    text = parsed_resume.get("cleaned", "")
    if not text:
        return 0.0

    score = 0.0
    checks = 0

    word_count = len(text.split())
    checks += 1
    if 300 <= word_count <= 3000:
        score += 1.0
    elif 150 <= word_count < 300 or 3000 < word_count <= 5000:
        score += 0.5

    sections = parsed_resume.get("section_names_found", [])
    checks += 1
    if len(sections) >= 3:
        score += 1.0
    elif len(sections) >= 2:
        score += 0.5

    checks += 1
    if re.search(r"(?:^|\n)\s*[-*]\s+", text):
        score += 1.0
    elif "\n" in text and len(text.split("\n")) > 10:
        score += 0.5

    checks += 1
    words = text.lower().split()
    if words:
        uniqueness_ratio = len(set(words)) / len(words)
        if uniqueness_ratio > 0.3:
            score += 1.0
        elif uniqueness_ratio > 0.2:
            score += 0.5

    return score / max(checks, 1)


_NON_WORK_SECTIONS = frozenset({"education", "certifications", "awards", "publications"})

_EDU_LINE_RE = re.compile(
    r"\b(?:bachelor|master|b\.?s\.?|b\.?a\.?|m\.?s\.?|m\.?b\.?a\.?|ph\.?d\.?|phd|"
    r"associate\s+degree|degree|university|college|high\s+school|diploma|gpa|coursework)\b",
    re.IGNORECASE,
)
_WORK_ROLE_RE = re.compile(
    r"\b(?:analyst|engineer|developer|manager|intern|internship|consultant|"
    r"specialist|coordinator|assistant|director|lead|architect|administrator|"
    r"researcher|scientist|officer|associate\s+(?:analyst|engineer|manager|consultant|director))\b",
    re.IGNORECASE,
)


def _get_experience_texts(parsed_resume: dict) -> tuple[str, str]:
    """
    Return (mention_text, date_range_text) scoped to work-relevant sections so
    education date ranges (e.g., 2018 - 2022 in EDUCATION) are not counted as work experience.
    """
    resume_text = parsed_resume.get("cleaned", "")
    sections = parsed_resume.get("sections", {})

    if not sections or "full" in sections:
        filtered_lines = [
            line
            for line in resume_text.splitlines()
            if not (_EDU_LINE_RE.search(line) and not _WORK_ROLE_RE.search(line))
        ]
        return resume_text, "\n".join(filtered_lines)

    mention_parts = [
        text
        for name, text in sections.items()
        if name not in _NON_WORK_SECTIONS and text
    ]
    mention_text = "\n".join(mention_parts)

    if "experience" in sections:
        date_range_text = sections["experience"]
    else:
        date_range_text = mention_text

    return mention_text, date_range_text


def _score_experience(parsed_resume: dict, jd_keywords: dict) -> float:
    """Score years-of-experience alignment between resume and JD."""
    jd_experience = jd_keywords.get("experience", [])
    if not jd_experience:
        return 0.7

    required_years = max(
        (exp.get("min_years", 0) for exp in jd_experience if isinstance(exp, dict)),
        default=0,
    )
    if required_years == 0:
        return 0.7

    mention_text, date_range_text = _get_experience_texts(parsed_resume)
    resume_exp = extract_years_experience(mention_text)
    resume_years = max(
        (exp.get("min_years", 0) for exp in resume_exp if isinstance(exp, dict)),
        default=0,
    )

    current_year = datetime.now().year
    date_ranges = re.findall(
        r"(\d{4})\s*[-–]\s*(?:(\d{4})|[Pp]resent|[Cc]urrent)",
        date_range_text,
    )
    if date_ranges:
        total_years = 0
        for start, end in date_ranges:
            start_year = int(start)
            end_year = int(end) if end else current_year
            if 1950 <= start_year <= end_year <= current_year + 1:
                effective_end = min(end_year, current_year)
                total_years += max(0, effective_end - start_year)
        resume_years = max(resume_years, total_years)

    ratio = resume_years / required_years
    if ratio >= 1.0:
        return 1.0
    if ratio >= 0.7:
        return 0.7
    if ratio >= 0.5:
        return 0.5
    return 0.3


def _get_grade(score: float) -> str:
    """Map numeric 0–100 score to a descriptive band."""
    if score >= 85:
        return "Excellent"
    if score >= 70:
        return "Good"
    if score >= 50:
        return "Fair"
    return "Poor"


def _generate_suggestions(
    scores: dict,
    match_results: dict,
    parsed_resume: dict,
    parsed_jd: dict,
    jd_keywords: dict,
) -> list[str]:
    """
    Generate honest, actionable improvement recommendations grounded in the
    candidate's real background (never advising fabrication of missing skills).
    """
    suggestions = []

    missing = match_results.get("missing", [])
    if missing:
        missing_skills = [kw for kw, cat in missing if cat == "technical_skills"]
        missing_tools = [kw for kw, cat in missing if cat == "tools_platforms"]
        missing_soft = [kw for kw, cat in missing if cat == "soft_skills"]

        if missing_skills:
            suggestions.append(
                f"Address missing technical skills ({', '.join(missing_skills[:5])}): "
                "highlight any real project or coursework experience you already have with these, "
                "or treat them as priority learning gaps before applying."
            )
        if missing_tools:
            suggestions.append(
                f"Bridge missing tools/platforms ({', '.join(missing_tools[:5])}): "
                "mention equivalent tools you have genuinely used or add hands-on projects using them."
            )
        if missing_soft:
            suggestions.append(
                f"Demonstrate JD soft skills ({', '.join(missing_soft[:3])}) "
                "through concrete, truthful examples in your experience bullets."
            )

    if scores.get("title_alignment", 1.0) < 0.7:
        jd_title = parsed_jd.get("title") or "the target role"
        suggestions.append(
            f"Align your resume headline or summary phrasing with the target role ('{jd_title}') "
            "if it accurately reflects your background."
        )

    if scores.get("action_verbs", 1.0) < 0.5:
        missing_verbs = sorted(
            set(match_results.get("jd_action_verbs", []))
            - set(match_results.get("resume_action_verbs", []))
        )
        if missing_verbs:
            suggestions.append(
                f"Strengthen bullet points with relevant JD action verbs where accurate: {', '.join(missing_verbs[:5])}"
            )

    if scores.get("section_completeness", 1.0) < 1.0:
        completeness = check_section_completeness(parsed_resume)
        missing_sections = completeness.get("missing", [])
        if missing_sections:
            suggestions.append(
                f"Add standard ATS-readable headings for missing sections: {', '.join(missing_sections)}"
            )

    resume_text = parsed_resume.get("cleaned", "")
    numbers = re.findall(r"\d+%|\$\d+|\d+[KMBkmb]?\+", resume_text)
    if len(numbers) < 3:
        suggestions.append(
            "Quantify real achievements with verified metrics (percentages, dataset sizes, counts, or time saved)."
        )

    if scores.get("education_match", 1.0) < 0.7 and jd_keywords.get("education"):
        suggestions.append(
            "Highlight relevant completed degrees, coursework, or certifications that align with the JD."
        )

    if scores.get("experience_relevance", 1.0) < 0.5:
        suggestions.append(
            "Reorder experience and project bullets so the work most relevant to this role appears first."
        )

    return suggestions
