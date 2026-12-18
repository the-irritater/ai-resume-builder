"""
keyword_extractor.py — Local NLP keyword extraction from job descriptions.

Combines:
1. Curated skill dictionary matching (boundary-safe)
2. N-gram frequency analysis
3. Regex / optional spaCy noun phrase extraction
4. Education and experience pattern extraction
"""

import re
import sys
from collections import Counter
from pathlib import Path

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

from utils import (  # noqa: E402
    extract_education_requirements,
    extract_years_experience,
    get_verb_forms,
    keyword_in_text,
    load_all_dictionaries,
    normalize_for_matching,
)


def extract_keywords(text: str, top_n: int = 30) -> dict:
    """
    Extract and categorize keywords from a job description locally.
    """
    if not text or not text.strip():
        return _empty_result()

    dictionaries = load_all_dictionaries()
    dict_keywords = _extract_by_dictionary(text, dictionaries)
    ngram_keywords = _extract_by_ngrams(text, top_n=top_n)
    education = extract_education_requirements(text)
    experience = extract_years_experience(text)
    noun_phrases = _extract_noun_phrases(text)

    result = _combine_results(dict_keywords, ngram_keywords, noun_phrases)
    result["education"] = education
    result["experience"] = experience

    all_kw = set()
    for key in ["technical_skills", "soft_skills", "tools_platforms", "action_verbs"]:
        all_kw.update(result.get(key, []))
    all_kw.update(result.get("other_keywords", []))
    result["all_keywords"] = sorted(all_kw)

    return result


def _empty_result() -> dict:
    """Return an empty keyword result structure."""
    return {
        "technical_skills": [],
        "soft_skills": [],
        "tools_platforms": [],
        "action_verbs": [],
        "education": [],
        "experience": [],
        "other_keywords": [],
        "all_keywords": [],
    }


def _extract_by_dictionary(text: str, dictionaries: dict) -> dict:
    """Match cleaned text against skill dictionaries using boundary-safe regex."""
    text_lower = normalize_for_matching(text)
    result = {}

    for category, skills_set in dictionaries.items():
        matched = []
        for skill in sorted(skills_set, key=len, reverse=True):
            if category == "action_verbs":
                if any(keyword_in_text(form, text_lower) for form in get_verb_forms(skill)):
                    matched.append(skill)
            elif keyword_in_text(skill, text_lower):
                matched.append(skill)
        result[category] = sorted(set(matched))

    return result


def _extract_by_ngrams(text: str, top_n: int = 30) -> list[str]:
    """Extract notable unigrams, bigrams, and trigrams excluding stopwords."""
    stopwords = {
        "the", "a", "an", "and", "or", "but", "in", "on", "at", "to",
        "for", "of", "with", "by", "from", "is", "are", "was", "were",
        "be", "been", "being", "have", "has", "had", "do", "does", "did",
        "will", "would", "could", "should", "may", "might", "can", "shall",
        "this", "that", "these", "those", "i", "you", "he", "she", "it",
        "we", "they", "me", "him", "her", "us", "them", "my", "your",
        "his", "its", "our", "their", "what", "which", "who", "whom",
        "when", "where", "why", "how", "all", "each", "every", "both",
        "few", "more", "most", "other", "some", "such", "no", "nor",
        "not", "only", "own", "same", "so", "than", "too", "very",
        "just", "about", "above", "after", "again", "also", "as",
        "because", "before", "between", "into", "through", "during",
        "if", "then", "once", "here", "there", "any", "up", "out",
        "off", "over", "under", "further", "etc", "including",
        "role", "position", "job", "candidate", "company", "team",
        "work", "working", "join", "looking", "seeking", "apply",
        "opportunity", "able", "ability", "strong", "excellent",
        "minimum", "required", "preferred", "plus", "must",
        "experience", "years", "year", "new", "well",
    }

    words = re.findall(r"\b[a-z][a-z+#./-]{1,}\b", text.lower())
    words = [w for w in words if w not in stopwords and len(w) > 1]

    unigram_counts = Counter(words)
    bigrams = [f"{words[i]} {words[i + 1]}" for i in range(len(words) - 1)]
    bigram_counts = Counter(bigrams)
    trigrams = [f"{words[i]} {words[i + 1]} {words[i + 2]}" for i in range(len(words) - 2)]
    trigram_counts = Counter(trigrams)

    all_terms = []
    for term, _ in unigram_counts.most_common(top_n * 2):
        all_terms.append(term)
    for term, _ in bigram_counts.most_common(top_n):
        all_terms.append(term)
    for term, _ in trigram_counts.most_common(max(1, top_n // 2)):
        all_terms.append(term)

    return all_terms[:top_n]


def _extract_noun_phrases(text: str) -> list[str]:
    """Extract noun phrases using spaCy if available, else regex fallback."""
    try:
        import spacy

        try:
            nlp = spacy.load("en_core_web_sm")
        except OSError:
            return _extract_noun_phrases_regex(text)

        doc = nlp(text[:100000])
        phrases = set()
        for chunk in doc.noun_chunks:
            phrase = chunk.text.lower().strip()
            if 2 < len(phrase) < 50 and len(phrase.split()) <= 4:
                phrase = re.sub(r"^(?:the|a|an|our|their|your)\s+", "", phrase)
                if phrase:
                    phrases.add(phrase)

        for ent in doc.ents:
            if ent.label_ in ("ORG", "PRODUCT", "WORK_OF_ART", "LAW"):
                phrases.add(ent.text.lower().strip())

        return sorted(phrases)
    except ImportError:
        return _extract_noun_phrases_regex(text)


def _extract_noun_phrases_regex(text: str) -> list[str]:
    """Lightweight regex noun-phrase fallback requiring no external models."""
    pattern = r"\b(?:[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)\b"
    tech_pattern = r"\b(?:[A-Z][A-Za-z]*(?:\s+[A-Z][A-Za-z]*)*)\b"

    all_phrases = set()
    for phrase in re.findall(pattern, text) + re.findall(tech_pattern, text):
        phrase = phrase.strip()
        if 2 < len(phrase) < 50:
            all_phrases.add(phrase.lower())

    return sorted(all_phrases)


def _combine_results(
    dict_keywords: dict,
    ngram_keywords: list[str],
    noun_phrases: list[str],
) -> dict:
    """Merge dictionary categories with uncategorized n-grams and noun phrases."""
    result = {
        "technical_skills": list(dict_keywords.get("technical_skills", [])),
        "soft_skills": list(dict_keywords.get("soft_skills", [])),
        "tools_platforms": list(dict_keywords.get("tools_platforms", [])),
        "action_verbs": list(dict_keywords.get("action_verbs", [])),
    }

    categorized = set()
    for kw_list in result.values():
        categorized.update(k.lower() for k in kw_list)

    other = set()
    for kw in ngram_keywords + noun_phrases:
        kw_lower = kw.lower()
        if kw_lower not in categorized and len(kw_lower) > 2:
            other.add(kw_lower)

    result["other_keywords"] = sorted(other)[:30]
    return result


def get_required_vs_preferred(text: str, keywords: dict) -> dict:
    """
    Classify extracted skill/tool/soft-skill keywords into 'required' vs
    'preferred' based on JD section structure.
    """
    text_lower = normalize_for_matching(text)
    preferred_patterns = [
        r"preferred\s+qualifications?",
        r"nice\s+to\s+have",
        r"bonus\s+(?:skills|qualifications)",
        r"desired\s+(?:skills|qualifications)",
    ]

    preferred_start = len(text_lower)
    for pattern in preferred_patterns:
        match = re.search(pattern, text_lower)
        if match and match.start() < preferred_start:
            preferred_start = match.start()

    required_text = text_lower[:preferred_start]
    preferred_text = text_lower[preferred_start:] if preferred_start < len(text_lower) else ""

    required_kw = []
    preferred_kw = []

    target_keywords = set()
    for cat in ("technical_skills", "tools_platforms", "soft_skills"):
        target_keywords.update(keywords.get(cat, []))

    for kw in sorted(target_keywords):
        if keyword_in_text(kw, required_text):
            required_kw.append(kw)
        elif keyword_in_text(kw, preferred_text):
            preferred_kw.append(kw)
        else:
            required_kw.append(kw)

    return {
        "required": required_kw,
        "preferred": preferred_kw,
    }
