# AI Resume Analyzer & Job Matcher (Standalone Skill)

A lightweight, local AI Agent Skill for parsing resumes (`PDF`, `DOCX`, `TXT`), analyzing job descriptions, estimating ATS compatibility, identifying matched and missing skills, and producing structured Markdown or JSON reports—with **zero paid APIs**, **100% offline default execution**, and no UI dependencies.

## Features
- **Multi-format Resume Parsing:** Extracts text and sections from `.pdf` (`pdfplumber`), `.docx` (`python-docx`, paragraphs + tables), and `.txt`/`.md`.
- **Job Description Segmentation:** Separates JD title, responsibilities, required qualifications, preferred qualifications, education, and experience requirements.
- **Boundary-Safe Skill & Keyword Matching:** Exact word-boundary matching (accurately handles `C++`, `C#`, `R`, `SQL`, and prevents `java` from false-matching `javascript`) plus `rapidfuzz` fuzzy matching.
- **8-Factor ATS Compatibility Estimate:** Transparent weighted scoring with explicit disclosure that it is a heuristic estimate, not an official ATS score.
- **Skill Gap Analysis:** Separates missing **required** skills from missing **preferred** skills and tracks JD action-verb alignment.
- **Privacy Controls:** Runs 100% locally and offline in default mode (optional `--use-semantic` may download a `SentenceTransformer` model on first run if not already cached); writes nothing to disk unless `--output` is explicitly passed; supports `--redact-pii` to mask candidate name, email, phone, LinkedIn, and GitHub in generated reports.

## Installation

Requires **Python 3.10+**.

```bash
pip install -r requirements.txt
```

## Quick Start

```bash
# Analyze a resume against a job description
python3 scripts/analyze_resume.py \
  --resume examples/sample_resume_strong.txt \
  --jd examples/sample_jd_data_analyst.txt \
  --format markdown

# Redact PII and output JSON
python3 scripts/analyze_resume.py \
  --resume examples/sample_resume_sample.pdf \
  --jd examples/sample_jd_data_analyst.txt \
  --redact-pii \
  --format json
```

## Folder Structure

```text
ai-resume-analyzer-skill/
├── SKILL.md
├── README.md
├── requirements.txt
├── TEST_REPORT.md
├── scripts/
│   ├── __init__.py
│   ├── analyze_resume.py
│   ├── resume_parser.py
│   ├── jd_parser.py
│   ├── ats_scorer.py
│   ├── keyword_extractor.py
│   ├── skill_matcher.py
│   └── utils.py
├── data/
│   └── skill_dictionaries/
│       ├── action_verbs.json
│       ├── soft_skills.json
│       ├── technical_skills.json
│       └── tools_platforms.json
├── references/
│   ├── scoring_methodology.md
│   └── privacy_and_ethics.md
├── templates/
│   ├── analysis_report.md.tmpl
│   └── analysis_report_schema.json
├── examples/
│   ├── sample_resume_strong.txt
│   ├── sample_resume_weak.txt
│   ├── sample_resume_sample.pdf
│   ├── sample_resume_sample.docx
│   ├── sample_jd_data_analyst.txt
│   ├── sample_jd_business_analyst.txt
│   ├── sample_output_report.md
│   └── sample_output_report.json
└── tests/
    └── test_skill_pipeline.py
```

## Running Tests

```bash
pytest -v tests/
```

## Disclaimer
- The ATS score produced by this skill is a **heuristic estimate** for resume review guidance only. It does not replicate proprietary scoring algorithms used by Workday, Taleo, Greenhouse, Lever, or other ATS platforms.
- Recommendations are strictly advisory and must never be used to fabricate skills, credentials, or work history.
