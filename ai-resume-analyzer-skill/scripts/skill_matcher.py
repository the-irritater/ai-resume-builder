"""
skill_matcher.py — Compare JD keywords against resume content.

Supports:
1. Boundary-safe exact matching (handles symbols like c++, c#, and short terms like r)
2. Fuzzy matching via rapidfuzz (for minor spelling/formatting variants)
3. Optional semantic matching via sentence-transformers (disabled by default for speed)
"""

import re
import sys
from pathlib import Path

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

from keyword_extractor import get_required_vs_preferred  # noqa: E402
from utils import get_verb_forms, keyword_in_text, normalize_for_matching  # noqa: E402


def match_keywords(
    jd_keywords: dict,
    resume_text: str,
    jd_text: str = "",
    fuzzy_threshold: int = 82,
    semantic_threshold: float = 0.55,
    use_semantic: bool = False,
) -> dict:
    """
    Compare extracted JD keywords against resume text and compute skill-gap metrics.
    """
    resume_lower = normalize_for_matching(resume_text)

    matched = []
    missing = []
    partial = []

    categories_to_match = ["technical_skills", "soft_skills", "tools_platforms"]
    category_stats = {}

    for category in categories_to_match:
        keywords_list = jd_keywords.get(category, [])
        cat_matched = 0.0
        cat_total = len(keywords_list)

        for keyword in keywords_list:
            match_result = _match_single_keyword(keyword, resume_lower, fuzzy_threshold)
            if match_result["type"] == "exact":
                matched.append((keyword, category, "exact"))
                cat_matched += 1.0
            elif match_result["type"] == "fuzzy":
                partial.append(
                    (
                        keyword,
                        category,
                        match_result["matched_to"],
                        match_result["score"],
                    )
                )
                cat_matched += 0.5
            else:
                missing.append((keyword, category))

        category_stats[category] = {
            "total": cat_total,
            "matched": cat_matched,
            "rate": cat_matched / max(cat_total, 1),
        }

    jd_verbs = set(jd_keywords.get("action_verbs", []))
    resume_verbs = _find_action_verbs_in_text(resume_lower, jd_verbs)
    verb_match_rate = len(resume_verbs) / max(len(jd_verbs), 1)

    category_stats["action_verbs"] = {
        "total": len(jd_verbs),
        "matched": len(resume_verbs),
        "rate": verb_match_rate,
    }

    if use_semantic and missing:
        semantic_matches = _semantic_match(
            [kw for kw, _ in missing],
            resume_text,
            semantic_threshold,
        )
        semantically_matched = {m["keyword"]: m for m in semantic_matches}
        new_missing = []
        for kw, cat in missing:
            if kw in semantically_matched:
                sm = semantically_matched[kw]
                partial.append((kw, cat, sm["matched_to"], sm["similarity"]))
                category_stats[cat]["matched"] += 0.5
                category_stats[cat]["rate"] = category_stats[cat]["matched"] / max(
                    category_stats[cat]["total"], 1
                )
            else:
                new_missing.append((kw, cat))
        missing = new_missing

    total_keywords = sum(s["total"] for s in category_stats.values())
    total_matched = sum(s["matched"] for s in category_stats.values())
    overall_rate = total_matched / max(total_keywords, 1)

    # Required vs preferred skill gap breakdown
    req_pref = get_required_vs_preferred(jd_text, jd_keywords) if jd_text else {"required": [], "preferred": []}
    missing_kw_set = {kw for kw, _ in missing}
    required_set = set(req_pref["required"])
    preferred_set = set(req_pref["preferred"])

    missing_required = sorted(kw for kw in missing_kw_set if kw in required_set)
    missing_preferred = sorted(kw for kw in missing_kw_set if kw in preferred_set)

    return {
        "matched": matched,
        "missing": missing,
        "partial": partial,
        "by_category": category_stats,
        "overall_match_rate": overall_rate,
        "jd_action_verbs": sorted(jd_verbs),
        "resume_action_verbs": sorted(resume_verbs),
        "total_jd_keywords": total_keywords,
        "total_matched": total_matched,
        "required_keywords": req_pref["required"],
        "preferred_keywords": req_pref["preferred"],
        "missing_required": missing_required,
        "missing_preferred": missing_preferred,
    }


def _match_single_keyword(keyword: str, text_lower: str, fuzzy_threshold: int) -> dict:
    """Try boundary-safe exact match first, then rapidfuzz token/n-gram match."""
    kw_lower = keyword.lower().strip()
    if not kw_lower:
        return {"type": "none", "matched_to": "", "score": 0}

    if keyword_in_text(kw_lower, text_lower):
        return {"type": "exact", "matched_to": kw_lower, "score": 100}

    # Skip fuzzy matching for very short tokens (<=3 chars) to prevent noisy matches
    if len(kw_lower) <= 3:
        return {"type": "none", "matched_to": "", "score": 0}

    try:
        from rapidfuzz import fuzz

        words = re.findall(r"[a-z0-9+#./-]+", text_lower)
        if " " not in kw_lower:
            for word in words:
                if len(word) <= 2:
                    continue
                ratio = fuzz.ratio(kw_lower, word)
                if ratio >= fuzzy_threshold:
                    return {"type": "fuzzy", "matched_to": word, "score": round(ratio, 1)}
        else:
            word_count = len(kw_lower.split())
            if word_count <= 3 and len(words) >= word_count:
                for i in range(len(words) - word_count + 1):
                    gram = " ".join(words[i : i + word_count])
                    ratio = fuzz.ratio(kw_lower, gram)
                    if ratio >= fuzzy_threshold:
                        return {"type": "fuzzy", "matched_to": gram, "score": round(ratio, 1)}
    except ImportError:
        pass

    return {"type": "none", "matched_to": "", "score": 0}


def _find_action_verbs_in_text(text_lower: str, jd_verbs: set) -> set:
    """Find JD action verbs (including base/inflected variants) in resume text."""
    found = set()
    for verb in jd_verbs:
        if any(keyword_in_text(form, text_lower) for form in get_verb_forms(verb)):
            found.add(verb)
    return found


def _semantic_match(
    keywords: list[str],
    resume_text: str,
    threshold: float = 0.55,
) -> list[dict]:
    """Optional semantic matching using sentence-transformers if installed."""
    try:
        from sentence_transformers import SentenceTransformer, util

        model = SentenceTransformer("all-MiniLM-L6-v2")
        sentences = [
            s.strip()
            for s in re.split(r"[.\n]", resume_text)
            if s.strip() and len(s.strip()) > 15
        ]
        if not sentences:
            return []

        sentence_embeddings = model.encode(sentences, convert_to_tensor=True)
        matches = []
        for keyword in keywords:
            kw_embedding = model.encode(keyword, convert_to_tensor=True)
            similarities = util.cos_sim(kw_embedding, sentence_embeddings)[0]
            max_sim = similarities.max().item()
            if max_sim >= threshold:
                best_idx = similarities.argmax().item()
                matches.append(
                    {
                        "keyword": keyword,
                        "matched_to": sentences[best_idx][:100],
                        "similarity": round(max_sim, 3),
                    }
                )
        return matches
    except Exception:
        return []
