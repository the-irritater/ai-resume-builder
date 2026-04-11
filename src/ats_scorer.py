"""
ats_scorer.py — Weighted ATS (Applicant Tracking System) score estimation.

Computes a 0–100 ATS compatibility score using 8 weighted factors:
1. Keyword Match Percentage (30%)
2. Required Skills Coverage (20%)
3. Section Completeness (10%)
4. Action Verb Usage (10%)
5. Role Title Alignment (10%)
6. Education Match (8%)
7. Formatting/Readability (5%)
8. Experience Relevance (7%)

NOTE: This is a practical approximation, NOT a replica of any real ATS algorithm.
Real ATS systems (Taleo, Workday, Greenhouse, Lever) use proprietary logic.
"""

import re
from src.utils import normalize_for_matching


# ---------------------------------------------------------------------------
# Weight configuration
# ---------------------------------------------------------------------------

DEFAULT_WEIGHTS = {
    'keyword_match':        0.30,
    'required_skills':      0.20,
    'section_completeness': 0.10,
    'action_verbs':         0.10,
    'title_alignment':      0.10,
    'education_match':      0.08,
    'formatting':           0.05,
    'experience_relevance': 0.07,
}


def calculate_ats_score(
    match_results: dict,
    parsed_resume: dict,
    parsed_jd: dict,
    jd_keywords: dict,
    weights: dict = None,
) -> dict:
    """
    Calculate the weighted ATS compatibility score.

    Args:
        match_results: Output from skill_matcher.match_keywords().
        parsed_resume: Output from resume_parser.parse_resume().
        parsed_jd: Output from jd_parser.parse_jd().
        jd_keywords: Output from keyword_extractor.extract_keywords().
        weights: Optional custom weights (must sum to 1.0).

    Returns:
        Dictionary with:
            - total_score: float (0–100)
            - grade: str ('Excellent', 'Good', 'Fair', 'Poor')
            - breakdown: dict of factor scores (each 0–100)
            - weights: dict of weights used
            - suggestions: list of improvement suggestions
    """
    w = weights or DEFAULT_WEIGHTS

    scores = {}

    # 1. Keyword Match Percentage
    scores['keyword_match'] = _score_keyword_match(match_results)

    # 2. Required Skills Coverage
    scores['required_skills'] = _score_required_skills(match_results)

    # 3. Section Completeness
    scores['section_completeness'] = _score_section_completeness(parsed_resume)

    # 4. Action Verb Usage
    scores['action_verbs'] = _score_action_verbs(match_results)

    # 5. Role Title Alignment
    scores['title_alignment'] = _score_title_alignment(parsed_resume, parsed_jd)

    # 6. Education Match
    scores['education_match'] = _score_education(parsed_resume, jd_keywords)

    # 7. Formatting / Readability
    scores['formatting'] = _score_formatting(parsed_resume)

    # 8. Experience Relevance
    scores['experience_relevance'] = _score_experience(parsed_resume, jd_keywords)

    # Calculate weighted total
    total = sum(w[key] * scores[key] for key in w if key in scores)
    total_score = round(total * 100, 1)

    # Generate grade
    grade = _get_grade(total_score)

    # Generate improvement suggestions
    suggestions = _generate_suggestions(scores, match_results, parsed_resume, jd_keywords)

    return {
        'total_score': total_score,
        'grade': grade,
        'breakdown': {k: round(v * 100, 1) for k, v in scores.items()},
        'weights': w,
        'suggestions': suggestions,
    }


# ---------------------------------------------------------------------------
# Individual scoring functions (each returns 0.0 to 1.0)
# ---------------------------------------------------------------------------

def _score_keyword_match(match_results: dict) -> float:
    """
    Score based on percentage of JD keywords found in resume.

    Exact matches = full credit, partial/fuzzy = half credit.
    """
    total = match_results.get('total_jd_keywords', 0)
    if total == 0:
        return 0.5  # No keywords to match

    exact_count = len(match_results.get('matched', []))
    partial_count = len(match_results.get('partial', []))

    score = (exact_count + partial_count * 0.5) / total
    return min(score, 1.0)


def _score_required_skills(match_results: dict) -> float:
    """
    Score based on coverage of technical skills specifically.
    Technical skills are typically the most critical for ATS.
    """
    tech_stats = match_results.get('by_category', {}).get('technical_skills', {})
    if tech_stats.get('total', 0) == 0:
        return 0.5
    return min(tech_stats.get('rate', 0), 1.0)


def _score_section_completeness(parsed_resume: dict) -> float:
    """
    Score based on whether the resume has all expected sections.

    Expected: Summary/Objective, Experience, Education, Skills.
    """
    from src.resume_parser import check_section_completeness
    completeness = check_section_completeness(parsed_resume)
    return completeness.get('score', 0.5)


def _score_action_verbs(match_results: dict) -> float:
    """
    Score based on how many JD action verbs appear in the resume.
    """
    verb_stats = match_results.get('by_category', {}).get('action_verbs', {})
    if verb_stats.get('total', 0) == 0:
        return 0.5
    return min(verb_stats.get('rate', 0), 1.0)


def _score_title_alignment(parsed_resume: dict, parsed_jd: dict) -> float:
    """
    Score based on whether the resume title/headline matches the JD title.

    Checks for exact match, partial match, and synonym-level match.
    """
    jd_title = normalize_for_matching(parsed_jd.get('title', ''))
    if not jd_title:
        return 0.5  # Can't score without a JD title

    resume_text = normalize_for_matching(parsed_resume.get('cleaned', ''))

    # Check if JD title appears in resume
    if jd_title in resume_text:
        return 1.0

    # Check if key words from the title appear
    title_words = set(jd_title.split())
    title_words -= {'the', 'a', 'an', 'and', 'or', 'of', 'for', 'in', 'at'}

    if not title_words:
        return 0.5

    matches = sum(1 for w in title_words if w in resume_text)
    return matches / len(title_words)


def _score_education(parsed_resume: dict, jd_keywords: dict) -> float:
    """
    Score based on whether education requirements are met.

    Checks for degree level and relevant field mentions.
    """
    education_reqs = jd_keywords.get('education', [])
    if not education_reqs:
        return 0.8  # No specific education requirement — give benefit of doubt

    resume_text = normalize_for_matching(parsed_resume.get('cleaned', ''))

    # Check for common degree mentions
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

    max_degree_score = 0
    for degree, score in degree_patterns.items():
        if degree in resume_text:
            max_degree_score = max(max_degree_score, score)

    if max_degree_score == 0:
        return 0.3  # No degree found

    # Check if field matches
    field_match = 0
    common_fields = [
        'statistics', 'mathematics', 'computer science', 'data science',
        'economics', 'business', 'finance', 'engineering', 'information',
        'analytics', 'quantitative',
    ]
    for field in common_fields:
        if field in resume_text:
            field_match = 1.0
            break

    return (max_degree_score * 0.6) + (field_match * 0.4)


def _score_formatting(parsed_resume: dict) -> float:
    """
    Score based on simple formatting and readability checks.

    Checks for reasonable length, section structure, and clean formatting.
    """
    text = parsed_resume.get('cleaned', '')
    if not text:
        return 0

    score = 0
    checks = 0

    # Check 1: Reasonable length (300–3000 words)
    word_count = len(text.split())
    checks += 1
    if 300 <= word_count <= 3000:
        score += 1
    elif 150 <= word_count < 300 or 3000 < word_count <= 5000:
        score += 0.5

    # Check 2: Has multiple sections
    sections = parsed_resume.get('section_names_found', [])
    checks += 1
    if len(sections) >= 3:
        score += 1
    elif len(sections) >= 2:
        score += 0.5

    # Check 3: Uses bullet points or structured lists
    checks += 1
    bullet_pattern = r'(?:^|\n)\s*[-•*]\s+'
    if re.search(bullet_pattern, text):
        score += 1
    elif '\n' in text and len(text.split('\n')) > 10:
        score += 0.5

    # Check 4: No excessive repetition
    checks += 1
    words = text.lower().split()
    if words:
        word_set = set(words)
        uniqueness_ratio = len(word_set) / len(words)
        if uniqueness_ratio > 0.3:
            score += 1
        elif uniqueness_ratio > 0.2:
            score += 0.5

    return score / max(checks, 1)


def _score_experience(parsed_resume: dict, jd_keywords: dict) -> float:
    """
    Score based on experience relevance and years alignment.
    """
    from src.utils import extract_years_experience

    resume_text = parsed_resume.get('cleaned', '')

    # Check JD experience requirements
    jd_experience = jd_keywords.get('experience', [])
    if not jd_experience:
        return 0.7  # No specific requirement

    required_years = 0
    for exp in jd_experience:
        if isinstance(exp, dict) and 'min_years' in exp:
            required_years = max(required_years, exp['min_years'])

    # Try to find years of experience in resume
    resume_exp = extract_years_experience(resume_text)
    resume_years = 0
    for exp in resume_exp:
        if isinstance(exp, dict) and 'min_years' in exp:
            resume_years = max(resume_years, exp['min_years'])

    # Also count by date ranges
    date_ranges = re.findall(r'(\d{4})\s*[-–]\s*(?:(\d{4})|[Pp]resent|[Cc]urrent)', resume_text)
    if date_ranges:
        total_years = 0
        for start, end in date_ranges:
            end_year = int(end) if end else 2025
            total_years += end_year - int(start)
        resume_years = max(resume_years, total_years)

    if required_years == 0:
        return 0.7

    ratio = resume_years / required_years
    if ratio >= 1.0:
        return 1.0
    elif ratio >= 0.7:
        return 0.7
    elif ratio >= 0.5:
        return 0.5
    else:
        return 0.3


# ---------------------------------------------------------------------------
# Grade and suggestions
# ---------------------------------------------------------------------------

def _get_grade(score: float) -> str:
    """Map a numeric score to a letter/word grade."""
    if score >= 85:
        return 'Excellent'
    elif score >= 70:
        return 'Good'
    elif score >= 50:
        return 'Fair'
    else:
        return 'Poor'


def _generate_suggestions(
    scores: dict,
    match_results: dict,
    parsed_resume: dict,
    jd_keywords: dict,
) -> list[str]:
    """
    Generate actionable improvement suggestions based on score breakdown.

    Returns:
        List of suggestion strings, ordered by impact.
    """
    suggestions = []

    # Missing keywords
    missing = match_results.get('missing', [])
    if missing:
        missing_skills = [kw for kw, cat in missing if cat == 'technical_skills']
        missing_tools = [kw for kw, cat in missing if cat == 'tools_platforms']
        missing_soft = [kw for kw, cat in missing if cat == 'soft_skills']

        if missing_skills:
            skills_str = ', '.join(missing_skills[:5])
            suggestions.append(
                f"Add these missing technical skills to your Skills section: {skills_str}"
            )
        if missing_tools:
            tools_str = ', '.join(missing_tools[:5])
            suggestions.append(
                f"Add these tools/platforms the JD mentions: {tools_str}"
            )
        if missing_soft:
            soft_str = ', '.join(missing_soft[:3])
            suggestions.append(
                f"Incorporate these soft skills into your experience bullets: {soft_str}"
            )

    # Title alignment
    if scores.get('title_alignment', 1.0) < 0.7:
        jd_title = jd_keywords.get('title', 'the target role')
        suggestions.append(
            f"Update your resume headline/title to match the JD role title"
        )

    # Action verbs
    if scores.get('action_verbs', 1.0) < 0.5:
        missing_verbs = set(match_results.get('jd_action_verbs', [])) - \
                        set(match_results.get('resume_action_verbs', []))
        if missing_verbs:
            verbs_str = ', '.join(list(missing_verbs)[:5])
            suggestions.append(
                f"Use these action verbs from the JD in your bullet points: {verbs_str}"
            )

    # Section completeness
    if scores.get('section_completeness', 1.0) < 1.0:
        from src.resume_parser import check_section_completeness
        completeness = check_section_completeness(parsed_resume)
        missing_sections = completeness.get('missing', [])
        if missing_sections:
            sections_str = ', '.join(missing_sections)
            suggestions.append(
                f"Add these missing resume sections: {sections_str}"
            )

    # Quantification
    resume_text = parsed_resume.get('cleaned', '')
    numbers = re.findall(r'\d+%|\$\d+|\d+\+', resume_text)
    if len(numbers) < 3:
        suggestions.append(
            "Quantify your achievements — add numbers, percentages, and metrics "
            "(e.g., 'Reduced processing time by 40%', 'Analyzed 1M+ rows')"
        )

    # Education
    if scores.get('education_match', 1.0) < 0.7:
        suggestions.append(
            "Highlight relevant coursework or certifications that align with the JD requirements"
        )

    # Experience
    if scores.get('experience_relevance', 1.0) < 0.5:
        suggestions.append(
            "Emphasize experience most relevant to this role — reorder bullets by relevance"
        )

    return suggestions
