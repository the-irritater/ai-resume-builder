"""
jd_parser.py — Job Description parsing, cleaning, and section segmentation.
"""

import re
import sys
from pathlib import Path

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

from utils import clean_text  # noqa: E402


class JDParseError(ValueError):
    """Raised when a job description file or payload is invalid or empty."""


SECTION_PATTERNS = {
    "about": r"(?:about\s+(?:the\s+)?(?:role|position|job|opportunity|us|company))",
    "responsibilities": r"(?:responsibilities|duties|what\s+you\'?ll?\s+do|key\s+responsibilities|role\s+description|job\s+duties|your\s+role)",
    "requirements": r"(?:requirements|qualifications|what\s+(?:we\'?re?\s+looking\s+for|you\s+(?:need|bring))|must\s+have|required\s+(?:skills|qualifications)|minimum\s+qualifications)",
    "preferred": r"(?:preferred|nice\s+to\s+have|bonus|desired|additional|plus|good\s+to\s+have|preferred\s+qualifications)",
    "benefits": r"(?:benefits|perks|what\s+we\s+offer|compensation|why\s+join)",
    "education": r"(?:education|academic|degree)",
    "experience": r"(?:experience|background)",
}


def parse_jd_file(file_path: str | Path) -> dict:
    """Load and parse a job description from a .txt or .md file."""
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Job description file not found: {path}")
    if not path.is_file():
        raise JDParseError(f"Job description path is not a file: {path}")
    if path.stat().st_size == 0:
        raise JDParseError(f"Job description file is empty: {path}")

    ext = path.suffix.lower()
    if ext not in {".txt", ".md"}:
        raise JDParseError(
            f"Unsupported job description file format '{ext}'. Use .txt or .md."
        )

    raw_bytes = path.read_bytes()
    try:
        text = raw_bytes.decode("utf-8")
    except UnicodeDecodeError:
        text = raw_bytes.decode("latin-1", errors="ignore")
    return parse_jd(text)


def parse_jd(text: str) -> dict:
    """Parse raw job description text into a structured dictionary."""
    if not text or not isinstance(text, str) or not text.strip():
        raise JDParseError("Job description text cannot be empty.")

    cleaned = clean_text(text)
    if not cleaned:
        raise JDParseError("Job description contains no readable text after cleaning.")

    title = _extract_job_title(cleaned)
    sections = _segment_sections(cleaned)

    return {
        "raw": text,
        "cleaned": cleaned,
        "title": title,
        "sections": sections,
        "full_text": cleaned,
    }


def _extract_job_title(text: str) -> str:
    """Extract the job title from the beginning of a JD."""
    match = re.search(
        r"(?:job\s+title|position|role)\s*[:\-]\s*(.+)",
        text[:500],
        re.IGNORECASE,
    )
    if match:
        title = match.group(1).strip().split("\n")[0].strip()
        title = re.sub(r"[,;.\-]+$", "", title).strip()
        if 1 < len(title) < 100:
            return title

    for line in text.strip().split("\n")[:5]:
        line = line.strip()
        if 5 < len(line) < 80 and not re.search(r"[.!?]$", line):
            return line

    return ""


def _segment_sections(text: str) -> dict:
    """Segment JD text into named sections based on header patterns."""
    sections = {"full": text}
    text_lower = text.lower()

    header_positions = []
    for section_name, pattern in SECTION_PATTERNS.items():
        for match in re.finditer(
            r"(?:^|\n)\s*" + pattern + r"\s*[:\-]?\s*(?:\n|$)",
            text_lower,
            re.MULTILINE,
        ):
            header_positions.append((match.start(), match.end(), section_name))

    if not header_positions:
        sections["requirements"] = _extract_requirements_heuristic(text)
        return sections

    header_positions.sort(key=lambda x: x[0])

    for i, (_, end, name) in enumerate(header_positions):
        if i + 1 < len(header_positions):
            next_start = header_positions[i + 1][0]
            content = text[end:next_start].strip()
        else:
            content = text[end:].strip()

        if content:
            sections[name] = content

    return sections


def _extract_requirements_heuristic(text: str) -> str:
    """Fallback heuristic to identify requirement-like lines when headers are absent."""
    requirement_indicators = [
        "experience",
        "proficiency",
        "knowledge",
        "familiarity",
        "degree",
        "certification",
        "skills",
        "ability",
        "must have",
        "required",
        "years",
        "strong",
        "excellent",
    ]
    requirement_lines = [
        line.strip()
        for line in text.split("\n")
        if any(ind in line.lower() for ind in requirement_indicators)
    ]
    return "\n".join(requirement_lines) if requirement_lines else text


def get_requirements_text(parsed_jd: dict) -> str:
    """Extract combined requirements, preferred, experience, and education text."""
    sections = parsed_jd.get("sections", {})
    parts = [
        sections[key]
        for key in ["requirements", "preferred", "experience", "education"]
        if key in sections
    ]
    if not parts:
        parts.append(parsed_jd.get("full_text", ""))
    return "\n\n".join(parts)


def get_responsibilities_text(parsed_jd: dict) -> str:
    """Extract the responsibilities section, falling back to full text."""
    sections = parsed_jd.get("sections", {})
    return sections.get("responsibilities", parsed_jd.get("full_text", ""))
