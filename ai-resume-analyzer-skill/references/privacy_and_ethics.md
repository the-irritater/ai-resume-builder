# Privacy, PII Handling, and Ethical Guidelines

## 1. Local Execution & PII Protection
Resumes typically contain sensitive Personally Identifiable Information (PII), including:
- Full name
- Email address
- Phone number
- LinkedIn and GitHub profile URLs
- Mailing city/state

**How this skill handles PII, network access, and storage:**
- **Default Offline Mode:** In default mode (without `--use-semantic`), all parsing (`pdfplumber`, `python-docx`), keyword matching, and scoring run **100% locally and offline** inside the user's Python runtime with zero external API calls or network downloads.
- **Optional Semantic Mode (`--use-semantic`):** Enabling `--use-semantic` uses `sentence-transformers` (`all-MiniLM-L6-v2`) locally, which may download model weights on first run if they are not already cached on disk.
- **No External APIs:** No resume text, job description, or contact information is transmitted to external LLM APIs or third-party servers.
- **Explicit Disk Output Only:** The analyzer does not persist resume data in any background database or hidden store. By default, reports are printed to stdout and nothing is saved to disk; report files are written to local disk **only** when the caller explicitly specifies `--output`.
- **PII Redaction:** Pass `--redact-pii` to `scripts/analyze_resume.py` to mask `name`, `email`, `phone`, `linkedin`, and `github` fields in both JSON and Markdown reports (strongly recommended when saving reports with `--output` or sharing them).

## 2. Anti-Fabrication Policy
When interpreting gap analysis or generating recommendations:
- **Never fabricate** skills, tools, job titles, dates, degrees, certifications, or metrics that the candidate does not truthfully hold.
- Missing skills reported by the matcher indicate either:
  1. Genuine experience the candidate already has but omitted or phrased differently, or
  2. Real skill gaps the candidate should address through learning, projects, or role selection.
- Recommendations only advise truthful improvements: reordering relevant experience, clarifying real projects, quantifying actual outcomes, and adopting standard ATS section headings.
