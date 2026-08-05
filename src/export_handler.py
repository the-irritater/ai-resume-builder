"""
export_handler.py — Generate downloadable resume files (DOCX and PDF).

Provides clean, ATS-friendly document formatting for the tailored resume.
"""

import io
import re


def generate_docx(resume_text: str, candidate_name: str = "Candidate") -> bytes:
    """
    Generate a DOCX file from tailored resume text.

    The output uses a clean, ATS-friendly format with:
    - Standard fonts (Calibri)
    - Clear section headings
    - Proper spacing
    - No tables, columns, or graphics (ATS-safe)

    Args:
        resume_text: Complete tailored resume text.
        candidate_name: Name for the document title.

    Returns:
        DOCX file as bytes (ready for st.download_button).
    """
    try:
        from docx import Document
        from docx.shared import Pt, Inches, RGBColor
        from docx.enum.text import WD_ALIGN_PARAGRAPH
    except ImportError:
        raise ImportError(
            "python-docx is required for DOCX export. "
            "Install with: pip install python-docx"
        )

    doc = Document()

    # Set default font
    style = doc.styles['Normal']
    font = style.font
    font.name = 'Calibri'
    font.size = Pt(11)
    font.color.rgb = RGBColor(0x33, 0x33, 0x33)

    # Set narrow margins
    for section in doc.sections:
        section.top_margin = Inches(0.5)
        section.bottom_margin = Inches(0.5)
        section.left_margin = Inches(0.6)
        section.right_margin = Inches(0.6)

    # Parse the resume text into sections
    lines = resume_text.split('\n')
    i = 0

    # Section header patterns
    section_headers = {
        'SUMMARY', 'EXPERIENCE', 'EDUCATION', 'SKILLS',
        'CERTIFICATIONS', 'PROJECTS', 'AWARDS', 'VOLUNTEER',
        'PUBLICATIONS', 'PROFESSIONAL SUMMARY', 'WORK EXPERIENCE',
        'TECHNICAL SKILLS', 'CORE COMPETENCIES',
    }

    while i < len(lines):
        line = lines[i].strip()

        if not line:
            i += 1
            continue

        # Check if this is a candidate name (first non-empty line)
        if i <= 2 and len(line) < 60 and not line.startswith('-'):
            # Could be name or title
            if i == 0 or (i == 1 and len(lines[0].strip()) == 0):
                # Name
                para = doc.add_paragraph()
                para.alignment = WD_ALIGN_PARAGRAPH.CENTER
                run = para.add_run(line)
                run.bold = True
                run.font.size = Pt(18)
                run.font.color.rgb = RGBColor(0x1a, 0x1a, 0x2e)
            elif '|' in line or '@' in line:
                # Contact info
                para = doc.add_paragraph()
                para.alignment = WD_ALIGN_PARAGRAPH.CENTER
                run = para.add_run(line)
                run.font.size = Pt(9)
                run.font.color.rgb = RGBColor(0x66, 0x66, 0x66)
            else:
                # Role title
                para = doc.add_paragraph()
                para.alignment = WD_ALIGN_PARAGRAPH.CENTER
                run = para.add_run(line)
                run.font.size = Pt(13)
                run.font.color.rgb = RGBColor(0x44, 0x44, 0x44)
            i += 1
            continue

        # Check if this is a section header
        if line.upper() in section_headers or (
            line.isupper() and len(line) < 40
        ):
            para = doc.add_paragraph()
            run = para.add_run(line.upper())
            run.bold = True
            run.font.size = Pt(12)
            run.font.color.rgb = RGBColor(0x1a, 0x1a, 0x2e)

            # Add a thin line under the header
            para.paragraph_format.space_after = Pt(2)
            para_border = doc.add_paragraph()
            para_border.paragraph_format.space_before = Pt(0)
            para_border.paragraph_format.space_after = Pt(4)
            run_border = para_border.add_run('_' * 80)
            run_border.font.size = Pt(2)
            run_border.font.color.rgb = RGBColor(0xCC, 0xCC, 0xCC)

            i += 1
            continue

        # Check if this is a bullet point
        if line.startswith(('-', '*', '•')):
            bullet_text = line.lstrip('-*• ').strip()
            para = doc.add_paragraph(bullet_text, style='List Bullet')
            para.paragraph_format.space_before = Pt(1)
            para.paragraph_format.space_after = Pt(1)
            i += 1
            continue

        # Check if this looks like a job title/company line
        if '|' in line and any(char.isdigit() for char in line):
            para = doc.add_paragraph()
            run = para.add_run(line)
            run.bold = True
            run.font.size = Pt(11)
            para.paragraph_format.space_before = Pt(6)
            i += 1
            continue

        # Default: regular paragraph
        para = doc.add_paragraph(line)
        para.paragraph_format.space_before = Pt(1)
        para.paragraph_format.space_after = Pt(1)
        i += 1

    # Save to bytes buffer
    buffer = io.BytesIO()
    doc.save(buffer)
    buffer.seek(0)
    return buffer.getvalue()


def generate_pdf(resume_text: str, candidate_name: str = "Candidate") -> bytes:
    """
    Generate a PDF file from tailored resume text.

    Uses fpdf2 for lightweight PDF generation without external dependencies.

    Args:
        resume_text: Complete tailored resume text.
        candidate_name: Name for the document title.

    Returns:
        PDF file as bytes (ready for st.download_button).
    """
    try:
        from fpdf import FPDF
    except ImportError:
        raise ImportError(
            "fpdf2 is required for PDF export. "
            "Install with: pip install fpdf2"
        )

    class ResumePDF(FPDF):
        def header(self):
            pass  # No header for resume

        def footer(self):
            pass  # No footer for resume

    pdf = ResumePDF()
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=15)

    # Set margins
    pdf.set_margins(15, 10, 15)

    def _sanitize(text: str) -> str:
        """Strip non-ASCII chars that Helvetica can't render."""
        return text.encode('ascii', errors='ignore').decode('ascii')

    section_headers = {
        'SUMMARY', 'EXPERIENCE', 'EDUCATION', 'SKILLS',
        'CERTIFICATIONS', 'PROJECTS', 'AWARDS', 'VOLUNTEER',
        'PUBLICATIONS', 'PROFESSIONAL SUMMARY', 'WORK EXPERIENCE',
        'TECHNICAL SKILLS', 'CORE COMPETENCIES',
    }

    lines = resume_text.split('\n')
    is_first_line = True

    for idx, line in enumerate(lines):
        line = _sanitize(line)
        line = line.strip()

        if not line:
            pdf.ln(3)
            continue

        # Candidate name (first line)
        if is_first_line:
            pdf.set_font('Helvetica', 'B', 18)
            pdf.set_text_color(26, 26, 46)
            pdf.cell(0, 10, line, align='C', new_x="LMARGIN", new_y="NEXT")
            is_first_line = False
            continue

        # Contact info (contains | or @)
        if ('|' in line or '@' in line) and idx <= 3:
            pdf.set_font('Helvetica', '', 9)
            pdf.set_text_color(100, 100, 100)
            pdf.cell(0, 5, line, align='C', new_x="LMARGIN", new_y="NEXT")
            continue

        # Role title (second line, short)
        if idx <= 2 and len(line) < 50:
            pdf.set_font('Helvetica', '', 13)
            pdf.set_text_color(68, 68, 68)
            pdf.cell(0, 7, line, align='C', new_x="LMARGIN", new_y="NEXT")
            pdf.ln(3)
            continue

        # Section headers
        if line.upper() in section_headers or (line.isupper() and len(line) < 40):
            pdf.ln(4)
            pdf.set_font('Helvetica', 'B', 12)
            pdf.set_text_color(26, 26, 46)
            pdf.cell(0, 7, line.upper(), new_x="LMARGIN", new_y="NEXT")
            # Underline
            pdf.set_draw_color(180, 180, 180)
            pdf.line(15, pdf.get_y(), 195, pdf.get_y())
            pdf.ln(3)
            continue

        # Bullet points
        if line.startswith(('-', '*', '•')):
            bullet_text = line.lstrip('-*• ').strip()
            pdf.set_font('Helvetica', '', 10)
            pdf.set_text_color(50, 50, 50)
            try:
                pdf.multi_cell(0, 5, '  - ' + bullet_text)
            except Exception:
                pass
            continue

        # Job title/company lines
        if '|' in line and any(char.isdigit() for char in line):
            pdf.set_font('Helvetica', 'B', 11)
            pdf.set_text_color(33, 33, 33)
            try:
                pdf.cell(0, 7, line, new_x="LMARGIN", new_y="NEXT")
            except Exception:
                pass
            continue

        # Default text
        pdf.set_font('Helvetica', '', 10)
        pdf.set_text_color(50, 50, 50)
        try:
            pdf.multi_cell(0, 5, line)
        except Exception:
            pass

    # Return as bytes (fpdf2 returns bytearray, Streamlit needs bytes)
    return bytes(pdf.output())


# ---------------------------------------------------------------------------
# Premium PDF templates
# ---------------------------------------------------------------------------

# 11 templates: each is (display_name, theme_dict)
TEMPLATES = {
    "classic":        ("Classic",          {"hdr": (26,26,46),   "accent": (26,26,46),   "bar": (180,180,180), "body": (50,50,50)}),
    "modern":         ("Modern Teal",       {"hdr": (26,83,92),   "accent": (26,83,92),   "bar": (26,163,170),  "body": (40,40,40)}),
    "executive":      ("Executive Navy",    {"hdr": (10,20,50),   "accent": (10,20,50),   "bar": (180,150,60),  "body": (33,33,33)}),
    "minimal":        ("Minimal",           {"hdr": (20,20,20),   "accent": (20,20,20),   "bar": (210,210,210), "body": (60,60,60)}),
    "technical":      ("Technical",         {"hdr": (0,50,0),     "accent": (0,80,0),     "bar": (80,160,80),   "body": (40,40,40)}),
    "data_scientist": ("Data Scientist",     {"hdr": (20,60,120),  "accent": (20,60,120),  "bar": (60,130,200),  "body": (40,40,40)}),
    "consultant":     ("Consultant",        {"hdr": (60,30,90),   "accent": (60,30,90),   "bar": (150,80,200),  "body": (45,45,45)}),
    "mba":            ("MBA Professional",  {"hdr": (80,40,10),   "accent": (80,40,10),   "bar": (180,100,30),  "body": (40,40,40)}),
    "creative":       ("Creative",          {"hdr": (160,20,80),  "accent": (160,20,80),  "bar": (220,60,120),  "body": (40,40,40)}),
    "academic":       ("Academic",          {"hdr": (30,30,30),   "accent": (50,50,120),  "bar": (150,150,200), "body": (55,55,55)}),
    "student":        ("Student",           {"hdr": (0,100,80),   "accent": (0,120,100),  "bar": (80,200,180),  "body": (45,45,45)}),
}


def get_template_names() -> dict:
    """Return {key: display_name} for the UI template selector."""
    return {k: v[0] for k, v in TEMPLATES.items()}


def generate_premium_pdf(
    resume_text: str,
    candidate_name: str = "Candidate",
    template: str = "modern",
) -> bytes:
    """
    Generate a styled premium PDF using one of 11 templates.

    Args:
        resume_text:    Complete tailored resume text.
        candidate_name: Name for the document title.
        template:       One of the keys in TEMPLATES.

    Returns:
        PDF file as bytes.
    """
    try:
        from fpdf import FPDF
    except ImportError:
        raise ImportError("fpdf2 required: pip install fpdf2")

    theme = TEMPLATES.get(template, TEMPLATES["modern"])[1]
    hdr_rgb   = theme["hdr"]
    accent_rgb = theme["accent"]
    bar_rgb    = theme["bar"]
    body_rgb   = theme["body"]

    section_headers = {
        "SUMMARY", "EXPERIENCE", "EDUCATION", "SKILLS",
        "CERTIFICATIONS", "PROJECTS", "AWARDS", "VOLUNTEER",
        "PUBLICATIONS", "PROFESSIONAL SUMMARY", "WORK EXPERIENCE",
        "TECHNICAL SKILLS", "CORE COMPETENCIES",
    }

    def _san(t: str) -> str:
        return t.encode("ascii", errors="ignore").decode("ascii")

    class PremiumPDF(FPDF):
        def header(self): pass
        def footer(self): pass

    pdf = PremiumPDF()
    pdf.add_page()
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.set_margins(15, 10, 15)

    # ---- Colored header block ----
    pdf.set_fill_color(*hdr_rgb)
    pdf.rect(0, 0, 210, 38, style="F")

    lines = resume_text.split("\n")
    first_lines = [l.strip() for l in lines[:5] if l.strip()]
    name_line    = first_lines[0] if first_lines else _san(candidate_name)
    title_line   = first_lines[1] if len(first_lines) > 1 and len(first_lines[1]) < 55 else ""
    contact_line = next((l for l in first_lines[1:4] if "@" in l or "|" in l), "")

    pdf.set_y(8)
    pdf.set_font("Helvetica", "B", 20)
    pdf.set_text_color(255, 255, 255)
    pdf.cell(0, 10, _san(name_line), align="C", new_x="LMARGIN", new_y="NEXT")

    if title_line and title_line != contact_line:
        pdf.set_font("Helvetica", "", 11)
        pdf.set_text_color(220, 220, 220)
        pdf.cell(0, 7, _san(title_line), align="C", new_x="LMARGIN", new_y="NEXT")

    if contact_line:
        pdf.set_font("Helvetica", "", 8)
        pdf.set_text_color(200, 200, 200)
        pdf.cell(0, 6, _san(contact_line), align="C", new_x="LMARGIN", new_y="NEXT")

    pdf.set_y(42)
    pdf.ln(2)

    # ---- Body ----
    header_done = {name_line, title_line, contact_line}

    for line in lines:
        line_s = _san(line)
        line_strip = line_s.strip()
        if not line_strip:
            pdf.ln(2)
            continue
        if line_strip in header_done:
            continue

        # Section header
        if line_strip.upper() in section_headers or (line_strip.isupper() and 2 < len(line_strip) < 40):
            pdf.ln(3)
            pdf.set_font("Helvetica", "B", 11)
            pdf.set_text_color(*accent_rgb)
            pdf.cell(0, 7, line_strip.upper(), new_x="LMARGIN", new_y="NEXT")
            pdf.set_draw_color(*bar_rgb)
            pdf.set_line_width(0.5)
            pdf.line(15, pdf.get_y(), 195, pdf.get_y())
            pdf.ln(2)
            continue

        # Bullet
        if line_strip.startswith(("-", "*", "•")):
            bullet_text = line_strip.lstrip("-*• ").strip()
            pdf.set_font("Helvetica", "", 9)
            pdf.set_text_color(*body_rgb)
            try:
                pdf.multi_cell(0, 5, "  • " + bullet_text)
            except Exception:
                pass
            continue

        # Job/company line
        if "|" in line_strip and any(c.isdigit() for c in line_strip):
            pdf.set_font("Helvetica", "B", 10)
            pdf.set_text_color(*accent_rgb)
            try:
                pdf.cell(0, 6, line_strip, new_x="LMARGIN", new_y="NEXT")
            except Exception:
                pass
            continue

        # Default
        pdf.set_font("Helvetica", "", 9)
        pdf.set_text_color(*body_rgb)
        try:
            pdf.multi_cell(0, 5, line_strip)
        except Exception:
            pass

    return bytes(pdf.output())


def generate_analysis_report(
    ats_before: dict,
    ats_after: dict,
    match_results: dict,
    tailoring_results: dict,
) -> str:
    """
    Generate a text-based analysis report comparing before/after scores.

    Args:
        ats_before: ATS score results before optimization.
        ats_after: ATS score results after optimization.
        match_results: Keyword match results.
        tailoring_results: Resume tailoring results.

    Returns:
        Formatted report string.
    """
    report = []
    report.append("=" * 60)
    report.append("AI RESUME BUILDER — ATS OPTIMIZATION REPORT")
    report.append("=" * 60)

    # Score comparison
    before = ats_before.get('total_score', 0)
    after = ats_after.get('total_score', 0)
    improvement = after - before

    report.append(f"\nATS Score BEFORE: {before}/100 ({ats_before.get('grade', 'N/A')})")
    report.append(f"ATS Score AFTER:  {after}/100 ({ats_after.get('grade', 'N/A')})")
    report.append(f"Improvement:      +{improvement:.1f} points")

    # Breakdown comparison
    report.append(f"\n{'Factor':<25} {'Before':>8} {'After':>8} {'Change':>8}")
    report.append("-" * 55)

    before_bd = ats_before.get('breakdown', {})
    after_bd = ats_after.get('breakdown', {})

    for factor in before_bd:
        b = before_bd.get(factor, 0)
        a = after_bd.get(factor, 0)
        change = a - b
        sign = '+' if change > 0 else ''
        report.append(f"{factor:<25} {b:>7.1f}% {a:>7.1f}% {sign}{change:>6.1f}%")

    # Keywords
    matched = match_results.get('matched', [])
    missing = match_results.get('missing', [])
    partial = match_results.get('partial', [])

    report.append(f"\nKEYWORD ANALYSIS")
    report.append(f"Matched:  {len(matched)} keywords")
    report.append(f"Partial:  {len(partial)} keywords")
    report.append(f"Missing:  {len(missing)} keywords")

    # Changes made
    changes = tailoring_results.get('changes_made', [])
    if changes:
        report.append(f"\nCHANGES APPLIED ({len(changes)}):")
        for change in changes:
            report.append(f"  - {change}")

    # Keywords added
    added = tailoring_results.get('keywords_added', [])
    if added:
        report.append(f"\nKEYWORDS ADDED ({len(added)}):")
        report.append(f"  {', '.join(added)}")

    # Suggestions
    suggestions = ats_after.get('suggestions', [])
    if suggestions:
        report.append(f"\nFURTHER SUGGESTIONS:")
        for i, sug in enumerate(suggestions, 1):
            report.append(f"  {i}. {sug}")

    report.append("\n" + "=" * 60)
    return '\n'.join(report)
