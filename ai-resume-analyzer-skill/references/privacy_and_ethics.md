# Privacy, PII Handling, and Ethical Guidelines

## 1. Local Execution & PII Protection
Resumes typically contain sensitive Personally Identifiable Information (PII), including:
- Full name
- Email address
- Phone number
- LinkedIn and GitHub profile URLs
- Mailing city/state

**How this skill handles PII:**
- All parsing (`pdfplumber`, `python-docx`), keyword matching, and scoring happen **100% locally** inside the user's Python runtime.
- No resume text, job description, or contact information is transmitted to external LLM APIs or third-party servers.
- No user data is persisted by the scripts unless the caller explicitly specifies `--output`.
- Pass `--redact-pii` to `scripts/analyze_resume.py` to mask `name`, `email`, `phone`, `linkedin`, and `github` fields in both JSON and Markdown reports.

## 2. Anti-Fabrication Policy
When interpreting gap analysis or generating recommendations:
- **Never fabricate** skills, tools, job titles, dates, degrees, certifications, or metrics that the candidate does not truthfully hold.
- Missing skills reported by the matcher indicate either:
  1. Genuine experience the candidate already has but omitted or phrased differently, or
  2. Real skill gaps the candidate should address through learning, projects, or role selection.
- Recommendations only advise truthful improvements: reordering relevant experience, clarifying real projects, quantifying actual outcomes, and adopting standard ATS section headings.
