"""
cover_letter.py — Personalized cover letter generation.

Uses Gemini AI when GOOGLE_API_KEY is set, falls back to rich templates.
"""

import os
from datetime import datetime
from typing import Optional


def generate_cover_letter(
    parsed_resume: dict,
    parsed_jd: dict,
    jd_keywords: dict,
    match_results: dict,
    tone: str = "professional",
) -> dict:
    """
    Generate a personalized cover letter from resume + JD data.

    Args:
        parsed_resume: from resume_parser.parse_resume()
        parsed_jd:     from jd_parser.parse_jd()
        jd_keywords:   from keyword_extractor.extract_keywords()
        match_results: from skill_matcher.match_keywords()
        tone: "professional" | "confident" | "creative"

    Returns:
        { text, subject_line, method: "ai"|"template" }
    """
    contact = parsed_resume.get("contact_info", {})
    sections = parsed_resume.get("sections", {})

    name = contact.get("name", "Candidate")
    email = contact.get("email", "")
    phone = contact.get("phone", "")
    jd_title = parsed_jd.get("title", "the position")
    company = parsed_jd.get("company", "your organization")
    top_skills = jd_keywords.get("technical_skills", [])[:5]
    matched = [kw for kw, *_ in match_results.get("matched", [])][:6]
    summary = sections.get("summary", "")
    experience = sections.get("experience", "")

    ai_result = _try_gemini(
        name=name, jd_title=jd_title, company=company,
        top_skills=top_skills, matched_keywords=matched,
        summary=summary, experience_snippet=experience[:500], tone=tone,
    )
    if ai_result:
        return {"text": ai_result, "subject_line": f"Application for {jd_title} — {name}", "method": "ai"}

    letter = _template(
        name=name, email=email, phone=phone,
        jd_title=jd_title, company=company,
        top_skills=top_skills, matched_keywords=matched,
        summary=summary, tone=tone,
    )
    return {"text": letter, "subject_line": f"Application for {jd_title} — {name}", "method": "template"}


def _try_gemini(**kw) -> Optional[str]:
    api_key = os.getenv("GOOGLE_API_KEY", "")
    if not api_key:
        return None
    try:
        import google.generativeai as genai
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel("gemini-1.5-flash")
        skills_str = ", ".join(kw.get("top_skills", []))
        tone_word = {"professional": "formal and professional",
                     "confident": "confident and assertive",
                     "creative": "engaging and distinctive"}.get(kw.get("tone", "professional"), "formal")
        prompt = (
            f"Write a {tone_word} cover letter for a {kw['jd_title']} role at {kw['company']}.\n"
            f"Candidate: {kw['name']}\nKey Skills: {skills_str}\n"
            f"Background: {kw.get('summary','Experienced professional')}\n"
            f"Experience: {kw.get('experience_snippet','')}\n\n"
            "Requirements:\n- 3-4 paragraphs, under 350 words\n"
            "- Opening: enthusiasm for the specific role\n"
            "- Middle: 2-3 specific achievements with keywords\n"
            "- Closing: clear call to action\n"
            f"- Sign with '{kw['name']}' — no placeholders"
        )
        return model.generate_content(prompt).text
    except Exception:
        return None


def _template(name, email, phone, jd_title, company, top_skills, matched_keywords, summary, tone) -> str:
    today = datetime.now().strftime("%B %d, %Y")
    s1 = top_skills[0] if top_skills else "data analysis"
    s2 = top_skills[1] if len(top_skills) > 1 else "reporting"
    s3 = top_skills[2] if len(top_skills) > 2 else "visualization"
    matched_str = ", ".join(matched_keywords[:4]) if matched_keywords else "core requirements"
    strength = summary.split(".")[0].strip() if summary else f"Experienced {jd_title} professional"

    opener = {
        "professional": f"I am writing to express my strong interest in the {jd_title} position at {company}.",
        "confident": f"With a proven track record in {s1} and {s2}, I am confident I am the ideal candidate for the {jd_title} role at {company}.",
        "creative": f"The {jd_title} opportunity at {company} immediately caught my attention — it is exactly the kind of challenge I have been building toward.",
    }.get(tone, f"I am writing to apply for the {jd_title} position at {company}.")

    contact_line = email + (f"  |  {phone}" if phone else "")

    return f"""{today}

Hiring Manager
{company}

Dear Hiring Manager,

{opener}

{strength}. My background aligns closely with your requirements, particularly in {s1}, {s2}, and {s3}. Throughout my career I have consistently demonstrated expertise in {matched_str} — skills that are central to delivering impact in this role.

In previous roles, I have applied {s1} to solve complex problems and drive measurable business outcomes. I am skilled at communicating technical insights to non-technical stakeholders and collaborating cross-functionally to ensure data-informed decisions create real value.

What excites me about {company} is the opportunity to contribute meaningfully while continuing to grow. I would welcome the chance to discuss how my experience can help drive {company}'s goals forward.

Thank you for your time and consideration.

Sincerely,

{name}
{contact_line}
"""
