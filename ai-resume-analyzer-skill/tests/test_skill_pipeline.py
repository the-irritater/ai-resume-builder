"""
Comprehensive test suite for the standalone AI Resume Analyzer & Job Matcher skill.
"""

import json
import subprocess
import sys
from pathlib import Path

import pytest
from docx import Document

SKILL_ROOT = Path(__file__).resolve().parent.parent
SCRIPTS_DIR = SKILL_ROOT / "scripts"
EXAMPLES_DIR = SKILL_ROOT / "examples"

if str(SCRIPTS_DIR) not in sys.path:
    sys.path.insert(0, str(SCRIPTS_DIR))

from analyze_resume import analyze, render_markdown_report  # noqa: E402
from ats_scorer import ATS_DISCLAIMER, _score_experience, calculate_ats_score  # noqa: E402
from jd_parser import JDParseError, parse_jd, parse_jd_file  # noqa: E402
from keyword_extractor import extract_keywords, get_required_vs_preferred  # noqa: E402
from resume_parser import (  # noqa: E402
    ResumeParseError,
    check_section_completeness,
    parse_resume,
    parse_resume_file,
)
from skill_matcher import match_keywords  # noqa: E402
from utils import keyword_in_text, load_all_dictionaries, redact_pii  # noqa: E402


def test_dictionaries_loaded():
    dicts = load_all_dictionaries()
    assert set(dicts.keys()) == {
        "technical_skills",
        "soft_skills",
        "tools_platforms",
        "action_verbs",
    }
    assert "python" in dicts["technical_skills"]
    assert "c++" in dicts["technical_skills"]
    assert "c#" in dicts["technical_skills"]
    assert "communication" in dicts["soft_skills"]
    assert "git" in dicts["tools_platforms"]


def test_boundary_safe_keyword_matching():
    text = "experienced in javascript, c++, c#, r, and trustworthy collaboration"
    assert keyword_in_text("javascript", text)
    assert not keyword_in_text("java", text)
    assert keyword_in_text("c++", text)
    assert keyword_in_text("c#", text)
    assert keyword_in_text("r", text)
    assert not keyword_in_text("rust", text)


def test_parse_txt_resume():
    parsed = parse_resume_file(EXAMPLES_DIR / "sample_resume_strong.txt")
    assert parsed["contact_info"]["name"] == "ALEX RIVERA"
    assert parsed["contact_info"]["email"] == "alex.rivera@example.com"
    assert "experience" in parsed["section_names_found"]
    assert "skills" in parsed["section_names_found"]
    assert "education" in parsed["section_names_found"]


def test_parse_pdf_resume():
    parsed = parse_resume_file(EXAMPLES_DIR / "sample_resume_sample.pdf")
    assert "ALEX RIVERA" in parsed["cleaned"]
    assert "SQL" in parsed["cleaned"]
    assert "experience" in parsed["section_names_found"]


def test_parse_docx_resume_with_tables(tmp_path):
    docx_path = tmp_path / "table_resume.docx"
    doc = Document()
    doc.add_paragraph("SAM SAMPLE")
    doc.add_paragraph("SUMMARY\nData Analyst with SQL experience.")
    table = doc.add_table(rows=2, cols=2)
    table.cell(0, 0).text = "SKILLS"
    table.cell(0, 1).text = "Python, Tableau, Snowflake"
    table.cell(1, 0).text = "EDUCATION"
    table.cell(1, 1).text = "Bachelor of Science in Statistics"
    doc.save(docx_path)

    parsed = parse_resume_file(docx_path)
    assert "Tableau" in parsed["cleaned"]
    assert "Snowflake" in parsed["cleaned"]
    assert "SAM SAMPLE" in parsed["contact_info"]["name"]


def test_parse_sample_docx_resume():
    parsed = parse_resume_file(EXAMPLES_DIR / "sample_resume_sample.docx")
    assert "ALEX RIVERA" in parsed["cleaned"]
    assert "skills" in parsed["section_names_found"]


def test_jd_parsing_and_sections():
    parsed = parse_jd_file(EXAMPLES_DIR / "sample_jd_data_analyst.txt")
    assert parsed["title"] == "Data Analyst"
    assert "requirements" in parsed["sections"]
    assert "preferred" in parsed["sections"]
    assert "responsibilities" in parsed["sections"]


def test_keyword_extraction_and_required_vs_preferred():
    jd = parse_jd_file(EXAMPLES_DIR / "sample_jd_data_analyst.txt")
    kw = extract_keywords(jd["full_text"])
    assert "sql" in kw["technical_skills"]
    assert "python" in kw["technical_skills"]
    assert "snowflake" in kw["tools_platforms"]
    assert len(kw["action_verbs"]) > 0

    req_pref = get_required_vs_preferred(jd["full_text"], kw)
    assert "sql" in req_pref["required"]
    assert "snowflake" in req_pref["preferred"]


def test_fuzzy_skill_matching():
    jd_kw = {
        "technical_skills": ["postgresql", "tableau"],
        "soft_skills": [],
        "tools_platforms": [],
        "action_verbs": [],
    }
    # Slight typo in 'postgressql' should trigger fuzzy match
    res = match_keywords(jd_kw, "Built dashboards in Tableau and queried postgressql.")
    exact_terms = {kw for kw, _, _ in res["matched"]}
    partial_terms = {kw for kw, _, _, _ in res["partial"]}
    assert "tableau" in exact_terms
    assert "postgresql" in partial_terms


def test_strong_vs_weak_ats_score_ordering():
    jd_path = EXAMPLES_DIR / "sample_jd_data_analyst.txt"
    strong_report = analyze(
        resume_path=EXAMPLES_DIR / "sample_resume_strong.txt",
        jd_path=jd_path,
    )
    weak_report = analyze(
        resume_path=EXAMPLES_DIR / "sample_resume_weak.txt",
        jd_path=jd_path,
    )

    strong_score = strong_report["ats_estimate"]["total_score"]
    weak_score = weak_report["ats_estimate"]["total_score"]

    assert strong_score > weak_score
    assert strong_score >= 70.0
    assert weak_score < 50.0
    assert strong_report["ats_estimate"]["is_estimate"] is True
    assert ATS_DISCLAIMER in strong_report["ats_estimate"]["disclaimer"]


def test_pii_redaction():
    jd_path = EXAMPLES_DIR / "sample_jd_data_analyst.txt"
    report = analyze(
        resume_path=EXAMPLES_DIR / "sample_resume_strong.txt",
        jd_path=jd_path,
        redact_pii=True,
    )
    cand = report["meta"]["candidate"]
    assert cand["name"] == "[REDACTED]"
    assert cand["email"] == "[REDACTED]"
    assert cand["phone"] == "[REDACTED]"
    assert cand["linkedin"] == "[REDACTED]"
    assert cand["github"] == "[REDACTED]"

    md = render_markdown_report(report)
    assert "ALEX RIVERA" not in md
    assert "alex.rivera@example.com" not in md
    assert "Heuristic Estimate Only" in md

    raw_sample = "Jane Doe | jane@example.com | (555) 111-2222 | linkedin.com/in/janedoe"
    masked = redact_pii(raw_sample, {"name": "Jane Doe"})
    assert "jane@example.com" not in masked
    assert "[REDACTED_EMAIL]" in masked
    assert "[REDACTED_NAME]" in masked


def test_invalid_and_empty_inputs(tmp_path):
    # Non-existent files
    with pytest.raises(FileNotFoundError):
        parse_resume_file(tmp_path / "missing.pdf")
    with pytest.raises(FileNotFoundError):
        parse_jd_file(tmp_path / "missing_jd.txt")

    # Empty text inputs
    with pytest.raises(ResumeParseError):
        parse_resume("   \n  ", input_type="text")
    with pytest.raises(JDParseError):
        parse_jd("   ")

    # Empty file
    empty_txt = tmp_path / "empty.txt"
    empty_txt.write_text("", encoding="utf-8")
    with pytest.raises(ResumeParseError):
        parse_resume_file(empty_txt)

    # Unsupported extension
    bad_ext = tmp_path / "resume.exe"
    bad_ext.write_text("binary", encoding="utf-8")
    with pytest.raises(ResumeParseError):
        parse_resume_file(bad_ext)

    # Corrupted PDF & DOCX
    bad_pdf = tmp_path / "corrupt.pdf"
    bad_pdf.write_bytes(b"not a real pdf")
    with pytest.raises(ResumeParseError):
        parse_resume_file(bad_pdf)

    bad_docx = tmp_path / "corrupt.docx"
    bad_docx.write_bytes(b"not a real docx")
    with pytest.raises(ResumeParseError):
        parse_resume_file(bad_docx)


def test_custom_weights_validation():
    parsed_resume = parse_resume_file(EXAMPLES_DIR / "sample_resume_strong.txt")
    parsed_jd = parse_jd_file(EXAMPLES_DIR / "sample_jd_data_analyst.txt")
    jd_kw = extract_keywords(parsed_jd["full_text"])
    matched = match_keywords(jd_kw, parsed_resume["cleaned"], jd_text=parsed_jd["full_text"])

    with pytest.raises(ValueError):
        calculate_ats_score(matched, parsed_resume, parsed_jd, jd_kw, weights={"keyword_match": -0.5})


def test_cli_end_to_end_json_and_error_exit(tmp_path):
    out_json = tmp_path / "out.json"
    proc = subprocess.run(
        [
            sys.executable,
            str(SCRIPTS_DIR / "analyze_resume.py"),
            "--resume",
            str(EXAMPLES_DIR / "sample_resume_sample.pdf"),
            "--jd",
            str(EXAMPLES_DIR / "sample_jd_business_analyst.txt"),
            "--format",
            "json",
            "--redact-pii",
            "--output",
            str(out_json),
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert proc.returncode == 0, proc.stderr
    data = json.loads(out_json.read_text(encoding="utf-8"))
    assert data["meta"]["target_role"] == "Business Analyst"
    assert data["meta"]["pii_redacted"] is True
    assert data["ats_estimate"]["is_estimate"] is True

    # Invalid file should exit cleanly with code 1 and clear stderr message
    err_proc = subprocess.run(
        [
            sys.executable,
            str(SCRIPTS_DIR / "analyze_resume.py"),
            "--resume",
            str(tmp_path / "does_not_exist.pdf"),
            "--jd-text",
            "Data Analyst with SQL",
        ],
        capture_output=True,
        text=True,
        check=False,
    )
    assert err_proc.returncode == 1
    assert "Error:" in err_proc.stderr


def test_experience_excludes_education_dates():
    # Resume with 1 year of work experience and 4 years in Education (2018 - 2022)
    resume_with_edu_dates = """
JANE DOE
Data Analyst
jane@example.com

SUMMARY
Entry-level Data Analyst skilled in SQL and Python.

EXPERIENCE
Junior Analyst | Northstar Corp | 2024 - 2025
- Built SQL dashboards and cleaned datasets.

EDUCATION
Bachelor of Science in Statistics
Metro University | 2018 - 2022
"""
    parsed = parse_resume(resume_with_edu_dates, input_type="text")
    jd_kw = {"experience": [{"min_years": 4}]}
    # 1 year work vs 4 required -> ratio 0.25 -> score 0.3 (would be 1.0 if 2018-2022 were counted)
    assert _score_experience(parsed, jd_kw) == 0.3

    # Resume with no EXPERIENCE section at all, only EDUCATION date range
    fresh_grad_resume = """
FRESH GRAD
Data Analyst
grad@example.com

SUMMARY
Statistics graduate seeking Data Analyst role.

EDUCATION
Bachelor of Science in Statistics
Metro University | 2018 - 2022

SKILLS
SQL, Python
"""
    parsed_grad = parse_resume(fresh_grad_resume, input_type="text")
    assert _score_experience(parsed_grad, jd_kw) == 0.3
