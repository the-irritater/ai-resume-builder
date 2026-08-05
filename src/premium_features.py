"""
premium_features.py — AI Resume Review: visual report card with grades per dimension.

Returns a structured dict that the UI renders as a report card.
Grades: A+, A, A-, B+, B, B-, C+, C, C-, D, F
"""

import re
import os
from typing import Optional


def generate_ai_review(
    parsed_resume: dict,
    ats_score: dict,
    match_results: dict,
    jd_keywords: dict,
) -> dict:
    """
    Returns:
        overall_grade:   str  e.g. "B+"
        overall_score:   int  0-100
        dimensions:      {name: {score, grade, feedback, tips}}
        summary:         str  one-line overall recommendation
        ready_to_apply:  bool
        strengths:       list[str]  top scoring dimensions
        improvements:    list[str]  lowest scoring dimensions
        ai_narrative:    str | None  Gemini narrative (if available)
    """
    result = _local_review(parsed_resume, ats_score, match_results, jd_keywords)

    ai_text = _try_gemini_narrative(
        resume_text=parsed_resume.get("cleaned", "")[:1500],
        overall_score=result["overall_score"],
    )
    result["ai_narrative"] = ai_text
    return result


# ---------------------------------------------------------------------------
# Local rule-based scoring
# ---------------------------------------------------------------------------

def _local_review(parsed_resume, ats_score, match_results, jd_keywords) -> dict:
    sections = parsed_resume.get("sections", {})
    cleaned = parsed_resume.get("cleaned", "")
    contact = parsed_resume.get("contact_info", {})
    matched = match_results.get("matched", [])
    missing = match_results.get("missing", [])
    ats_total = ats_score.get("total_score", 0)

    # --- 6 dimensions ---
    ats_dim = _score_dim(
        ats_total, "ATS Compatibility",
        high="Your resume passes ATS filters well. Most systems will parse it correctly.",
        mid="Your resume may be filtered out by some ATS. Add more exact keyword matches.",
        low="High ATS rejection risk. Critical keywords are missing.",
        tips=[
            "Use exact phrases from the job description",
            "Avoid tables, columns, or text boxes (ATS can't parse them)",
            "Include a dedicated Skills section with comma-separated keywords",
            "Mirror the exact job title in your Professional Summary",
        ],
    )

    read_score = _readability(cleaned, sections)
    read_dim = _score_dim(
        read_score, "Recruiter Readability",
        high="Easy to scan. A recruiter can identify key info within 6 seconds.",
        mid="Structure could be cleaner — some sections may slow the 6-second scan.",
        low="Hard to navigate quickly. Recruiters average 6 seconds per resume.",
        tips=[
            "Lead with a 2-3 line summary at the very top",
            "Use consistent date formatting throughout",
            "Ensure section headers (EXPERIENCE, EDUCATION, SKILLS) stand out clearly",
            "Limit bullets to 1-2 lines each for faster scanning",
        ],
    )

    total_jd_skills = (len(jd_keywords.get("technical_skills", []))
                       + len(jd_keywords.get("tools_platforms", [])))
    matched_skills = len([m for m in matched if m[1] in ("technical_skills", "tools_platforms")])
    skills_pct = (matched_skills / max(total_jd_skills, 1)) * 100
    skills_dim = _score_dim(
        skills_pct, "Skills Coverage",
        high="Excellent skill alignment with the job description.",
        mid="Several required skills are missing or not explicitly listed.",
        low="Major skill gaps. Add the missing technical skills to your resume.",
        tips=[
            f"Add missing skills: {', '.join(kw for kw, _ in missing[:4])}",
            "Create a Technical Skills section with comma-separated items",
            "Use both acronyms and full forms (e.g. ML / Machine Learning)",
            "List tools with version or context where relevant",
        ],
    )

    achieve_score = _achievements(cleaned)
    achieve_dim = _score_dim(
        achieve_score, "Achievement Statements",
        high="Strong quantified achievements throughout — very compelling to recruiters.",
        mid="Some impact visible, but more quantification would significantly help.",
        low="Bullets read like job descriptions, not accomplishments. Add numbers.",
        tips=[
            "Replace 'Responsible for X' with 'Achieved X by doing Y, resulting in Z'",
            "Add metrics: %, ₹/$ amounts, time saved, users impacted, team size",
            "Aim for at least 60% of bullets to contain a number or outcome",
            "Lead each bullet with a strong past-tense action verb",
        ],
    )

    verb_score = _action_verbs(cleaned)
    verb_dim = _score_dim(
        verb_score, "Action Verbs",
        high="Powerful action verbs throughout — language is compelling.",
        mid="Good verbs in places, but weak verbs dilute some sections.",
        low="Passive or weak language detected. Upgrade your verbs.",
        tips=[
            "'worked on' → Engineered  |  'helped with' → Spearheaded",
            "'responsible for' → Owned  |  'in charge of' → Directed",
            "Vary your verbs — don't repeat the same one more than twice",
            "Use present tense for current role, past tense for previous ones",
        ],
    )

    fmt_score = _formatting(cleaned, sections, contact)
    fmt_dim = _score_dim(
        fmt_score, "Formatting & Structure",
        high="Clean, professional format that renders well across all systems.",
        mid="Some inconsistencies. Review spacing and section structure.",
        low="Formatting issues that hurt ATS parsing and readability.",
        tips=[
            "Contact info must be on the very first line of the resume",
            "Use standard section names: EXPERIENCE, EDUCATION, SKILLS",
            "Keep to 1 page (<5 yrs exp) or 2 pages (5+ yrs exp)",
            "Use consistent bullet style throughout (all hyphens or all bullets)",
        ],
    )

    # Weighted overall
    weights = [
        (ats_total, 0.25),
        (read_score, 0.15),
        (skills_pct, 0.25),
        (achieve_score, 0.15),
        (verb_score, 0.10),
        (fmt_score, 0.10),
    ]
    overall = sum(s * w for s, w in weights)

    dims = {
        "ATS Compatibility": ats_dim,
        "Recruiter Readability": read_dim,
        "Skills Coverage": skills_dim,
        "Achievement Statements": achieve_dim,
        "Action Verbs": verb_dim,
        "Formatting": fmt_dim,
    }

    sorted_dims = sorted(dims.items(), key=lambda x: x[1]["score"], reverse=True)
    strengths    = [n for n, d in sorted_dims if d["score"] >= 75][:3]
    improvements = [n for n, d in sorted_dims if d["score"] < 60][:3]

    ready = overall >= 70
    summary = (
        "✅ Ready to apply. Meets most ATS and recruiter benchmarks."
        if ready else
        "⚠️ Needs work before applying. Focus on the red-flagged dimensions first."
    )

    return {
        "overall_grade": _to_grade(overall),
        "overall_score": round(overall),
        "dimensions": dims,
        "summary": summary,
        "ready_to_apply": ready,
        "strengths": strengths,
        "improvements": improvements,
        "ai_narrative": None,
    }


def _score_dim(score, name, high, mid, low, tips) -> dict:
    feedback = high if score >= 75 else mid if score >= 55 else low
    return {"score": round(score), "grade": _to_grade(score), "feedback": feedback, "tips": tips}


def _to_grade(s: float) -> str:
    for threshold, grade in [(90,"A+"),(85,"A"),(80,"A-"),(75,"B+"),
                              (70,"B"),(65,"B-"),(60,"C+"),(55,"C"),(50,"C-"),(40,"D")]:
        if s >= threshold:
            return grade
    return "F"


def _readability(text, sections) -> float:
    s = 40.0
    if sections.get("summary"):    s += 15
    if sections.get("experience"): s += 15
    if sections.get("skills"):     s += 10
    if sections.get("education"):  s += 8
    words = len(text.split())
    if 300 <= words <= 900: s += 10
    elif words < 150:        s -= 20
    elif words > 1200:       s -= 10
    return min(100, max(0, s))


def _achievements(text) -> float:
    bullets = [l for l in text.split("\n") if l.strip().startswith(("-", "*", "•"))]
    if not bullets:
        return 35.0
    quant = sum(1 for b in bullets
                if re.search(r'\d+[%$₹]?|\d+\s*(year|month|team|user|client|million|thousand|hour|week)', b, re.I))
    return min(100, 25 + (quant / len(bullets)) * 75)


def _action_verbs(text) -> float:
    strong = {"designed","developed","built","engineered","architected","led","managed",
               "directed","spearheaded","launched","achieved","increased","reduced",
               "improved","optimized","analyzed","researched","evaluated","created",
               "implemented","deployed","automated","streamlined","collaborated",
               "coordinated","facilitated","presented","authored","drove","delivered"}
    weak   = {"worked","helped","did","made","was","got","used","handled",
               "responsible","involved","participated","supported","assisted"}
    words  = set(text.lower().split())
    s = 50.0 + min(40, len(strong & words) * 4) - min(30, len(weak & words) * 6)
    return min(100, max(0, s))


def _formatting(text, sections, contact) -> float:
    s = 40.0
    if contact.get("email"):   s += 12
    if contact.get("phone"):   s += 5
    if contact.get("linkedin") or contact.get("github"): s += 5
    present = sum(1 for k in ["summary","experience","education","skills"] if sections.get(k))
    s += present * 5
    lines = [l for l in text.split("\n") if l.strip()]
    if 20 <= len(lines) <= 90: s += 8
    return min(100, max(0, s))


def _try_gemini_narrative(resume_text: str, overall_score: int) -> Optional[str]:
    api_key = os.getenv("GOOGLE_API_KEY", "")
    if not api_key:
        return None
    try:
        import google.generativeai as genai
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel("gemini-1.5-flash")
        prompt = (
            f"You are a senior career coach. Automated analysis gives this resume {overall_score}/100.\n"
            f"Resume excerpt:\n{resume_text[:700]}\n\n"
            "Write 2-3 sentences: honest, specific, encouraging. "
            "Name one concrete strength and one concrete improvement. No generic filler."
        )
        return model.generate_content(prompt).text.strip()
    except Exception:
        return None
