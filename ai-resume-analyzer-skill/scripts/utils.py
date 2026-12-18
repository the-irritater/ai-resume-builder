"""
utils.py — Shared utilities for text cleaning, normalization, PII redaction,
and skill dictionary loading.
"""

import json
import re
from pathlib import Path


SKILL_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = SKILL_ROOT / "data"
SKILL_DICT_DIR = DATA_DIR / "skill_dictionaries"


def get_skill_root() -> Path:
    """Return the absolute path to the skill root directory."""
    return SKILL_ROOT


def clean_text(text: str) -> str:
    """
    Clean raw text by removing HTML tags, normalizing whitespace,
    and stripping non-essential special characters while preserving
    technology-relevant symbols (e.g., #, +, /).
    """
    if not text or not isinstance(text, str):
        return ""

    text = re.sub(r"<[^>]+>", " ", text)
    text = re.sub(r"http[s]?://\S+", "", text)
    text = text.encode("ascii", errors="ignore").decode("ascii")
    text = re.sub(r"[•●■◆▪►‣⁃]", "\n", text)
    text = re.sub(r"[^\w\s\-\+\#\./,;:()\'\"&@]", " ", text)
    text = re.sub(r"[^\S\n]+", " ", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def normalize_for_matching(text: str) -> str:
    """Lowercase and normalize whitespace for dictionary and keyword matching."""
    if not text or not isinstance(text, str):
        return ""
    text = text.lower().strip()
    text = re.sub(r"'s\b", "", text)
    text = re.sub(r"\s+", " ", text)
    return text


def keyword_in_text(keyword: str, text_lower: str) -> bool:
    """
    Check whether a keyword appears in lowercased text using word-character
    boundaries so short or symbolic terms (e.g., 'r', 'c++', 'c#', 'java')
    do not produce substring false positives (e.g., 'java' inside 'javascript').
    """
    if not keyword or not text_lower:
        return False
    kw_lower = keyword.lower().strip()
    if not kw_lower:
        return False
    pattern = r"(?<!\w)" + re.escape(kw_lower) + r"(?!\w)"
    return re.search(pattern, text_lower) is not None


def get_verb_forms(verb: str) -> list[str]:
    """Generate common verb inflections from either base or past-tense verbs."""
    v = verb.lower().strip()
    forms = [v]
    if v.endswith("ied") and len(v) > 4:
        stem = v[:-3]
        forms.extend([stem + "y", stem + "ies", stem + "ying"])
    elif v.endswith("ed") and len(v) > 3:
        stem = v[:-2]
        stem_e = v[:-1]
        forms.extend([stem, stem_e, stem + "ing", stem + "s", stem_e + "s"])
        if len(stem) >= 2 and stem[-1] == stem[-2]:
            short_stem = stem[:-1]
            forms.extend([short_stem, short_stem + "ing", short_stem + "s"])
    elif v.endswith("e"):
        forms.extend([v + "d", v[:-1] + "ing", v + "s"])
    elif v.endswith("y"):
        forms.extend([v[:-1] + "ied", v + "ing", v[:-1] + "ies"])
    else:
        forms.extend([v + "ed", v + "ing", v + "s"])
    return list(dict.fromkeys(forms))


def redact_pii(text: str, contact_info: dict | None = None) -> str:
    """
    Mask common personally identifiable information (email, phone, LinkedIn,
    GitHub, and optional candidate name) in text for privacy-safe output.
    """
    if not text:
        return ""

    redacted = text
    redacted = re.sub(r"[\w.+-]+@[\w-]+\.[\w.-]+", "[REDACTED_EMAIL]", redacted)
    redacted = re.sub(
        r"(?:\+?\d{1,3}[-.\s]?)?(?:\(?\d{3}\)?[-.\s]?\d{3}[-.\s]?\d{4}|\d{5}[-.\s]?\d{5})",
        "[REDACTED_PHONE]",
        redacted,
    )
    redacted = re.sub(
        r"(?:https?://)?(?:www\.)?linkedin\.com/in/[\w-]+/?",
        "[REDACTED_LINKEDIN]",
        redacted,
        flags=re.IGNORECASE,
    )
    redacted = re.sub(
        r"(?:https?://)?(?:www\.)?github\.com/[\w-]+/?",
        "[REDACTED_GITHUB]",
        redacted,
        flags=re.IGNORECASE,
    )

    if contact_info and contact_info.get("name"):
        name = contact_info["name"].strip()
        if len(name) >= 3:
            redacted = re.sub(re.escape(name), "[REDACTED_NAME]", redacted, flags=re.IGNORECASE)

    return redacted


def redact_contact_info(contact_info: dict) -> dict:
    """Return a copy of extracted contact_info with all PII values masked."""
    if not contact_info:
        return {}
    return {
        k: ("[REDACTED]" if v else "")
        for k, v in contact_info.items()
    }


def extract_sentences(text: str) -> list[str]:
    """Split text into individual sentences longer than 10 characters."""
    if not text:
        return []
    sentences = re.split(r"[.!?]\s+|\n", text)
    return [s.strip() for s in sentences if s.strip() and len(s.strip()) > 10]


def load_skill_dictionary(filename: str) -> dict:
    """Load a skill dictionary JSON file from data/skill_dictionaries."""
    filepath = SKILL_DICT_DIR / filename
    if not filepath.exists():
        raise FileNotFoundError(f"Skill dictionary not found: {filepath}")
    with open(filepath, "r", encoding="utf-8") as f:
        return json.load(f)


def get_all_skills_flat(dictionary: dict) -> set[str]:
    """Flatten a nested skill dictionary into a lowercase set of skills."""
    skills = set()
    for _, skill_list in dictionary.items():
        if isinstance(skill_list, list):
            skills.update(s.lower() for s in skill_list)
        elif isinstance(skill_list, dict):
            for sub_list in skill_list.values():
                if isinstance(sub_list, list):
                    skills.update(s.lower() for s in sub_list)
    return skills


def load_all_dictionaries() -> dict[str, set[str]]:
    """Load all skill dictionaries and return a dict of flat lowercase sets."""
    result = {}
    for filename in [
        "technical_skills.json",
        "soft_skills.json",
        "tools_platforms.json",
        "action_verbs.json",
    ]:
        key = filename.replace(".json", "")
        try:
            raw = load_skill_dictionary(filename)
            result[key] = get_all_skills_flat(raw)
        except FileNotFoundError:
            result[key] = set()
    return result


def extract_years_experience(text: str) -> list[dict]:
    """Extract experience statements like '3+ years' or '2-5 years' from text."""
    if not text:
        return []
    patterns = [
        r"(\d+)\+?\s*(?:years?|yrs?)\s+(?:of\s+)?(?:experience|exp)",
        r"(\d+)\s*-\s*(\d+)\s*(?:years?|yrs?)",
        r"(?:at\s+least|minimum)\s+(\d+)\s+(?:years?|yrs?)",
    ]
    results = []
    text_lower = text.lower()
    for pattern in patterns:
        for match in re.finditer(pattern, text_lower):
            start = max(0, match.start() - 50)
            end = min(len(text_lower), match.end() + 50)
            context = text_lower[start:end].strip()
            results.append(
                {
                    "text": match.group(0),
                    "min_years": int(match.group(1)),
                    "context": context,
                }
            )
    return results


def extract_education_requirements(text: str) -> list[str]:
    """Extract education-related degree mentions from text."""
    if not text:
        return []
    patterns = [
        r"(?:bachelor'?s?|master'?s?|phd|doctorate|associate'?s?)\s*(?:degree)?\s*(?:in\s+[\w\s,/&]+)?",
        r"(?:b\.?s\.?|m\.?s\.?|b\.?a\.?|m\.?b\.?a\.?|ph\.?d\.?)\s*(?:in\s+[\w\s,/&]+)?",
    ]
    results = []
    text_lower = text.lower()
    for pattern in patterns:
        for match in re.finditer(pattern, text_lower):
            requirement = match.group(0).strip()
            if len(requirement) > 5:
                results.append(requirement)
    return sorted(set(results))
