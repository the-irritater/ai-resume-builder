"""
resume_parser.py — Resume file parsing (PDF, DOCX, TXT) and section detection.

Supports local parsing from file paths, bytes, or raw text with graceful
error handling for missing, empty, unsupported, or corrupted inputs.
"""

import io
import re
import sys
from pathlib import Path

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

from utils import clean_text  # noqa: E402


class ResumeParseError(ValueError):
    """Raised when a resume file or payload cannot be parsed."""


RESUME_SECTION_PATTERNS = {
    "summary": r"(?:summary|profile|objective|about\s+me|professional\s+summary|career\s+(?:summary|objective|profile))",
    "experience": r"(?:experience|employment|work\s+(?:experience|history)|professional\s+experience|career\s+history|relevant\s+experience)",
    "education": r"(?:education|academic|degrees?|university|college)",
    "skills": r"(?:skills|technical\s+skills|core\s+competencies|competencies|proficiencies|expertise|tools?\s*(?:&|and)\s*technologies)",
    "certifications": r"(?:certifications?|certificates?|licenses?|credentials?|professional\s+development)",
    "projects": r"(?:projects?|portfolio|key\s+projects|personal\s+projects)",
    "awards": r"(?:awards?|honors?|achievements?|recognition)",
    "publications": r"(?:publications?|papers?|research)",
    "volunteer": r"(?:volunteer|community|extracurricular)",
}

SUPPORTED_EXTENSIONS = {".pdf", ".docx", ".txt", ".md"}


def parse_resume_file(file_path: str | Path) -> dict:
    """
    Load and parse a resume from a local file path (.pdf, .docx, .txt, .md).
    """
    path = Path(file_path)
    if not path.exists():
        raise FileNotFoundError(f"Resume file not found: {path}")
    if not path.is_file():
        raise ResumeParseError(f"Resume path is not a file: {path}")
    if path.stat().st_size == 0:
        raise ResumeParseError(f"Resume file is empty: {path}")

    ext = path.suffix.lower()
    if ext not in SUPPORTED_EXTENSIONS:
        raise ResumeParseError(
            f"Unsupported resume file format '{ext}'. "
            f"Supported formats: {', '.join(sorted(SUPPORTED_EXTENSIONS))}"
        )

    if ext == ".pdf":
        return parse_resume(path.read_bytes(), input_type="pdf")
    if ext == ".docx":
        return parse_resume(path.read_bytes(), input_type="docx")

    raw_bytes = path.read_bytes()
    try:
        text = raw_bytes.decode("utf-8")
    except UnicodeDecodeError:
        text = raw_bytes.decode("latin-1", errors="ignore")
    return parse_resume(text, input_type="text")


def parse_resume(input_data, input_type: str = "text") -> dict:
    """
    Parse a resume from text, PDF bytes/stream, or DOCX bytes/stream.
    """
    if input_data is None:
        raise ResumeParseError("Resume input cannot be None.")

    normalized_type = (input_type or "text").lower().strip()
    if normalized_type in {"txt", "md", "text"}:
        normalized_type = "text"
    elif normalized_type not in {"pdf", "docx"}:
        raise ResumeParseError(
            f"Unsupported input_type '{input_type}'. Expected 'text', 'pdf', or 'docx'."
        )

    if normalized_type == "pdf":
        raw_text = _extract_from_pdf(input_data)
    elif normalized_type == "docx":
        raw_text = _extract_from_docx(input_data)
    else:
        raw_text = input_data if isinstance(input_data, str) else str(input_data)

    if not raw_text or not raw_text.strip():
        raise ResumeParseError("Extracted resume text is empty.")

    cleaned = clean_text(raw_text)
    if not cleaned:
        raise ResumeParseError("Resume contains no readable text after cleaning.")

    contact_info = _extract_contact_info(raw_text)
    sections = _detect_sections(cleaned)

    return {
        "raw": raw_text,
        "cleaned": cleaned,
        "sections": sections,
        "contact_info": contact_info,
        "section_names_found": list(sections.keys()),
    }


def _extract_from_pdf(file_data) -> str:
    """Extract text from PDF bytes or file-like object using pdfplumber."""
    try:
        import pdfplumber
    except ImportError as exc:
        raise ImportError(
            "pdfplumber is required for PDF parsing. Install with: pip install pdfplumber"
        ) from exc

    if isinstance(file_data, (bytes, bytearray)):
        if not file_data:
            raise ResumeParseError("PDF data is empty.")
        file_data = io.BytesIO(file_data)

    try:
        text_parts = []
        with pdfplumber.open(file_data) as pdf:
            for page in pdf.pages:
                page_text = page.extract_text(x_tolerance=1.5)
                if page_text:
                    text_parts.append(page_text)
    except Exception as exc:
        raise ResumeParseError(f"Failed to parse PDF file: {exc}") from exc

    extracted = "\n\n".join(text_parts)
    if not extracted.strip():
        raise ResumeParseError(
            "No extractable text found in PDF (it may be scanned/image-only or empty)."
        )
    return extracted


def _extract_from_docx(file_data) -> str:
    """Extract text from DOCX paragraphs and tables using python-docx."""
    try:
        from docx import Document
    except ImportError as exc:
        raise ImportError(
            "python-docx is required for DOCX parsing. Install with: pip install python-docx"
        ) from exc

    if isinstance(file_data, (bytes, bytearray)):
        if not file_data:
            raise ResumeParseError("DOCX data is empty.")
        file_data = io.BytesIO(file_data)

    try:
        doc = Document(file_data)
    except Exception as exc:
        raise ResumeParseError(f"Failed to parse DOCX file: {exc}") from exc

    lines = [para.text.strip() for para in doc.paragraphs if para.text.strip()]
    seen = set(lines)

    for table in doc.tables:
        for row in table.rows:
            row_cells = [cell.text.strip() for cell in row.cells if cell.text.strip()]
            row_text = " | ".join(dict.fromkeys(row_cells))
            if row_text and row_text not in seen:
                lines.append(row_text)
                seen.add(row_text)

    extracted = "\n".join(lines)
    if not extracted.strip():
        raise ResumeParseError("No extractable text found in DOCX file.")
    return extracted


def _extract_contact_info(text: str) -> dict:
    """Extract contact metadata (email, phone, LinkedIn, GitHub, name) locally."""
    contact = {
        "email": "",
        "phone": "",
        "linkedin": "",
        "github": "",
        "name": "",
    }
    if not text or not text.strip():
        return contact

    email_match = re.search(r"[\w.+-]+@[\w-]+\.[\w.-]+", text)
    if email_match:
        contact["email"] = email_match.group(0)

    phone_match = re.search(
        r"(?:\+?\d{1,3}[-.\s]?)?(?:\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}|\d{5}[-.\s]?\d{5})",
        text,
    )
    if phone_match:
        contact["phone"] = phone_match.group(0)

    linkedin_match = re.search(
        r"(?:linkedin\.com/in/|linkedin:\s*)([\w-]+)", text, re.IGNORECASE
    )
    if linkedin_match:
        contact["linkedin"] = linkedin_match.group(0)

    github_match = re.search(
        r"(?:github\.com/|github:\s*)([\w-]+)", text, re.IGNORECASE
    )
    if github_match:
        contact["github"] = github_match.group(0)

    first_line = text.strip().split("\n")[0].strip()
    if 1 < len(first_line) < 60 and not re.search(r"@|http|\.com|\d{3,}", first_line):
        contact["name"] = first_line

    return contact


def _detect_sections(text: str) -> dict:
    """Detect and extract resume sections based on header patterns."""
    sections = {}
    text_lower = text.lower()

    header_positions = []
    for section_name, pattern in RESUME_SECTION_PATTERNS.items():
        for match in re.finditer(
            r"(?:^|\n)\s*" + pattern + r"\s*[:\-]?\s*(?:\n|$)",
            text_lower,
            re.MULTILINE | re.IGNORECASE,
        ):
            header_positions.append((match.start(), match.end(), section_name))

    if not header_positions:
        sections["full"] = text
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

    first_header_start = header_positions[0][0]
    preamble = text[:first_header_start].strip()
    if preamble and "summary" not in sections:
        sections["header"] = preamble

    return sections


def get_skills_text(parsed_resume: dict) -> str:
    """Extract the skills section text from a parsed resume."""
    return parsed_resume.get("sections", {}).get("skills", "")


def get_experience_text(parsed_resume: dict) -> str:
    """Extract the experience section text, falling back to full text."""
    sections = parsed_resume.get("sections", {})
    return sections.get("experience", sections.get("full", ""))


def get_education_text(parsed_resume: dict) -> str:
    """Extract the education section text from a parsed resume."""
    return parsed_resume.get("sections", {}).get("education", "")


def check_section_completeness(parsed_resume: dict) -> dict:
    """Check which standard resume sections are present."""
    expected = ["summary", "experience", "education", "skills"]
    sections_found = parsed_resume.get("section_names_found", [])
    has_summary = "summary" in sections_found or "header" in sections_found

    flags = {
        "summary": has_summary,
        "experience": "experience" in sections_found,
        "education": "education" in sections_found,
        "skills": "skills" in sections_found,
    }
    score = sum(1 for v in flags.values() if v) / len(expected)
    missing = [s for s in expected if not flags[s]]

    return {
        **flags,
        "score": score,
        "missing": missing,
    }
