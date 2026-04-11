"""
resume_rewriter.py — Resume tailoring and keyword injection.

Provides multiple strategies for improving resume-JD alignment:
1. Skills section enhancement (inject missing keywords)
2. Bullet point rewriting (incorporate JD language)
3. Summary/objective rewriting
4. Full resume assembly with improvements highlighted
"""

import re
from typing import Optional


def tailor_resume(
    parsed_resume: dict,
    match_results: dict,
    jd_keywords: dict,
    parsed_jd: dict,
) -> dict:
    """
    Generate a tailored version of the resume that better aligns with the JD.

    This is the main entry point for resume tailoring.

    Args:
        parsed_resume: Output from resume_parser.parse_resume().
        match_results: Output from skill_matcher.match_keywords().
        jd_keywords: Output from keyword_extractor.extract_keywords().
        parsed_jd: Output from jd_parser.parse_jd().

    Returns:
        Dictionary with:
            - tailored_text: Full tailored resume text
            - changes_made: list of changes/improvements applied
            - enhanced_sections: dict of individually enhanced sections
            - keywords_added: list of keywords that were injected
    """
    sections = parsed_resume.get('sections', {})
    original_text = parsed_resume.get('cleaned', '')
    contact = parsed_resume.get('contact_info', {})

    missing = match_results.get('missing', [])
    missing_by_cat = _group_by_category(missing)

    changes = []
    keywords_added = []

    # --- 1. Enhance the title/header ---
    enhanced_header = _enhance_header(
        contact, parsed_jd.get('title', ''), original_text
    )
    if enhanced_header['changed']:
        changes.append(enhanced_header['change_description'])

    # --- 2. Enhance the summary section ---
    original_summary = sections.get('summary', sections.get('header', ''))
    enhanced_summary = _enhance_summary(
        original_summary, jd_keywords, parsed_jd, missing_by_cat
    )
    if enhanced_summary['changed']:
        changes.append(enhanced_summary['change_description'])
        keywords_added.extend(enhanced_summary['keywords_added'])

    # --- 3. Enhance the skills section ---
    original_skills = sections.get('skills', '')
    enhanced_skills = _enhance_skills_section(
        original_skills, missing_by_cat, match_results
    )
    if enhanced_skills['changed']:
        changes.append(enhanced_skills['change_description'])
        keywords_added.extend(enhanced_skills['keywords_added'])

    # --- 4. Enhance experience bullets ---
    original_experience = sections.get('experience', '')
    enhanced_experience = _enhance_experience(
        original_experience, jd_keywords, missing_by_cat
    )
    if enhanced_experience['changed']:
        changes.extend(enhanced_experience['change_descriptions'])
        keywords_added.extend(enhanced_experience['keywords_added'])

    # --- 5. Enhance education section ---
    original_education = sections.get('education', '')
    enhanced_education = _enhance_education(
        original_education, jd_keywords
    )

    # --- 6. Add certifications if missing ---
    original_certs = sections.get('certifications', '')
    enhanced_certs = _enhance_certifications(original_certs, jd_keywords)
    if enhanced_certs['changed']:
        changes.append(enhanced_certs['change_description'])

    # --- Assemble the full tailored resume ---
    tailored_text = _assemble_resume(
        header=enhanced_header['text'],
        summary=enhanced_summary['text'],
        experience=enhanced_experience['text'],
        education=enhanced_education['text'],
        skills=enhanced_skills['text'],
        certifications=enhanced_certs['text'],
        extra_sections={k: v for k, v in sections.items()
                        if k not in ['summary', 'header', 'skills',
                                     'experience', 'education',
                                     'certifications', 'full']},
    )

    return {
        'tailored_text': tailored_text,
        'changes_made': changes,
        'enhanced_sections': {
            'header': enhanced_header['text'],
            'summary': enhanced_summary['text'],
            'skills': enhanced_skills['text'],
            'experience': enhanced_experience['text'],
            'education': enhanced_education['text'],
            'certifications': enhanced_certs['text'],
        },
        'keywords_added': list(set(keywords_added)),
    }


def _group_by_category(missing: list) -> dict:
    """Group missing keywords by their category."""
    grouped = {}
    for keyword, category in missing:
        grouped.setdefault(category, []).append(keyword)
    return grouped


# ---------------------------------------------------------------------------
# Section enhancement functions
# ---------------------------------------------------------------------------

def _enhance_header(contact: dict, jd_title: str, resume_text: str) -> dict:
    """
    Enhance the resume header to align the title with the JD role.
    """
    name = contact.get('name', 'CANDIDATE NAME')
    email = contact.get('email', '')
    phone = contact.get('phone', '')
    linkedin = contact.get('linkedin', '')
    github = contact.get('github', '')

    # Use JD title if available, otherwise try to detect from resume
    role_title = jd_title if jd_title else _detect_role_title(resume_text)

    contact_parts = [p for p in [email, phone, linkedin, github] if p]
    contact_line = ' | '.join(contact_parts)

    header = f"{name}\n{role_title}\n{contact_line}"

    changed = bool(jd_title)
    change_desc = f"Updated resume title to match JD: '{jd_title}'" if changed else ""

    return {
        'text': header,
        'changed': changed,
        'change_description': change_desc,
    }


def _detect_role_title(text: str) -> str:
    """Try to detect the current role title from resume text."""
    lines = text.strip().split('\n')
    for line in lines[1:5]:  # Check first few lines after name
        line = line.strip()
        if 5 < len(line) < 50 and not re.search(r'@|http|\d{3}', line):
            return line
    return "Professional"


def _enhance_summary(
    original: str, jd_keywords: dict, parsed_jd: dict, missing_by_cat: dict
) -> dict:
    """
    Rewrite the summary section to incorporate JD-relevant language.
    """
    if not original:
        # Generate a new summary from scratch
        summary = _generate_summary(jd_keywords, parsed_jd)
        return {
            'text': summary,
            'changed': True,
            'change_description': 'Generated new professional summary aligned to JD',
            'keywords_added': [],
        }

    # Enhance existing summary by incorporating missing keywords
    jd_title = parsed_jd.get('title', 'professional')
    tech_skills = jd_keywords.get('technical_skills', [])[:5]
    action_verbs = jd_keywords.get('action_verbs', [])[:3]

    # Build an enhanced summary
    skills_str = ', '.join(tech_skills[:4])
    role_word = jd_title.split()[-1] if jd_title else 'professional'

    # Check what's already in the summary
    original_lower = original.lower()
    new_elements = []

    for skill in tech_skills[:3]:
        if skill.lower() not in original_lower:
            new_elements.append(skill)

    if new_elements:
        additions = ', '.join(new_elements)
        enhanced = original.rstrip('.')
        enhanced += f". Proficient in {additions} with a focus on delivering data-driven insights and actionable recommendations."
    else:
        enhanced = original

    # Ensure first sentence mentions the role
    if jd_title.lower() not in enhanced.lower():
        first_sentence_end = enhanced.find('.')
        if first_sentence_end > 0:
            first_sentence = enhanced[:first_sentence_end]
            # Try to insert the role title
            if 'professional' in first_sentence.lower():
                enhanced = enhanced.replace(
                    first_sentence,
                    first_sentence.replace('professional', jd_title, 1).replace('Professional', jd_title, 1)
                )

    keywords_added = new_elements

    return {
        'text': enhanced,
        'changed': bool(new_elements) or (jd_title.lower() not in original.lower()),
        'change_description': f'Enhanced summary with JD-aligned keywords: {", ".join(new_elements[:3])}' if new_elements else 'Updated summary for better JD alignment',
        'keywords_added': keywords_added,
    }


def _generate_summary(jd_keywords: dict, parsed_jd: dict) -> str:
    """Generate a new summary section when none exists."""
    title = parsed_jd.get('title', 'Data Professional')
    skills = jd_keywords.get('technical_skills', [])[:5]
    skills_str = ', '.join(skills) if skills else 'data analysis and visualization'

    summary = (
        f"Results-driven {title} with experience in {skills_str}. "
        f"Skilled at transforming complex data into actionable insights, "
        f"building interactive dashboards, and collaborating with cross-functional "
        f"teams to drive data-informed business decisions. "
        f"Seeking to leverage analytical expertise and technical skills "
        f"to deliver measurable impact."
    )
    return summary


def _enhance_skills_section(
    original: str, missing_by_cat: dict, match_results: dict
) -> dict:
    """
    Enhance the skills section by adding missing keywords.
    """
    missing_tech = missing_by_cat.get('technical_skills', [])
    missing_tools = missing_by_cat.get('tools_platforms', [])
    missing_soft = missing_by_cat.get('soft_skills', [])

    if not any([missing_tech, missing_tools, missing_soft]):
        return {
            'text': original,
            'changed': False,
            'change_description': '',
            'keywords_added': [],
        }

    # Parse the existing skills into categories if possible
    lines = original.strip().split('\n') if original else []
    keywords_added = []

    # Build enhanced skills section
    parts = []

    # Technical skills line
    existing_tech = _extract_skills_from_line(original, 'technical')
    all_tech = list(dict.fromkeys(existing_tech + missing_tech[:6]))
    if all_tech:
        parts.append(f"Technical: {', '.join(all_tech)}")
        keywords_added.extend(missing_tech[:6])

    # Tools line
    existing_tools = _extract_skills_from_line(original, 'tools')
    all_tools = list(dict.fromkeys(existing_tools + missing_tools[:5]))
    if all_tools:
        parts.append(f"Tools & Platforms: {', '.join(all_tools)}")
        keywords_added.extend(missing_tools[:5])

    # Soft skills line
    existing_soft = _extract_skills_from_line(original, 'soft')
    all_soft = list(dict.fromkeys(existing_soft + missing_soft[:4]))
    if all_soft:
        parts.append(f"Soft Skills: {', '.join(s.title() for s in all_soft)}")
        keywords_added.extend(missing_soft[:4])

    # If we couldn't parse categories, just append missing skills
    if not parts and original:
        enhanced = original.rstrip()
        additions = missing_tech[:4] + missing_tools[:3]
        if additions:
            enhanced += ', ' + ', '.join(additions)
            keywords_added = additions
        return {
            'text': enhanced,
            'changed': bool(additions),
            'change_description': f'Added {len(additions)} missing skills',
            'keywords_added': keywords_added,
        }

    enhanced = '\n'.join(parts) if parts else original

    return {
        'text': enhanced,
        'changed': True,
        'change_description': f'Enhanced skills section with {len(keywords_added)} JD-aligned keywords',
        'keywords_added': keywords_added,
    }


def _extract_skills_from_line(text: str, category: str) -> list:
    """Extract existing skills from a line matching a category."""
    if not text:
        return []

    patterns = {
        'technical': r'(?:technical|programming|languages?|data)\s*[:\-]\s*(.+)',
        'tools': r'(?:tools?|platforms?|software|technologies)\s*[:\-]\s*(.+)',
        'soft': r'(?:soft\s*skills?|interpersonal)\s*[:\-]\s*(.+)',
    }

    pattern = patterns.get(category, '')
    if not pattern:
        return []

    match = re.search(pattern, text, re.IGNORECASE | re.MULTILINE)
    if match:
        skills_str = match.group(1)
        return [s.strip() for s in skills_str.split(',') if s.strip()]

    # Fallback: if text doesn't have clear categories, split by comma
    if category == 'technical':
        return [s.strip() for s in text.split(',') if s.strip()]

    return []


def _enhance_experience(
    original: str, jd_keywords: dict, missing_by_cat: dict
) -> dict:
    """
    Enhance experience bullet points to incorporate JD keywords naturally.
    """
    if not original:
        return {
            'text': original,
            'changed': False,
            'change_descriptions': [],
            'keywords_added': [],
        }

    lines = original.split('\n')
    enhanced_lines = []
    changes = []
    keywords_added = []

    action_verbs = jd_keywords.get('action_verbs', [])
    missing_tech = missing_by_cat.get('technical_skills', [])

    weak_verbs = {
        'worked': 'Collaborated',
        'helped': 'Supported',
        'did': 'Executed',
        'made': 'Developed',
        'used': 'Leveraged',
        'got': 'Achieved',
        'was responsible for': 'Managed',
        'handled': 'Directed',
        'created': 'Designed',
    }

    for line in lines:
        enhanced_line = line
        line_lower = line.lower().strip()

        # Skip non-bullet lines (headers, dates, etc.)
        is_bullet = line_lower.startswith(('-', '*', '•')) or \
                    (len(line_lower) > 20 and re.match(r'^\s*[A-Z]', line.strip()))

        if is_bullet:
            # Replace weak verbs with strong action verbs
            for weak, strong in weak_verbs.items():
                if line_lower.lstrip('- *•').startswith(weak):
                    enhanced_line = re.sub(
                        r'(?i)' + re.escape(weak),
                        strong,
                        enhanced_line,
                        count=1
                    )
                    changes.append(f"Replaced '{weak}' with '{strong}'")
                    break

            # Add quantification hints (only for lines without numbers)
            if not re.search(r'\d+', enhanced_line) and len(enhanced_line) > 30:
                # Don't auto-add fake numbers; instead add a placeholder hint
                pass

        enhanced_lines.append(enhanced_line)

    enhanced_text = '\n'.join(enhanced_lines)

    return {
        'text': enhanced_text,
        'changed': bool(changes),
        'change_descriptions': changes,
        'keywords_added': keywords_added,
    }


def _enhance_education(original: str, jd_keywords: dict) -> dict:
    """Enhance education section with relevant coursework if applicable."""
    if not original:
        return {'text': original, 'changed': False}

    education_reqs = jd_keywords.get('education', [])
    if not education_reqs:
        return {'text': original, 'changed': False}

    # Check if relevant coursework is already mentioned
    if 'coursework' in original.lower() or 'relevant' in original.lower():
        return {'text': original, 'changed': False}

    # Suggest adding relevant coursework
    enhanced = original.rstrip()
    enhanced += "\n- Relevant Coursework: Statistics, Data Analysis, Database Systems, Programming"

    return {'text': enhanced, 'changed': True}


def _enhance_certifications(original: str, jd_keywords: dict) -> dict:
    """Add certifications section if JD mentions them and resume doesn't have one."""
    education_reqs = jd_keywords.get('education', [])
    cert_mentioned = any('certif' in str(req).lower() for req in education_reqs)

    if not cert_mentioned:
        return {'text': original or '', 'changed': False, 'change_description': ''}

    if original:
        return {'text': original, 'changed': False, 'change_description': ''}

    # Add a placeholder certifications section
    certs = "- Relevant certifications aligned to role requirements (in progress)"
    return {
        'text': certs,
        'changed': True,
        'change_description': 'Added certifications section placeholder',
    }


# ---------------------------------------------------------------------------
# Resume assembly
# ---------------------------------------------------------------------------

def _assemble_resume(
    header: str,
    summary: str,
    experience: str,
    education: str,
    skills: str,
    certifications: str,
    extra_sections: Optional[dict] = None,
) -> str:
    """
    Assemble all enhanced sections into a complete resume document.

    Args:
        header: Enhanced header text.
        summary: Enhanced summary text.
        experience: Enhanced experience text.
        education: Enhanced education text.
        skills: Enhanced skills text.
        certifications: Enhanced certifications text.
        extra_sections: Any additional sections (projects, awards, etc.).

    Returns:
        Complete resume text string.
    """
    parts = []

    # Header
    if header:
        parts.append(header)

    # Summary
    if summary:
        parts.append(f"\nSUMMARY\n{summary}")

    # Experience
    if experience:
        parts.append(f"\nEXPERIENCE\n{experience}")

    # Education
    if education:
        parts.append(f"\nEDUCATION\n{education}")

    # Skills
    if skills:
        parts.append(f"\nSKILLS\n{skills}")

    # Certifications
    if certifications:
        parts.append(f"\nCERTIFICATIONS\n{certifications}")

    # Extra sections
    if extra_sections:
        for section_name, content in extra_sections.items():
            if content:
                parts.append(f"\n{section_name.upper()}\n{content}")

    return '\n'.join(parts)
