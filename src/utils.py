"""
utils.py — Shared utilities for text cleaning, normalization, and data loading.

This module provides common text processing functions used across the entire
AI Resume Builder pipeline, from ingesting raw JD/resume text to preparing
it for NLP analysis.
"""

import re
import json
import os
from pathlib import Path


# ---------------------------------------------------------------------------
# Path helpers
# ---------------------------------------------------------------------------

PROJECT_ROOT = Path(__file__).resolve().parent.parent
DATA_DIR = PROJECT_ROOT / "data"
SKILL_DICT_DIR = DATA_DIR / "skill_dictionaries"
OUTPUT_DIR = PROJECT_ROOT / "outputs"


def get_project_root() -> Path:
    """Return the absolute path to the project root directory."""
    return PROJECT_ROOT


# ---------------------------------------------------------------------------
# Text cleaning
# ---------------------------------------------------------------------------

def clean_text(text: str) -> str:
    """
    Clean raw text by removing HTML tags, normalizing whitespace,
    and stripping non-essential special characters while preserving
    technology-relevant symbols (e.g., #, +, /).

    Args:
        text: Raw input text (could contain HTML, extra spaces, etc.)

    Returns:
        Cleaned text string ready for NLP processing.
    """
    if not text or not isinstance(text, str):
        return ""

    # Remove HTML tags
    text = re.sub(r'<[^>]+>', ' ', text)

    # Remove URLs
    text = re.sub(r'http[s]?://\S+', '', text)

    # Remove email addresses (preserve for resume parsing separately)
    # text = re.sub(r'\S+@\S+\.\S+', '', text)

    # Normalize unicode characters
    text = text.encode('ascii', errors='ignore').decode('ascii')

    # Replace bullet-point characters with newlines
    text = re.sub(r'[•●■◆▪►‣⁃]', '\n', text)

    # Keep alphanumeric, standard punctuation, and tech symbols (+, #, /, .)
    text = re.sub(r'[^\w\s\-\+\#\./,;:()\'\"&@]', ' ', text)

    # Normalize whitespace (but preserve newlines for section detection)
    text = re.sub(r'[^\S\n]+', ' ', text)

    # Collapse multiple newlines
    text = re.sub(r'\n{3,}', '\n\n', text)

    return text.strip()


def normalize_for_matching(text: str) -> str:
    """
    Aggressively normalize text for keyword matching purposes.
    Lowercases, strips extra whitespace, removes most punctuation.

    Args:
        text: Cleaned text.

    Returns:
        Lowercase, stripped text suitable for dictionary lookups.
    """
    if not text:
        return ""
    text = text.lower().strip()
    # Remove possessives
    text = re.sub(r"'s\b", "", text)
    # Collapse whitespace
    text = re.sub(r'\s+', ' ', text)
    return text


def extract_sentences(text: str) -> list[str]:
    """
    Split text into individual sentences.

    Args:
        text: Input text.

    Returns:
        List of sentence strings.
    """
    # Split on common sentence delimiters
    sentences = re.split(r'[.!?]\s+|\n', text)
    return [s.strip() for s in sentences if s.strip() and len(s.strip()) > 10]


# ---------------------------------------------------------------------------
# Skill dictionary loading
# ---------------------------------------------------------------------------

def load_skill_dictionary(filename: str) -> dict:
    """
    Load a skill dictionary JSON file from the data/skill_dictionaries directory.

    Args:
        filename: Name of the JSON file (e.g., 'technical_skills.json').

    Returns:
        Dictionary with category keys and lists of skills as values.
    """
    filepath = SKILL_DICT_DIR / filename
    if not filepath.exists():
        raise FileNotFoundError(f"Skill dictionary not found: {filepath}")
    with open(filepath, 'r', encoding='utf-8') as f:
        return json.load(f)


def get_all_skills_flat(dictionary: dict) -> set[str]:
    """
    Flatten a nested skill dictionary into a single set of lowercase skills.

    Args:
        dictionary: Nested dict with category -> list[str] structure.

    Returns:
        Set of all skills (lowercased).
    """
    skills = set()
    for category, skill_list in dictionary.items():
        if isinstance(skill_list, list):
            skills.update(s.lower() for s in skill_list)
        elif isinstance(skill_list, dict):
            # Handle nested dicts (e.g., action_verbs -> category -> list)
            for sub_list in skill_list.values():
                if isinstance(sub_list, list):
                    skills.update(s.lower() for s in sub_list)
    return skills


def load_all_dictionaries() -> dict[str, set[str]]:
    """
    Load all skill dictionaries and return as a dict of flat sets.

    Returns:
        Dict with keys: 'technical_skills', 'soft_skills',
        'tools_platforms', 'action_verbs'
    """
    result = {}
    for filename in ['technical_skills.json', 'soft_skills.json',
                     'tools_platforms.json', 'action_verbs.json']:
        key = filename.replace('.json', '')
        try:
            raw = load_skill_dictionary(filename)
            result[key] = get_all_skills_flat(raw)
        except FileNotFoundError:
            result[key] = set()
    return result


# ---------------------------------------------------------------------------
# Experience parsing helpers
# ---------------------------------------------------------------------------

def extract_years_experience(text: str) -> list[dict]:
    """
    Extract experience requirements like '3+ years' or '2-5 years' from text.

    Args:
        text: Input text.

    Returns:
        List of dicts with 'text', 'min_years', and 'context' keys.
    """
    patterns = [
        r'(\d+)\+?\s*(?:years?|yrs?)\s+(?:of\s+)?(?:experience|exp)',
        r'(\d+)\s*-\s*(\d+)\s*(?:years?|yrs?)',
        r'(?:at\s+least|minimum)\s+(\d+)\s+(?:years?|yrs?)',
    ]
    results = []
    text_lower = text.lower()
    for pattern in patterns:
        for match in re.finditer(pattern, text_lower):
            # Get surrounding context (50 chars each side)
            start = max(0, match.start() - 50)
            end = min(len(text_lower), match.end() + 50)
            context = text_lower[start:end].strip()

            min_years = int(match.group(1))
            results.append({
                'text': match.group(0),
                'min_years': min_years,
                'context': context,
            })
    return results


def extract_education_requirements(text: str) -> list[str]:
    """
    Extract education-related requirements from text.

    Args:
        text: Input text.

    Returns:
        List of education requirement strings.
    """
    patterns = [
        r"(?:bachelor'?s?|master'?s?|phd|doctorate|associate'?s?)\s*(?:degree)?\s*(?:in\s+[\w\s,/&]+)?",
        r"(?:b\.?s\.?|m\.?s\.?|b\.?a\.?|m\.?b\.?a\.?|ph\.?d\.?)\s*(?:in\s+[\w\s,/&]+)?",
    ]
    results = []
    text_lower = text.lower()
    for pattern in patterns:
        for match in re.finditer(pattern, text_lower):
            requirement = match.group(0).strip()
            if len(requirement) > 5:  # Filter noise
                results.append(requirement)
    return list(set(results))
