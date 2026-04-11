"""
jd_parser.py — Job Description input handling, cleaning, and section segmentation.

This module takes raw job description text and processes it into structured,
NLP-ready format. It identifies JD sections (Responsibilities, Requirements,
Preferred Qualifications, etc.) and separates them for targeted analysis.
"""

import re
from src.utils import clean_text, normalize_for_matching


# ---------------------------------------------------------------------------
# Section detection patterns
# ---------------------------------------------------------------------------

# Common JD section headers mapped to canonical names
SECTION_PATTERNS = {
    'about': r'(?:about\s+(?:the\s+)?(?:role|position|job|opportunity|us|company))',
    'responsibilities': r'(?:responsibilities|duties|what\s+you\'?ll?\s+do|key\s+responsibilities|role\s+description|job\s+duties|your\s+role)',
    'requirements': r'(?:requirements|qualifications|what\s+(?:we\'?re?\s+looking\s+for|you\s+(?:need|bring))|must\s+have|required\s+(?:skills|qualifications)|minimum\s+qualifications)',
    'preferred': r'(?:preferred|nice\s+to\s+have|bonus|desired|additional|plus|good\s+to\s+have|preferred\s+qualifications)',
    'benefits': r'(?:benefits|perks|what\s+we\s+offer|compensation|why\s+join)',
    'education': r'(?:education|academic|degree)',
    'experience': r'(?:experience|background)',
}


def parse_jd(text: str) -> dict:
    """
    Parse a raw job description into a structured dictionary.

    Args:
        text: Raw job description text (may contain HTML, special chars).

    Returns:
        Dictionary with keys:
            - 'raw': original text
            - 'cleaned': cleaned full text
            - 'title': extracted job title (if found)
            - 'sections': dict of identified sections
            - 'full_text': cleaned text for keyword extraction
    """
    if not text or not isinstance(text, str):
        return {
            'raw': '',
            'cleaned': '',
            'title': '',
            'sections': {},
            'full_text': '',
        }

    cleaned = clean_text(text)
    title = _extract_job_title(cleaned)
    sections = _segment_sections(cleaned)

    return {
        'raw': text,
        'cleaned': cleaned,
        'title': title,
        'sections': sections,
        'full_text': cleaned,
    }


def _extract_job_title(text: str) -> str:
    """
    Attempt to extract the job title from the beginning of a JD.

    Looks for patterns like "Job Title: Data Analyst" or titles on the
    first line.

    Args:
        text: Cleaned JD text.

    Returns:
        Extracted job title string, or empty string if not found.
    """
    # Pattern 1: "Job Title: ..."
    match = re.search(
        r'(?:job\s+title|position|role)\s*[:\-]\s*(.+)',
        text[:500],
        re.IGNORECASE
    )
    if match:
        title = match.group(1).strip()
        # Take only the first line of the match
        title = title.split('\n')[0].strip()
        # Remove trailing punctuation and limit length
        title = re.sub(r'[,;.\-]+$', '', title).strip()
        if len(title) < 100:
            return title

    # Pattern 2: First non-empty line that looks like a title
    lines = text.strip().split('\n')
    for line in lines[:5]:
        line = line.strip()
        if 5 < len(line) < 80 and not re.search(r'[.!?]$', line):
            # Likely a title if it doesn't end with sentence punctuation
            return line

    return ""


def _segment_sections(text: str) -> dict:
    """
    Segment JD text into named sections based on header patterns.

    Args:
        text: Cleaned JD text.

    Returns:
        Dictionary mapping section names to their content.
        Always includes 'full' key with complete text.
    """
    sections = {'full': text}
    text_lower = text.lower()

    # Find all section header positions
    header_positions = []
    for section_name, pattern in SECTION_PATTERNS.items():
        for match in re.finditer(
            r'(?:^|\n)\s*' + pattern + r'\s*[:\-]?\s*(?:\n|$)',
            text_lower,
            re.MULTILINE
        ):
            header_positions.append((match.start(), match.end(), section_name))

    if not header_positions:
        # No sections found — try to infer from content structure
        sections['requirements'] = _extract_requirements_heuristic(text)
        return sections

    # Sort by position
    header_positions.sort(key=lambda x: x[0])

    # Extract content between headers
    for i, (start, end, name) in enumerate(header_positions):
        if i + 1 < len(header_positions):
            next_start = header_positions[i + 1][0]
            content = text[end:next_start].strip()
        else:
            content = text[end:].strip()

        if content:
            sections[name] = content

    return sections


def _extract_requirements_heuristic(text: str) -> str:
    """
    When no section headers are found, try to extract requirements
    using bullet-point patterns and keyword density.

    Args:
        text: Full JD text.

    Returns:
        Best-guess requirements section text.
    """
    lines = text.split('\n')
    requirement_lines = []

    requirement_indicators = [
        'experience', 'proficiency', 'knowledge', 'familiarity',
        'degree', 'certification', 'skills', 'ability', 'must have',
        'required', 'years', 'strong', 'excellent',
    ]

    for line in lines:
        line_lower = line.lower().strip()
        if any(ind in line_lower for ind in requirement_indicators):
            requirement_lines.append(line.strip())

    return '\n'.join(requirement_lines) if requirement_lines else text


def get_requirements_text(parsed_jd: dict) -> str:
    """
    Extract the combined requirements and preferred qualifications text
    from a parsed JD. This is the most important text for keyword extraction.

    Args:
        parsed_jd: Output from parse_jd().

    Returns:
        Combined requirements text string.
    """
    sections = parsed_jd.get('sections', {})
    parts = []

    for key in ['requirements', 'preferred', 'experience', 'education']:
        if key in sections:
            parts.append(sections[key])

    # If no specific sections found, use the full text
    if not parts:
        parts.append(parsed_jd.get('full_text', ''))

    return '\n\n'.join(parts)


def get_responsibilities_text(parsed_jd: dict) -> str:
    """
    Extract the responsibilities section from a parsed JD.

    Args:
        parsed_jd: Output from parse_jd().

    Returns:
        Responsibilities text string.
    """
    sections = parsed_jd.get('sections', {})
    if 'responsibilities' in sections:
        return sections['responsibilities']
    return parsed_jd.get('full_text', '')
