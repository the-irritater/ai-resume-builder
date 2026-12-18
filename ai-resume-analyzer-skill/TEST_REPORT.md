# Test Report — AI Resume Analyzer & Job Matcher Skill

- **Date:** 2026-12-18
- **Environment:** macOS (`darwin`), Python `3.11.15`, `pytest 9.1.1` (`/opt/miniconda3/envs/data_env/bin/python`)
- **Execution Mode:** 100% local and offline in default mode (no external API keys or network calls)

## 1. Automated Unit & Integration Test Results

Command executed:
```bash
/opt/miniconda3/envs/data_env/bin/python -m pytest -v /Users/the_irritater/Projects/ai-resume-analyzer-skill/tests/
```

**Result:** `15 passed in 0.50s` (0 failed, 0 skipped)

| Test Case | Scope Verified | Status |
|---|---|---|
| `test_dictionaries_loaded` | All 4 JSON skill dictionaries load (`technical_skills`, `soft_skills`, `tools_platforms`, `action_verbs`) | PASSED |
| `test_boundary_safe_keyword_matching` | Word-boundary matching for `c++`, `c#`, `r`, `javascript`, and non-false-positive on `java`/`rust` | PASSED |
| `test_parse_txt_resume` | `.txt` resume extraction, contact metadata, and section detection | PASSED |
| `test_parse_pdf_resume` | `.pdf` text extraction via `pdfplumber` and section detection | PASSED |
| `test_parse_docx_resume_with_tables` | `.docx` extraction from both paragraphs and tables | PASSED |
| `test_parse_sample_docx_resume` | Sample `.docx` resume parsing | PASSED |
| `test_jd_parsing_and_sections` | Job description title and section segmentation (`requirements`, `preferred`, `responsibilities`) | PASSED |
| `test_keyword_extraction_and_required_vs_preferred` | Categorized keyword extraction and required vs. preferred classification | PASSED |
| `test_fuzzy_skill_matching` | Exact matching + `rapidfuzz` fuzzy matching for minor typos (`postgressql` -> `postgresql`) | PASSED |
| `test_strong_vs_weak_ats_score_ordering` | Strong Data Analyst resume scores higher (`>= 70`) than mismatched resume (`< 50`) and includes ATS disclaimer | PASSED |
| `test_pii_redaction` | `--redact-pii` / `redact_pii` masks name, email, phone, LinkedIn, and GitHub | PASSED |
| `test_invalid_and_empty_inputs` | Graceful errors for missing files, empty files, whitespace-only text, unsupported extensions, corrupted PDF/DOCX | PASSED |
| `test_custom_weights_validation` | Validation error raised on negative custom ATS weights | PASSED |
| `test_cli_end_to_end_json_and_error_exit` | CLI `analyze_resume.py` exits `0` with valid JSON on valid input and exits `1` with clear error on missing file | PASSED |
| `test_experience_excludes_education_dates` | Experience scorer excludes Education section date ranges (e.g., `2018 - 2022`) from work experience years | PASSED |

## 2. Synthetic Sample Benchmark Matrix

All checks below ran with `redact_pii=True` on synthetic resumes and job descriptions:

| Resume Input | Job Description | Estimated ATS Score | Grade | Matched | Partial | Missing | Missing Required Skills |
|---|---|---:|---|---:|---:|---:|---|
| `examples/sample_resume_strong.txt` | `examples/sample_jd_data_analyst.txt` | 85.1 | Excellent | 19 | 0 | 8 | None |
| `examples/sample_resume_sample.pdf` | `examples/sample_jd_data_analyst.txt` | 85.1 | Excellent | 19 | 0 | 8 | None |
| `examples/sample_resume_sample.docx` | `examples/sample_jd_data_analyst.txt` | 85.1 | Excellent | 19 | 0 | 8 | None |
| `examples/sample_resume_weak.txt` | `examples/sample_jd_data_analyst.txt` | 26.6 | Poor | 1 | 0 | 26 | 16 required skills |
| `examples/sample_resume_strong.txt` | `examples/sample_jd_business_analyst.txt` | 81.4 | Good | 8 | 0 | 5 | `agile`, `jira`, `verbal communication` |

## 3. Issues Identified & Fixed Before Packaging
1. **Boundary matching bug on `C++`, `C#`, and `java` vs. `javascript`:** Replaced substring and `\b` checks with `(?<!\w)...(?!\w)` in `scripts/utils.py`.
2. **DOCX table text omission:** Updated `scripts/resume_parser.py` to extract text from both paragraphs and tables.
3. **JD action verbs missed when scanning only requirements:** Updated `scripts/analyze_resume.py` and `scripts/keyword_extractor.py` to extract action verbs (and their inflected forms) across the full JD, including Responsibilities.
4. **Keyword match denominator mismatch in ATS scorer:** Fixed `_score_keyword_match` in `scripts/ats_scorer.py` so the denominator matches skill/tool/soft-skill categories rather than double-counting `action_verbs`.
5. **Hardcoded year (`2025`) & unused JD title in suggestions:** Updated `scripts/ats_scorer.py` to use `datetime.now().year` and include the parsed JD title in title alignment recommendations.
6. **Education date ranges counted as work experience:** Scoped experience date-range extraction in `scripts/ats_scorer.py` (`_get_experience_texts`) to the `experience` section (and excluded `education`, `certifications`, `awards`, `publications` sections) so degree attendance years are not added to work experience.
7. **Documentation & packaging alignment:** Added explicit Python `3.10+` minimum version requirement, scoped the offline guarantee to default mode (noting optional `--use-semantic` model download if uncached), and clarified disk storage behavior for `--output` across `SKILL.md`, `README.md`, `references/privacy_and_ethics.md`, and `scripts/analyze_resume.py`.

## 4. Packaging & Security Checks
- No `.env`, API keys, credentials, or real personal information included in the skill directory or ZIP.
- Original repository `/Users/the_irritater/Projects/ai-resume-builder` was left untouched.
