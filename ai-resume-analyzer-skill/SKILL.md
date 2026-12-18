---
name: ai-resume-analyzer
description: Analyze a resume (PDF, DOCX, or TXT) against a job description locally to compute an estimated ATS compatibility score, matched/missing skills, skill gap analysis, and honest improvement recommendations without paid APIs.
---

# AI Resume Analyzer & Job Matcher

Evaluate how well a candidate's resume aligns with a target job description using local Python NLP parsing, dictionary matching, fuzzy skill comparison, and an 8-factor weighted ATS compatibility estimate. In default mode, all processing runs 100% locally and offline with no network calls or paid APIs.

## When to Use This Skill
Use this skill whenever a user asks to:
- Analyze or score a resume against a job description
- Identify matched, partial, and missing skills (required vs. preferred)
- Perform a skill gap analysis for a target role
- Get honest, actionable recommendations to improve resume alignment

## Guardrails & Disclaimers (Mandatory)
1. **ATS Score Is an Estimate:** Always state clearly that the ATS compatibility score (`0–100`) is a local heuristic estimate based on 8 weighted factors—**not** an official score from Workday, Taleo, Greenhouse, Lever, or any employer's proprietary ATS.
2. **No Fabrication:** Never invent, exaggerate, or suggest adding skills, tools, degrees, certifications, or work experience that the candidate does not genuinely possess. Recommendations must only advise highlighting real experience, reordering relevant bullets, clarifying existing skills, or identifying genuine learning gaps.
3. **Privacy, Offline Scope & Storage Policy:** Resumes contain personal information (name, email, phone, LinkedIn/GitHub URLs).
   - **Default Mode (Offline):** In default mode (without `--use-semantic`), all parsing, matching, and scoring run 100% locally and offline with zero external API calls or network downloads.
   - **Optional Semantic Mode (`--use-semantic`):** If `--use-semantic` is passed and `sentence-transformers` is installed, the `SentenceTransformer` model (`all-MiniLM-L6-v2`) may be downloaded from Hugging Face on first run if it is not already cached locally.
   - **Disk Storage:** Scripts do not retain or store resume data in any background database or cache; files are written to local disk **only** when `--output` is explicitly specified to save a report.
   - **PII Redaction:** Use `--redact-pii` whenever saving, sharing, logging, or exporting reports where personal identifiers should be masked.

## Requirements & Dependencies
- **Minimum Python Version:** Python **3.10+** (uses PEP 604 `X | Y` union type annotations)

Install lightweight local dependencies (no paid API keys required):
```bash
pip install -r requirements.txt
```
Core packages:
- `pdfplumber>=0.10.0` (PDF text extraction)
- `python-docx>=1.0.0` (DOCX paragraph and table extraction)
- `rapidfuzz>=3.0.0` (fuzzy keyword matching)

## Execution Instructions

Run the main analyzer script from the skill root directory:

```bash
# Markdown report to stdout
python3 scripts/analyze_resume.py --resume path/to/resume.pdf --jd path/to/job_description.txt

# Privacy-safe report with PII masked
python3 scripts/analyze_resume.py --resume path/to/resume.docx --jd path/to/job_description.txt --redact-pii

# Inline JD text + JSON and Markdown file outputs
python3 scripts/analyze_resume.py --resume path/to/resume.txt --jd-text "Job Title: Data Analyst..." --format both --output outputs/report
```

### CLI Options
| Flag | Required | Default | Description |
|---|---|---|---|
| `--resume` | Yes | — | Path to resume file (`.pdf`, `.docx`, `.txt`, `.md`) |
| `--jd` | One of `--jd` / `--jd-text` | — | Path to job description file (`.txt`, `.md`) |
| `--jd-text` | One of `--jd` / `--jd-text` | — | Raw job description text |
| `--format` | No | `markdown` | `markdown`, `json`, or `both` |
| `--output` | No | stdout | Output path (writes `.md` and `.json` for `both`) |
| `--redact-pii` | No | `false` | Masks candidate name, email, phone, LinkedIn, and GitHub |
| `--fuzzy-threshold` | No | `82` | Fuzzy match threshold (`0–100`) |
| `--use-semantic` | No | `false` | Optional `sentence-transformers` matching if installed (may download model weights on first run if not cached locally) |

## Expected Output
- **Executive Summary:** Target role, estimated ATS score (`0–100`), grade (`Excellent`, `Good`, `Fair`, `Poor`), and overall match rate.
- **8-Factor Breakdown:** Weighted scores for Keyword Match (`30%`), Required Technical Skills (`20%`), Section Completeness (`10%`), Action Verbs (`10%`), Role Title Alignment (`10%`), Education Match (`8%`), Formatting & Readability (`5%`), and Experience Relevance (`7%`).
- **Skill Gap Analysis:** Exact matches, fuzzy/partial matches, missing required skills, missing preferred skills, and JD action verb coverage.
- **Recommendations:** Grounded, non-fabricated steps to improve alignment.

## References & Supporting Files
- [references/scoring_methodology.md](references/scoring_methodology.md) — Detailed factor weights and formulas
- [references/privacy_and_ethics.md](references/privacy_and_ethics.md) — PII handling and anti-fabrication policy
- [templates/analysis_report.md.tmpl](templates/analysis_report.md.tmpl) — Markdown output template
- [templates/analysis_report_schema.json](templates/analysis_report_schema.json) — JSON output schema
- [data/skill_dictionaries/](data/skill_dictionaries/) — Curated technical, soft-skill, tool, and action-verb dictionaries
