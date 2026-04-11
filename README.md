# 🎯 AI Resume Builder — Tailored to Job Descriptions with ATS Score Estimation

## 📌 Overview

An intelligent NLP-powered tool that optimizes resumes for specific job descriptions by extracting ATS keywords, computing a weighted match score, and generating tailored resumes — all through an interactive Streamlit dashboard.

![Python](https://img.shields.io/badge/Python-3.9+-3776AB?logo=python&logoColor=white)
![Streamlit](https://img.shields.io/badge/Streamlit-1.30+-FF4B4B?logo=streamlit&logoColor=white)
![spaCy](https://img.shields.io/badge/spaCy-3.7+-09A3D5?logo=spacy&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green)

## ❓ Problem Statement

**75% of resumes are rejected by Applicant Tracking Systems (ATS) before a human recruiter ever reads them.** Most candidates send generic resumes that don't align with the specific language used in job descriptions, resulting in low match scores and missed opportunities.

This tool bridges that gap by:
- Extracting exactly what the employer is looking for
- Comparing it against your resume
- Showing you what's missing
- Generating an optimized version

## ✨ Features

| Feature | Description |
|---------|-------------|
| 📄 JD Keyword Extraction | Extract and categorize ATS keywords from any job description |
| 📋 Resume Parsing | Upload PDF/DOCX or paste resume text |
| 🔍 Keyword Gap Analysis | See matched, missing, and partial keyword matches |
| 📊 ATS Score Estimation | Weighted 0–100 score with 8 evaluation factors |
| ✏️ Resume Tailoring | Automated keyword injection and bullet enhancement |
| 📈 Before vs. After | Visual comparison of ATS scores pre/post optimization |
| 📥 Export | Download tailored resume as DOCX or PDF |
| 🧠 Semantic Matching | Optional deep matching using sentence-transformers |

## 🛠️ Tech Stack

| Component | Technology |
|-----------|-----------|
| Language | Python 3.9+ |
| NLP | spaCy, scikit-learn, sentence-transformers |
| Matching | rapidfuzz, cosine similarity |
| Frontend | Streamlit, Plotly |
| File Parsing | pdfplumber, python-docx |
| Export | fpdf2, python-docx |

## 🔄 Workflow

```
JD Input → Text Cleaning → Keyword Extraction → Skill Classification
    ↓
Resume Input → Text Cleaning → Section Parsing → Keyword Extraction
    ↓
Skill Matching (Exact → Fuzzy → Semantic) → ATS Score (Before)
    ↓
Resume Tailoring → ATS Score (After) → Export (DOCX/PDF)
```

## 🚀 Getting Started

### Prerequisites
- Python 3.9 or higher
- pip package manager

### Installation

```bash
# Clone the repository
git clone https://github.com/yourusername/ai-resume-builder.git
cd ai-resume-builder

# Create virtual environment
python -m venv venv
source venv/bin/activate  # macOS/Linux
# venv\Scripts\activate  # Windows

# Install dependencies
pip install -r requirements.txt

# Download spaCy model
python -m spacy download en_core_web_sm

# Run the app
streamlit run app.py
```

## 📁 Project Structure

```
ai-resume-builder/
├── app.py                    # Streamlit dashboard
├── requirements.txt          # Dependencies
├── README.md                 # Documentation
├── src/                      # Core modules
│   ├── utils.py              # Text cleaning & utilities
│   ├── jd_parser.py          # Job description parsing
│   ├── resume_parser.py      # Resume file parsing
│   ├── keyword_extractor.py  # NLP keyword extraction
│   ├── skill_matcher.py      # Multi-level keyword matching
│   ├── ats_scorer.py         # Weighted ATS scoring model
│   ├── resume_rewriter.py    # Resume tailoring engine
│   └── export_handler.py     # DOCX/PDF generation
├── data/
│   ├── sample_jds/           # Sample job descriptions
│   ├── sample_resumes/       # Sample resumes for testing
│   └── skill_dictionaries/   # Categorized skill databases
├── outputs/                  # Generated files
└── tests/                    # Unit tests
```

## 📊 ATS Scoring Model

The ATS score is computed using 8 weighted factors:

| Factor | Weight | Description |
|--------|--------|-------------|
| Keyword Match | 30% | % of JD keywords found in resume |
| Required Skills | 20% | Technical skills coverage |
| Section Completeness | 10% | Presence of standard resume sections |
| Action Verbs | 10% | JD action verbs used in resume |
| Title Alignment | 10% | Role title match |
| Education Match | 8% | Degree and field alignment |
| Formatting | 5% | Readability and structure |
| Experience Relevance | 7% | Years and domain alignment |

> ⚠️ **Note:** This is a practical approximation, not a replica of any real ATS algorithm.

## 📸 Sample Output

**Before Optimization:** 48.2 / 100 (Poor)
**After Optimization:** 79.5 / 100 (Good)
**Improvement:** +31.3 points

## 🔮 Future Enhancements

- [ ] Multiple JD comparison mode
- [ ] LLM-powered resume rewriting (GPT-4/Gemini)
- [ ] Cover letter generation
- [ ] LinkedIn profile optimization
- [ ] Chrome extension for job sites
- [ ] Multilingual resume support

## 📝 License

MIT License — see [LICENSE](LICENSE) for details.

## 👤 Author

**Sanman Kadam** — [LinkedIn](https://linkedin.com/in/yourprofile) | [GitHub](https://github.com/yourprofile)
