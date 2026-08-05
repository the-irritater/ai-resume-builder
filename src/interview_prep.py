"""
interview_prep.py — Generate personalized interview questions from resume + JD.

Produces behavioral (with STAR hints), technical, HR, and situational questions.
Uses Gemini if GOOGLE_API_KEY is set, else rule-based templates.
"""

import os
import re
import json
from typing import Optional


def generate_interview_questions(
    parsed_resume: dict,
    parsed_jd: dict,
    jd_keywords: dict,
    match_results: dict,
) -> dict:
    """
    Returns:
        behavioral:   list of {question, star_hint}
        technical:    list of str
        hr:           list of str
        situational:  list of str
        total:        int
    """
    role = parsed_jd.get("title", "Professional")
    company = parsed_jd.get("company", "the company")
    tech_skills = jd_keywords.get("technical_skills", [])
    soft_skills = jd_keywords.get("soft_skills", [])
    missing = [kw for kw, *_ in match_results.get("missing", [])][:5]
    experience = parsed_resume.get("sections", {}).get("experience", "")

    ai = _try_gemini(role=role, company=company, tech_skills=tech_skills,
                     soft_skills=soft_skills, experience_snippet=experience[:500])
    if ai:
        return ai

    return _template_questions(role=role, company=company,
                                tech_skills=tech_skills, soft_skills=soft_skills,
                                missing_skills=missing)


def _try_gemini(role, company, tech_skills, soft_skills, experience_snippet) -> Optional[dict]:
    api_key = os.getenv("GOOGLE_API_KEY", "")
    if not api_key:
        return None
    try:
        import google.generativeai as genai
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel("gemini-1.5-flash")
        skills_str = ", ".join(tech_skills[:6])
        soft_str = ", ".join(soft_skills[:3])
        prompt = (
            f"Generate interview questions for a {role} position at {company}.\n"
            f"Technical skills: {skills_str}\nSoft skills: {soft_str}\n"
            f"Candidate experience: {experience_snippet}\n\n"
            "Return ONLY a JSON object:\n"
            '{"behavioral":[{"question":"...","star_hint":"..."},...5 items],'
            '"technical":["...","...",...5 items],'
            '"hr":["...",...3 items],'
            '"situational":["...",...3 items]}\n'
            "Make every question specific to the role and skills listed. No filler."
        )
        text = model.generate_content(prompt).text.strip()
        m = re.search(r'\{.*\}', text, re.DOTALL)
        if m:
            data = json.loads(m.group())
            data["total"] = sum(len(data.get(k, [])) for k in ["behavioral","technical","hr","situational"])
            return data
    except Exception:
        pass
    return None


def _template_questions(role, company, tech_skills, soft_skills, missing_skills) -> dict:
    s1 = tech_skills[0] if tech_skills else "data analysis"
    s2 = tech_skills[1] if len(tech_skills) > 1 else "reporting"
    s3 = tech_skills[2] if len(tech_skills) > 2 else "visualization"
    soft1 = soft_skills[0].title() if soft_skills else "Problem Solving"
    missing_str = ", ".join(missing_skills[:3]) if missing_skills else s2

    behavioral = [
        {"question": f"Tell me about a time you used {s1} to solve a complex business problem.",
         "star_hint": "Situation → Task → Action → Result. Quantify the outcome (%, ₹, time saved)."},
        {"question": "Describe a time you had to present complex findings to a non-technical audience. How did you make it accessible?",
         "star_hint": "Focus on your communication approach and what the stakeholder decided as a result."},
        {"question": "Give an example of a project with a tight deadline where you had to prioritize ruthlessly.",
         "star_hint": "Show decision-making under pressure. What did you cut? What was the impact?"},
        {"question": f"Tell me about a time you identified a key insight from {s1} that led to a significant business decision.",
         "star_hint": "Emphasize the 'so what' — what action was taken and what was the measurable impact?"},
        {"question": "Describe a situation where you had to learn a new tool or skill quickly.",
         "star_hint": f"Bonus if it relates to {s2} or {missing_str}. Show adaptability and learning velocity."},
    ]

    technical = [
        f"Walk me through how you would approach a complete {role} project end-to-end, from data collection to stakeholder presentation.",
        f"How do you ensure data quality and handle missing or inconsistent values in a {s1} workflow?",
        f"Describe the most complex analysis you have done using {s2}. What were the challenges?",
        f"Explain the difference between {s1} and {s3}. When would you choose one over the other?",
        f"What is your approach to version-controlling and documenting {s1} pipelines for reproducibility?",
    ]

    hr = [
        f"Why are you interested in this {role} role at {company} specifically?",
        "Where do you see your career in 3–5 years, and how does this role fit?",
        f"What is your greatest strength as a {role}, and what is one skill you are actively improving?",
    ]

    situational = [
        f"You receive a messy, undocumented dataset and a deadline of one day to produce a {role} report. Walk me through your approach.",
        "Your analysis shows the business should pivot, but a senior stakeholder disagrees with your conclusion. What do you do?",
        f"You discover that {missing_str} is required for a key project, but you have no direct experience. How do you handle it?",
    ]

    return {
        "behavioral": behavioral,
        "technical": technical,
        "hr": hr,
        "situational": situational,
        "total": len(behavioral) + len(technical) + len(hr) + len(situational),
    }
