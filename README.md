# AI Resume Builder & Tailoring Application

Full-stack Streamlit web application utilizing Large Language Models (LLMs) to analyze job descriptions, quantify ATS keyword alignment, generate tailored resume content, and process export formatting.

## Application Architecture

```
User Input (PDF / Job Description) -> LLM Prompt Engine -> ATS Matching Score -> PDF/Word Export
```

## Core Module Matrix

| Module | Location | Primary Responsibilities |
|---|---|---|
| Streamlit Web Interface | `app.py` | Multi-step user workflow, file uploaders, live preview components |
| ATS Scoring Engine | `src/ats_scanner.py` | TF-IDF and LLM semantic alignment between resume and job description |
| Prompt Generation Handler | `src/llm_prompts.py` | Structured prompts for bullet point enhancement and cover letter generation |
| PDF & Word Exporters | `src/export_handler.py` | ReportLab and python-docx template compilation |
| Payment Integration | `src/payment.py` | Subscription and pay-per-export transaction handling |

## Project Structure

```
ai-resume-builder/
├── src/
│   ├── ats_scanner.py
│   ├── export_handler.py
│   ├── llm_prompts.py
│   └── payment.py
├── data/
├── outputs/
├── .env.example
├── Dockerfile
├── app.py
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
# Edit .env and supply your OPENAI_API_KEY
```

### Launch Local Server
```bash
streamlit run app.py
```

### Run Containerized Service via Docker
```bash
docker build -t ai-resume-builder .
docker run -p 8501:8501 --env-file .env ai-resume-builder
```

## Author

Sanman Kadam  
MSc Statistics | Data Analyst
