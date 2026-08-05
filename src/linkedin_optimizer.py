"""
linkedin_optimizer.py — Generate optimized LinkedIn profile sections.

Produces headline, About section, top skills list, experience tips,
and Open to Work suggestions tailored to the target role.
"""

import os
import re
import json
from typing import Optional


def optimize_linkedin(
    parsed_resume: dict,
    parsed_jd: dict,
    jd_keywords: dict,
    match_results: dict,
) -> dict:
    """
    Returns:
        headline:         str (≤120 chars)
        about:            str (~300 words)
        skills:           list[str] top 10 LinkedIn skills
        experience_tips:  list[str]
        open_to_work:     str suggested job titles
    """
    contact = parsed_resume.get("contact_info", {})
    sections = parsed_resume.get("sections", {})

    name = contact.get("name", "")
    role = parsed_jd.get("title", "Professional")
    tech_skills = jd_keywords.get("technical_skills", [])
    soft_skills = jd_keywords.get("soft_skills", [])
    matched = [kw for kw, *_ in match_results.get("matched", [])]
    summary = sections.get("summary", "")
    experience = sections.get("experience", "")

    ai = _try_gemini(name=name, role=role, tech_skills=tech_skills,
                     soft_skills=soft_skills, summary=summary,
                     experience_snippet=experience[:600])
    if ai:
        return ai

    return _template(role=role, tech_skills=tech_skills,
                     soft_skills=soft_skills, summary=summary)


def _try_gemini(**kw) -> Optional[dict]:
    api_key = os.getenv("GOOGLE_API_KEY", "")
    if not api_key:
        return None
    try:
        import google.generativeai as genai
        genai.configure(api_key=api_key)
        model = genai.GenerativeModel("gemini-1.5-flash")
        skills_str = ", ".join(kw.get("tech_skills", [])[:6])
        prompt = (
            f"Generate optimized LinkedIn profile content for a {kw['role']} professional.\n"
            f"Skills: {skills_str}\nSummary: {kw.get('summary','')}\n"
            f"Experience: {kw.get('experience_snippet','')}\n\n"
            "Return ONLY JSON:\n"
            '{"headline":"120-char max LinkedIn headline",'
            '"about":"engaging 250-word LinkedIn about section",'
            '"skills":["skill1",...top 10],'
            '"experience_tips":["tip1",...5 tips],'
            '"open_to_work":"suggested job titles comma separated"}'
        )
        text = model.generate_content(prompt).text.strip()
        m = re.search(r'\{.*\}', text, re.DOTALL)
        if m:
            return json.loads(m.group())
    except Exception:
        pass
    return None


def _template(role, tech_skills, soft_skills, summary) -> dict:
    s1 = tech_skills[0] if tech_skills else "Data Analysis"
    s2 = tech_skills[1] if len(tech_skills) > 1 else "Python"
    s3 = tech_skills[2] if len(tech_skills) > 2 else "SQL"
    soft1 = soft_skills[0].title() if soft_skills else "Problem Solving"
    soft2 = soft_skills[1].title() if len(soft_skills) > 1 else "Communication"

    # Headline ≤ 120 chars
    headline = f"{role} | {s1} • {s2} • {s3}"
    if len(headline) > 118:
        headline = f"{role} | {s1} & {s2} Expert"

    about = f"""Results-driven {role} with hands-on expertise in {s1}, {s2}, and {s3}.

I specialize in turning complex data into clear, actionable insights that drive strategic decisions. Whether it's designing scalable pipelines, building interactive dashboards, or coaching stakeholders through data storytelling, I bring both technical depth and business intuition to every project.

Core competencies:
▸ {", ".join(tech_skills[:4]) if tech_skills else "Technical Analysis"}
▸ {", ".join(s.title() for s in soft_skills[:3]) if soft_skills else "Problem Solving, Communication, Collaboration"}

What motivates me: the intersection of data and human decision-making. The best analysis doesn't just answer today's question — it reframes tomorrow's strategy.

I'm currently open to {role} opportunities in fast-moving environments where data is central to the product. Let's connect if you're solving interesting problems at scale.

📩 Feel free to reach out — I respond within 24 hours."""

    linkedin_skills = list(dict.fromkeys(tech_skills[:6] + [s.title() for s in soft_skills[:4]]))[:10]
    if not linkedin_skills:
        linkedin_skills = [role, "Data Analysis", "Python", "SQL", "Visualization"]

    experience_tips = [
        "Lead every bullet with a strong action verb: Designed, Built, Led, Drove, Reduced, Increased.",
        "Quantify impact wherever possible — '%', '₹', 'hours saved', 'users', 'team size'.",
        "Mention tools inline: 'Built a reporting pipeline using Python and Power BI' vs. 'Built a pipeline'.",
        "Add project media (screenshots, decks, reports) to entries — visual proof boosts profile views.",
        "Keep descriptions to 3-5 bullets per role; LinkedIn readers skim, not read.",
    ]

    open_to_work = f"{role}, Senior {role}, Lead {role}, Principal {role}"

    return {
        "headline": headline,
        "about": about,
        "skills": linkedin_skills,
        "experience_tips": experience_tips,
        "open_to_work": open_to_work,
    }
