"""
keyword_extractor.py — NLP keyword extraction from job descriptions.

Provides multiple extraction methods:
1. TF-IDF based extraction (fast, interpretable)
2. Noun phrase extraction using spaCy
3. Named entity recognition
4. Skill dictionary matching
5. N-gram frequency analysis

Combines results from multiple methods for comprehensive keyword coverage.
"""

import re
from collections import Counter

from src.utils import (
    normalize_for_matching,
    load_all_dictionaries,
    extract_years_experience,
    extract_education_requirements,
)


def extract_keywords(text: str, top_n: int = 30) -> dict:
    """
    Extract and categorize keywords from a job description using
    multiple NLP approaches combined.

    This is the main entry point for keyword extraction.

    Args:
        text: Cleaned JD text.
        top_n: Maximum number of keywords per method.

    Returns:
        Dictionary with categorized keywords:
            - technical_skills: list[str]
            - soft_skills: list[str]
            - tools_platforms: list[str]
            - action_verbs: list[str]
            - education: list[str]
            - experience: list[dict]
            - other_keywords: list[str]
            - all_keywords: list[str] (deduplicated union)
    """
    if not text:
        return _empty_result()

    # Load skill dictionaries
    dictionaries = load_all_dictionaries()

    # Method 1: Dictionary-based extraction (most reliable)
    dict_keywords = _extract_by_dictionary(text, dictionaries)

    # Method 2: N-gram frequency extraction (catches what dictionaries miss)
    ngram_keywords = _extract_by_ngrams(text, top_n=top_n)

    # Method 3: Pattern-based extraction for structured info
    education = extract_education_requirements(text)
    experience = extract_years_experience(text)

    # Method 4: Noun phrase extraction (spaCy-based, with fallback)
    noun_phrases = _extract_noun_phrases(text)

    # Combine and deduplicate
    result = _combine_results(dict_keywords, ngram_keywords, noun_phrases)
    result['education'] = education
    result['experience'] = experience

    # Build flat list of all keywords
    all_kw = set()
    for key in ['technical_skills', 'soft_skills', 'tools_platforms', 'action_verbs']:
        all_kw.update(result.get(key, []))
    all_kw.update(result.get('other_keywords', []))
    result['all_keywords'] = sorted(all_kw)

    return result


def _empty_result() -> dict:
    """Return an empty keyword result structure."""
    return {
        'technical_skills': [],
        'soft_skills': [],
        'tools_platforms': [],
        'action_verbs': [],
        'education': [],
        'experience': [],
        'other_keywords': [],
        'all_keywords': [],
    }


# ---------------------------------------------------------------------------
# Method 1: Dictionary-based matching
# ---------------------------------------------------------------------------

def _extract_by_dictionary(text: str, dictionaries: dict) -> dict:
    """
    Match text against predefined skill dictionaries.

    Args:
        text: Cleaned JD text.
        dictionaries: Dict from load_all_dictionaries().

    Returns:
        Dict with matched skills per category.
    """
    text_lower = normalize_for_matching(text)

    result = {}
    for category, skills_set in dictionaries.items():
        matched = []
        for skill in sorted(skills_set, key=len, reverse=True):
            # Use word boundary matching for short skills to avoid false positives
            if len(skill) <= 3:
                pattern = r'\b' + re.escape(skill) + r'\b'
                if re.search(pattern, text_lower):
                    matched.append(skill)
            else:
                if skill in text_lower:
                    matched.append(skill)
        result[category] = sorted(set(matched))

    return result


# ---------------------------------------------------------------------------
# Method 2: N-gram frequency analysis
# ---------------------------------------------------------------------------

def _extract_by_ngrams(text: str, top_n: int = 30) -> list[str]:
    """
    Extract important terms using n-gram frequency analysis.

    Filters out common stopwords and focuses on domain-relevant terms
    that appear with notable frequency.

    Args:
        text: Cleaned JD text.
        top_n: Number of top keywords to extract.

    Returns:
        List of extracted keyword strings.
    """
    STOPWORDS = {
        'the', 'a', 'an', 'and', 'or', 'but', 'in', 'on', 'at', 'to',
        'for', 'of', 'with', 'by', 'from', 'is', 'are', 'was', 'were',
        'be', 'been', 'being', 'have', 'has', 'had', 'do', 'does', 'did',
        'will', 'would', 'could', 'should', 'may', 'might', 'can', 'shall',
        'this', 'that', 'these', 'those', 'i', 'you', 'he', 'she', 'it',
        'we', 'they', 'me', 'him', 'her', 'us', 'them', 'my', 'your',
        'his', 'its', 'our', 'their', 'what', 'which', 'who', 'whom',
        'when', 'where', 'why', 'how', 'all', 'each', 'every', 'both',
        'few', 'more', 'most', 'other', 'some', 'such', 'no', 'nor',
        'not', 'only', 'own', 'same', 'so', 'than', 'too', 'very',
        'just', 'about', 'above', 'after', 'again', 'also', 'as',
        'because', 'before', 'between', 'into', 'through', 'during',
        'if', 'then', 'once', 'here', 'there', 'any', 'up', 'out',
        'off', 'over', 'under', 'further', 'etc', 'including',
        'role', 'position', 'job', 'candidate', 'company', 'team',
        'work', 'working', 'join', 'looking', 'seeking', 'apply',
        'opportunity', 'able', 'ability', 'strong', 'excellent',
        'minimum', 'required', 'preferred', 'plus', 'must',
        'experience', 'years', 'year', 'new', 'well',
    }

    text_lower = text.lower()
    # Tokenize
    words = re.findall(r'\b[a-z][a-z+#./-]{1,}\b', text_lower)
    words = [w for w in words if w not in STOPWORDS and len(w) > 1]

    # Unigrams
    unigram_counts = Counter(words)

    # Bigrams
    bigrams = [f"{words[i]} {words[i+1]}" for i in range(len(words) - 1)]
    bigram_counts = Counter(bigrams)

    # Trigrams
    trigrams = [f"{words[i]} {words[i+1]} {words[i+2]}" for i in range(len(words) - 2)]
    trigram_counts = Counter(trigrams)

    # Combine and rank
    all_terms = []
    for term, count in unigram_counts.most_common(top_n * 2):
        if count >= 1:
            all_terms.append(term)
    for term, count in bigram_counts.most_common(top_n):
        if count >= 1:
            all_terms.append(term)
    for term, count in trigram_counts.most_common(top_n // 2):
        if count >= 1:
            all_terms.append(term)

    return all_terms[:top_n]


# ---------------------------------------------------------------------------
# Method 3: Noun phrase extraction (spaCy)
# ---------------------------------------------------------------------------

def _extract_noun_phrases(text: str) -> list[str]:
    """
    Extract noun phrases using spaCy NLP pipeline.
    Falls back to regex-based extraction if spaCy is not available.

    Args:
        text: Cleaned JD text.

    Returns:
        List of noun phrase strings.
    """
    try:
        import spacy
        try:
            nlp = spacy.load("en_core_web_sm")
        except OSError:
            # Model not downloaded — use fallback
            return _extract_noun_phrases_regex(text)

        doc = nlp(text[:100000])  # Limit text length for performance

        phrases = set()
        for chunk in doc.noun_chunks:
            phrase = chunk.text.lower().strip()
            # Filter out very short or very long phrases
            if 2 < len(phrase) < 50 and len(phrase.split()) <= 4:
                # Remove leading articles
                phrase = re.sub(r'^(?:the|a|an|our|their|your)\s+', '', phrase)
                if phrase:
                    phrases.add(phrase)

        # Also extract named entities
        for ent in doc.ents:
            if ent.label_ in ('ORG', 'PRODUCT', 'WORK_OF_ART', 'LAW'):
                phrases.add(ent.text.lower().strip())

        return sorted(phrases)

    except ImportError:
        return _extract_noun_phrases_regex(text)


def _extract_noun_phrases_regex(text: str) -> list[str]:
    """
    Fallback noun phrase extraction using regex patterns.
    Less accurate than spaCy but requires no dependencies.

    Args:
        text: Cleaned JD text.

    Returns:
        List of extracted phrases.
    """
    # Match capitalized multi-word phrases (likely proper nouns / tools)
    pattern = r'\b(?:[A-Z][a-z]+(?:\s+[A-Z][a-z]+)*)\b'
    matches = re.findall(pattern, text)

    # Also match common tech patterns
    tech_pattern = r'\b(?:[A-Z][A-Za-z]*(?:\s+[A-Z][A-Za-z]*)*)\b'
    tech_matches = re.findall(tech_pattern, text)

    all_phrases = set()
    for phrase in matches + tech_matches:
        phrase = phrase.strip()
        if 2 < len(phrase) < 50:
            all_phrases.add(phrase.lower())

    return sorted(all_phrases)


# ---------------------------------------------------------------------------
# Combine results
# ---------------------------------------------------------------------------

def _combine_results(
    dict_keywords: dict,
    ngram_keywords: list[str],
    noun_phrases: list[str]
) -> dict:
    """
    Merge results from different extraction methods into a unified output.

    Dictionary-matched keywords get assigned to their proper category.
    Remaining ngram/noun-phrase keywords go into 'other_keywords'.

    Args:
        dict_keywords: Results from dictionary matching.
        ngram_keywords: Results from n-gram analysis.
        noun_phrases: Results from noun phrase extraction.

    Returns:
        Combined categorized keyword dictionary.
    """
    result = {
        'technical_skills': list(dict_keywords.get('technical_skills', [])),
        'soft_skills': list(dict_keywords.get('soft_skills', [])),
        'tools_platforms': list(dict_keywords.get('tools_platforms', [])),
        'action_verbs': list(dict_keywords.get('action_verbs', [])),
    }

    # Collect all already-categorized keywords
    categorized = set()
    for kw_list in result.values():
        categorized.update(k.lower() for k in kw_list)

    # Add uncategorized keywords from ngrams and noun phrases
    other = set()
    for kw in ngram_keywords + noun_phrases:
        kw_lower = kw.lower()
        if kw_lower not in categorized and len(kw_lower) > 2:
            other.add(kw_lower)

    result['other_keywords'] = sorted(other)[:30]  # Limit

    return result


def get_required_vs_preferred(text: str, keywords: dict) -> dict:
    """
    Attempt to separate keywords into 'required' and 'preferred' based
    on their position relative to section headers in the JD.

    Args:
        text: Full JD text.
        keywords: Output from extract_keywords().

    Returns:
        Dict with 'required' and 'preferred' lists.
    """
    text_lower = text.lower()

    # Find the "preferred" section start
    preferred_patterns = [
        r'preferred\s+qualifications?',
        r'nice\s+to\s+have',
        r'bonus\s+(?:skills|qualifications)',
        r'desired\s+(?:skills|qualifications)',
    ]

    preferred_start = len(text_lower)  # Default: everything is required
    for pattern in preferred_patterns:
        match = re.search(pattern, text_lower)
        if match and match.start() < preferred_start:
            preferred_start = match.start()

    required_text = text_lower[:preferred_start]
    preferred_text = text_lower[preferred_start:] if preferred_start < len(text_lower) else ""

    required_kw = []
    preferred_kw = []

    for kw in keywords.get('all_keywords', []):
        kw_lower = kw.lower()
        if kw_lower in required_text:
            required_kw.append(kw)
        elif kw_lower in preferred_text:
            preferred_kw.append(kw)
        else:
            required_kw.append(kw)  # Default to required

    return {
        'required': required_kw,
        'preferred': preferred_kw,
    }
