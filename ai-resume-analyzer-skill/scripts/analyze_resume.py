#!/usr/bin/env python3
"""
analyze_resume.py — Standalone CLI and Python API for AI Resume Analyzer & Job Matcher.

Runs 100% locally without requiring paid APIs or Streamlit.
"""

import argparse
import json
import sys
from pathlib import Path

_SCRIPT_DIR = Path(__file__).resolve().parent
if str(_SCRIPT_DIR) not in sys.path:
    sys.path.insert(0, str(_SCRIPT_DIR))

from ats_scorer import calculate_ats_score  # noqa: E402
from jd_parser import JDParseError, get_requirements_text, parse_jd, parse_jd_file  # noqa: E402
from keyword_extractor import extract_keywords  # noqa: E402
from resume_parser import (  # noqa: E402
    ResumeParseError,
    check_section_completeness,
    parse_resume,
    parse_resume_file,
)
from skill_matcher import match_keywords  # noqa: E402
from utils import SKILL_ROOT, redact_contact_info  # noqa: E402


FACTOR_LABELS = {
    "keyword_match": "Keyword Match",
    "required_skills": "Required Technical Skills",
    "section_completeness": "Section Completeness",
    "action_verbs": "Action Verb Usage",
    "title_alignment": "Role Title Alignment",
    "education_match": "Education Match",
    "formatting": "Formatting & Readability",
    "experience_relevance": "Experience Relevance",
}


def analyze(
    resume_path: str | Path | None = None,
    jd_path: str | Path | None = None,
    resume_text: str | None = None,
    jd_text: str | None = None,
    fuzzy_threshold: int = 82,
    use_semantic: bool = False,
    redact_pii: bool = False,
) -> dict:
    """
    Run the full local resume analysis and job matching pipeline.
    """
    if resume_path is not None:
        parsed_resume = parse_resume_file(resume_path)
    elif resume_text is not None:
        parsed_resume = parse_resume(resume_text, input_type="text")
    else:
        raise ValueError("Provide either resume_path or resume_text.")

    if jd_path is not None:
        parsed_jd = parse_jd_file(jd_path)
    elif jd_text is not None:
        parsed_jd = parse_jd(jd_text)
    else:
        raise ValueError("Provide either jd_path or jd_text.")

    req_text = get_requirements_text(parsed_jd)
    jd_keywords = extract_keywords(req_text or parsed_jd["full_text"])
    # Also extract action verbs from the full JD (including Responsibilities)
    full_jd_keywords = extract_keywords(parsed_jd["full_text"])
    if full_jd_keywords.get("action_verbs"):
        jd_keywords["action_verbs"] = sorted(
            set(jd_keywords.get("action_verbs", [])) | set(full_jd_keywords["action_verbs"])
        )
    match_results = match_keywords(
        jd_keywords=jd_keywords,
        resume_text=parsed_resume["cleaned"],
        jd_text=parsed_jd["full_text"],
        fuzzy_threshold=fuzzy_threshold,
        use_semantic=use_semantic,
    )
    ats_result = calculate_ats_score(
        match_results=match_results,
        parsed_resume=parsed_resume,
        parsed_jd=parsed_jd,
        jd_keywords=jd_keywords,
    )
    completeness = check_section_completeness(parsed_resume)
    contact_info = parsed_resume.get("contact_info", {})
    if redact_pii:
        contact_info = redact_contact_info(contact_info)

    word_count = len(parsed_resume.get("cleaned", "").split())

    return {
        "meta": {
            "target_role": parsed_jd.get("title") or "Not specified",
            "pii_redacted": redact_pii,
            "local_execution_only": True,
            "candidate": contact_info,
        },
        "ats_estimate": ats_result,
        "skill_match": {
            "overall_match_rate": round(match_results["overall_match_rate"], 4),
            "matched": [
                {"keyword": kw, "category": cat, "method": method}
                for kw, cat, method in match_results["matched"]
            ],
            "partial": [
                {"keyword": kw, "category": cat, "matched_to": m_to, "score": score}
                for kw, cat, m_to, score in match_results["partial"]
            ],
            "missing": [
                {"keyword": kw, "category": cat}
                for kw, cat in match_results["missing"]
            ],
            "missing_required": match_results["missing_required"],
            "missing_preferred": match_results["missing_preferred"],
            "by_category": match_results["by_category"],
            "jd_action_verbs": match_results["jd_action_verbs"],
            "resume_action_verbs": match_results["resume_action_verbs"],
        },
        "jd_extracted": {
            "technical_skills": jd_keywords.get("technical_skills", []),
            "tools_platforms": jd_keywords.get("tools_platforms", []),
            "soft_skills": jd_keywords.get("soft_skills", []),
            "education": jd_keywords.get("education", []),
            "experience": jd_keywords.get("experience", []),
        },
        "resume_summary": {
            "word_count": word_count,
            "sections_found": parsed_resume.get("section_names_found", []),
            "section_completeness": completeness,
        },
        "recommendations": ats_result.get("suggestions", []),
    }


def render_markdown_report(report: dict) -> str:
    """Render a structured Markdown report using templates/analysis_report.md.tmpl."""
    tmpl_path = SKILL_ROOT / "templates" / "analysis_report.md.tmpl"
    template_text = tmpl_path.read_text(encoding="utf-8")

    meta = report["meta"]
    ats = report["ats_estimate"]
    sm = report["skill_match"]
    rs = report["resume_summary"]

    candidate = meta.get("candidate", {})
    if meta.get("pii_redacted"):
        candidate_label = "[REDACTED]"
    else:
        candidate_label = candidate.get("name") or "Not detected"

    breakdown_lines = []
    for key, score in ats["breakdown"].items():
        label = FACTOR_LABELS.get(key, key)
        weight_pct = round(ats["weights"].get(key, 0.0) * 100, 1)
        breakdown_lines.append(f"| {label} | {score} | {weight_pct}% |")

    matched_list = (
        "\n".join(f"- `{item['keyword']}` ({item['category']})" for item in sm["matched"])
        or "- None detected"
    )
    partial_list = (
        "\n".join(
            f"- `{item['keyword']}` ({item['category']}) ~ `{item['matched_to']}` (score: {item['score']})"
            for item in sm["partial"]
        )
        or "- None"
    )
    missing_req_list = (
        "\n".join(f"- `{kw}`" for kw in sm["missing_required"]) or "- None"
    )
    missing_pref_list = (
        "\n".join(f"- `{kw}`" for kw in sm["missing_preferred"]) or "- None"
    )

    jd_verbs = set(sm["jd_action_verbs"])
    res_verbs = set(sm["resume_action_verbs"])
    missing_verbs = sorted(jd_verbs - res_verbs)

    missing_sections = rs["section_completeness"].get("missing", [])
    recs = report.get("recommendations", [])
    recs_md = "\n".join(f"{idx}. {rec}" for idx, rec in enumerate(recs, 1)) or "1. Resume looks well-aligned with the target job description."

    privacy_notice = (
        "In default mode, all parsing, keyword extraction, skill matching, and ATS estimation run 100% locally and offline "
        "with no external API calls. (Optional `--use-semantic` mode may download `sentence-transformers` model weights on first run if uncached.) "
        "No resume data is retained in any background database; report files are written to disk only when `--output` is explicitly specified."
        + (" Candidate PII fields were redacted in this report." if meta.get("pii_redacted") else "")
    )

    return template_text.format(
        disclaimer=ats["disclaimer"],
        target_role=meta["target_role"],
        candidate_label=candidate_label,
        total_score=ats["total_score"],
        grade=ats["grade"],
        overall_match_pct=round(sm["overall_match_rate"] * 100, 1),
        matched_count=len(sm["matched"]),
        partial_count=len(sm["partial"]),
        missing_count=len(sm["missing"]),
        sections_detected=", ".join(rs["sections_found"]) or "None",
        breakdown_rows="\n".join(breakdown_lines),
        matched_skills_list=matched_list,
        partial_skills_list=partial_list,
        missing_required_list=missing_req_list,
        missing_preferred_list=missing_pref_list,
        matched_verbs=", ".join(sorted(res_verbs)) or "None",
        missing_verbs=", ".join(missing_verbs) or "None",
        word_count=rs["word_count"],
        missing_sections=", ".join(missing_sections) or "None",
        recommendations_list=recs_md,
        privacy_notice=privacy_notice,
    )


def build_arg_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        description="Analyze a resume (PDF/DOCX/TXT) against a job description locally."
    )
    parser.add_argument("--resume", required=True, help="Path to resume file (.pdf, .docx, .txt, .md)")
    jd_group = parser.add_mutually_exclusive_group(required=True)
    jd_group.add_argument("--jd", help="Path to job description file (.txt, .md)")
    jd_group.add_argument("--jd-text", help="Raw job description text string")
    parser.add_argument(
        "--format",
        choices=["markdown", "json", "both"],
        default="markdown",
        help="Output format (default: markdown)",
    )
    parser.add_argument(
        "--output",
        help="Optional output file path (for 'both', writes <stem>.md and <stem>.json)",
    )
    parser.add_argument(
        "--redact-pii",
        action="store_true",
        help="Mask candidate name, email, phone, LinkedIn, and GitHub in the report",
    )
    parser.add_argument(
        "--fuzzy-threshold",
        type=int,
        default=82,
        help="Fuzzy matching threshold 0-100 (default: 82)",
    )
    parser.add_argument(
        "--use-semantic",
        action="store_true",
        help="Enable optional sentence-transformer semantic matching (requires sentence-transformers)",
    )
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_arg_parser()
    args = parser.parse_args(argv)

    try:
        report = analyze(
            resume_path=args.resume,
            jd_path=args.jd,
            jd_text=args.jd_text,
            fuzzy_threshold=args.fuzzy_threshold,
            use_semantic=args.use_semantic,
            redact_pii=args.redact_pii,
        )
    except (FileNotFoundError, ResumeParseError, JDParseError, ValueError, ImportError) as exc:
        print(f"Error: {exc}", file=sys.stderr)
        return 1

    md_output = render_markdown_report(report) if args.format in {"markdown", "both"} else None
    json_output = json.dumps(report, indent=2) if args.format in {"json", "both"} else None

    if args.output:
        out_path = Path(args.output)
        out_path.parent.mkdir(parents=True, exist_ok=True)
        if args.format == "markdown":
            out_path.write_text(md_output, encoding="utf-8")
        elif args.format == "json":
            out_path.write_text(json_output, encoding="utf-8")
        else:
            md_path = out_path.with_suffix(".md")
            json_path = out_path.with_suffix(".json")
            md_path.write_text(md_output, encoding="utf-8")
            json_path.write_text(json_output, encoding="utf-8")
    else:
        if args.format == "markdown":
            print(md_output)
        elif args.format == "json":
            print(json_output)
        else:
            print(md_output)
            print("\n---\n")
            print(json_output)

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
