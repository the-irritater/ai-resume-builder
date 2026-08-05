# AI Resume Builder & Tailoring Application

Full-stack Streamlit web application utilizing Large Language Models (LLMs) to analyze job descriptions, quantify ATS keyword alignment, generate tailored resume content, optimize LinkedIn profiles, generate cover letters, and handle subscription payments.

## Application Architecture

```
User Input (PDF/Docx / Job Description) -> LLM Processing Pipeline -> ATS Match Scoring -> Content Enhancement -> PDF/Word Export
```

## Core Module Matrix

| Module | Location | Primary Responsibilities |
|-|-|-|
| Streamlit Application | `app.py` | Full-stack interactive UI, file uploaders, multi-tab workflow |
| ATS Scorer Engine | `src/ats_scorer.py` | TF-IDF & LLM semantic matching score against job requirements |
| Resume Parser | `src/resume_parser.py` | Text extraction from PDF and Docx resume files |
| Job Description Parser | `src/jd_parser.py` | Skill requirements, experience level, and role extraction |
| Keyword Extractor | `src/keyword_extractor.py` | High-frequency domain keyword and skill extraction |
| Skill Matcher | `src/skill_matcher.py` | Gap analysis comparing candidate skills vs target job skills |
| Resume Rewriter | `src/resume_rewriter.py` | LLM bullet point optimization using action verbs and metrics |
| Cover Letter Generator | `src/cover_letter.py` | Tailored cover letter drafting based on resume and job specs |
| LinkedIn Optimizer | `src/linkedin_optimizer.py` | LinkedIn headline, about section, and experience optimization |
| Interview Prep Handler | `src/interview_prep.py` | Role-specific interview question and answer preparation |
| Analytics Dashboard | `src/analytics.py` | Application tracking metrics and score progression charts |
| Export Handler | `src/export_handler.py` | PDF (ReportLab) and Word (python-docx) formatting engines |
| Payment Gateway | `src/payment.py` | Subscription tiers, webhook listeners, and transaction processing |
| Premium Features | `src/premium_features.py` | Enterprise templates, unlimited exports, and advanced AI models |
| Utility Helpers | `src/utils.py` | Helper functions, file validators, and formatting tools |

## Project Structure

```
ai-resume-builder/
├── src/
│   ├── __init__.py
│   ├── analytics.py
│   ├── ats_scorer.py
│   ├── cover_letter.py
│   ├── export_handler.py
│   ├── interview_prep.py
│   ├── jd_parser.py
│   ├── keyword_extractor.py
│   ├── linkedin_optimizer.py
│   ├── payment.py
│   ├── premium_features.py
│   ├── resume_parser.py
│   ├── resume_rewriter.py
│   ├── skill_matcher.py
│   └── utils.py
├── data/
│   ├── sample_jd.txt
│   └── sample_resume.pdf
├── outputs/
├── .env.example
├── Dockerfile
├── app.py
├── app_backup.py
├── pyproject.toml
├── requirements.txt
└── README.md
```

## How to Run

### Install Dependencies
```bash
pip install -r requirements.txt
```

### Configure Environment Variables
```bash
cp .env.example .env
# Supply your OPENAI_API_KEY inside .env
```

### Launch Streamlit Application
```bash
streamlit run app.py
```

### Run Containerized Docker Service
```bash
docker build -t ai-resume-builder .
docker run -p 8501:8501 -env-file .env ai-resume-builder
```

## Author

Sanman Kadam  
MSc Statistics | Data Analyst
