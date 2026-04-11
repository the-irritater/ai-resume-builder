"""
resume_parser.py — Resume file parsing (PDF/DOCX/text) and section detection.

This module handles ingesting resumes from multiple formats, extracting
raw text, and identifying standard resume sections (Summary, Experience,
Education, Skills, Certifications).
"""

import re
import io
from pathlib import Path

from src.utils import clean_text


# ---------------------------------------------------------------------------
# Resume section header patterns
# ---------------------------------------------------------------------------

RESUME_SECTION_PATTERNS = {
    'summary': r'(?:summary|profile|objective|about\s+me|professional\s+summary|career\s+(?:summary|objective|profile))',
    'experience': r'(?:experience|employment|work\s+(?:experience|history)|professional\s+experience|career\s+history|relevant\s+experience)',
    'education': r'(?:education|academic|degrees?|university|college)',
    'skills': r'(?:skills|technical\s+skills|core\s+competencies|competencies|proficiencies|expertise|tools?\s*(?:&|and)\s*technologies)',
    'certifications': r'(?:certifications?|certificates?|licenses?|credentials?|professional\s+development)',
    'projects': r'(?:projects?|portfolio|key\s+projects|personal\s+projects)',
    'awards': r'(?:awards?|honors?|achievements?|recognition)',
    'publications': r'(?:publications?|papers?|research)',
    'volunteer': r'(?:volunteer|community|extracurricular)',
}


def parse_resume(input_data, input_type: str = 'text') -> dict:
    """
    Parse a resume from various input formats into a structured dictionary.

    Args:
        input_data: Resume content — can be:
            - str: plain text
            - bytes or file-like: PDF file content
            - bytes or file-like: DOCX file content
        input_type: One of 'text', 'pdf', 'docx'.

    Returns:
        Dictionary with keys:
            - 'raw': original/extracted text
            - 'cleaned': cleaned full text
            - 'sections': dict with detected sections and their content
            - 'contact_info': extracted contact details
            - 'section_names_found': list of detected section names
    """
    # Extract raw text based on input type
    if input_type == 'pdf':
        raw_text = _extract_from_pdf(input_data)
    elif input_type == 'docx':
        raw_text = _extract_from_docx(input_data)
    else:
        raw_text = input_data if isinstance(input_data, str) else str(input_data)

    cleaned = clean_text(raw_text)
    contact_info = _extract_contact_info(raw_text)
    sections = _detect_sections(cleaned)

    return {
        'raw': raw_text,
        'cleaned': cleaned,
        'sections': sections,
        'contact_info': contact_info,
        'section_names_found': list(sections.keys()),
    }


def _extract_from_pdf(file_data) -> str:
    """
    Extract text from a PDF file.

    Args:
        file_data: PDF file as bytes or file-like object.

    Returns:
        Extracted text string.
    """
    try:
        import pdfplumber
    except ImportError:
        raise ImportError(
            "pdfplumber is required for PDF parsing. "
            "Install it with: pip install pdfplumber"
        )

    if isinstance(file_data, bytes):
        file_data = io.BytesIO(file_data)

    text_parts = []
    with pdfplumber.open(file_data) as pdf:
        for page in pdf.pages:
            page_text = page.extract_text(x_tolerance=1.5)
            if page_text:
                text_parts.append(page_text)

    return '\n\n'.join(text_parts)


def _extract_from_docx(file_data) -> str:
    """
    Extract text from a DOCX file.

    Args:
        file_data: DOCX file as bytes or file-like object.

    Returns:
        Extracted text string.
    """
    try:
        from docx import Document
    except ImportError:
        raise ImportError(
            "python-docx is required for DOCX parsing. "
            "Install it with: pip install python-docx"
        )

    if isinstance(file_data, bytes):
        file_data = io.BytesIO(file_data)

    doc = Document(file_data)
    paragraphs = [para.text for para in doc.paragraphs if para.text.strip()]
    return '\n'.join(paragraphs)


def _extract_contact_info(text: str) -> dict:
    """
    Extract contact information (email, phone, LinkedIn, GitHub) from resume text.

    Args:
        text: Raw resume text.

    Returns:
        Dictionary with 'email', 'phone', 'linkedin', 'github' keys.
    """
    contact = {
        'email': '',
        'phone': '',
        'linkedin': '',
        'github': '',
        'name': '',
    }

    # Email
    email_match = re.search(r'[\w.+-]+@[\w-]+\.[\w.-]+', text)
    if email_match:
        contact['email'] = email_match.group(0)

    # Phone
    phone_match = re.search(
        r'(?:\+?1[-.\s]?)?\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}', text
    )
    if phone_match:
        contact['phone'] = phone_match.group(0)

    # LinkedIn
    linkedin_match = re.search(
        r'(?:linkedin\.com/in/|linkedin:\s*)([\w-]+)', text, re.IGNORECASE
    )
    if linkedin_match:
        contact['linkedin'] = linkedin_match.group(0)

    # GitHub
    github_match = re.search(
        r'(?:github\.com/|github:\s*)([\w-]+)', text, re.IGNORECASE
    )
    if github_match:
        contact['github'] = github_match.group(0)

    # Name — typically the first line
    first_line = text.strip().split('\n')[0].strip()
    if len(first_line) < 60 and not re.search(r'@|http|\.com', first_line):
        contact['name'] = first_line

    return contact


def _detect_sections(text: str) -> dict:
    """
    Detect and extract resume sections based on header patterns.

    Args:
        text: Cleaned resume text.

    Returns:
        Dictionary mapping section names to their content text.
    """
    sections = {}
    text_lower = text.lower()

    # Find all section header positions
    header_positions = []
    for section_name, pattern in RESUME_SECTION_PATTERNS.items():
        for match in re.finditer(
            r'(?:^|\n)\s*' + pattern + r'\s*[:\-]?\s*(?:\n|$)',
            text_lower,
            re.MULTILINE | re.IGNORECASE
        ):
            header_positions.append((match.start(), match.end(), section_name))

    if not header_positions:
        # No sections detected — store everything as 'full'
        sections['full'] = text
        return sections

    # Sort by position in text
    header_positions.sort(key=lambda x: x[0])

    # Extract content between each header and the next
    for i, (start, end, name) in enumerate(header_positions):
        if i + 1 < len(header_positions):
            next_start = header_positions[i + 1][0]
            content = text[end:next_start].strip()
        else:
            content = text[end:].strip()

        if content:
            sections[name] = content

    # Also check for content before the first section header (often contains name/summary)
    first_header_start = header_positions[0][0]
    preamble = text[:first_header_start].strip()
    if preamble and 'summary' not in sections:
        sections['header'] = preamble

    return sections


def get_skills_text(parsed_resume: dict) -> str:
    """
    Extract the skills section text from a parsed resume.

    Args:
        parsed_resume: Output from parse_resume().

    Returns:
        Skills section text, or empty string if not found.
    """
    sections = parsed_resume.get('sections', {})
    return sections.get('skills', '')


def get_experience_text(parsed_resume: dict) -> str:
    """
    Extract the experience section text from a parsed resume.

    Args:
        parsed_resume: Output from parse_resume().

    Returns:
        Experience section text, or full text if section not found.
    """
    sections = parsed_resume.get('sections', {})
    return sections.get('experience', sections.get('full', ''))


def get_education_text(parsed_resume: dict) -> str:
    """
    Extract the education section text from a parsed resume.

    Args:
        parsed_resume: Output from parse_resume().

    Returns:
        Education section text, or empty string if not found.
    """
    sections = parsed_resume.get('sections', {})
    return sections.get('education', '')


def check_section_completeness(parsed_resume: dict) -> dict:
    """
    Check which standard resume sections are present.

    Args:
        parsed_resume: Output from parse_resume().

    Returns:
        Dictionary with section names and boolean presence flags.
    """
    expected = ['summary', 'experience', 'education', 'skills']
    sections_found = parsed_resume.get('section_names_found', [])

    # 'header' section often contains summary-like content
    has_summary = 'summary' in sections_found or 'header' in sections_found

    completeness = {
        'summary': has_summary,
        'experience': 'experience' in sections_found,
        'education': 'education' in sections_found,
        'skills': 'skills' in sections_found,
    }

    completeness['score'] = sum(completeness.values()) / len(expected)
    completeness['missing'] = [
        s for s in expected if not completeness.get(s, False)
    ]

    return completeness
