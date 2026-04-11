"""
app.py — AI Resume Builder: Streamlit Dashboard

Main entry point for the AI Resume Builder application.
Run with: streamlit run app.py
"""

import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
import json
import sys
import os

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.jd_parser import parse_jd, get_requirements_text
from src.resume_parser import parse_resume, check_section_completeness
from src.keyword_extractor import extract_keywords, get_required_vs_preferred
from src.skill_matcher import match_keywords
from src.ats_scorer import calculate_ats_score
from src.resume_rewriter import tailor_resume
from src.export_handler import generate_docx, generate_pdf, generate_analysis_report


# ---------------------------------------------------------------------------
# Page configuration
# ---------------------------------------------------------------------------

st.set_page_config(
    page_title="AI Resume Builder | ATS Score Optimizer",
    page_icon="🎯",
    layout="wide",
    initial_sidebar_state="expanded",
)


# ---------------------------------------------------------------------------
# Custom CSS for premium look
# ---------------------------------------------------------------------------

st.markdown("""
<style>
    /* Import Google Font */
    @import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');

    /* Global styles */
    .stApp {
        font-family: 'Inter', sans-serif;
    }

    /* Main header */
    .main-header {
        background: linear-gradient(135deg, #0f0c29 0%, #302b63 50%, #24243e 100%);
        padding: 2rem 2.5rem;
        border-radius: 16px;
        margin-bottom: 2rem;
        text-align: center;
        box-shadow: 0 8px 32px rgba(48, 43, 99, 0.3);
    }
    .main-header h1 {
        color: #ffffff;
        font-size: 2.2rem;
        font-weight: 800;
        margin: 0;
        letter-spacing: -0.5px;
    }
    .main-header p {
        color: #b8b5ff;
        font-size: 1rem;
        margin-top: 0.5rem;
        font-weight: 300;
    }

    /* Score card */
    .score-card {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        padding: 1.5rem;
        border-radius: 16px;
        text-align: center;
        color: white;
        box-shadow: 0 8px 25px rgba(102, 126, 234, 0.3);
        transition: transform 0.2s ease;
    }
    .score-card:hover {
        transform: translateY(-2px);
    }
    .score-card.before {
        background: linear-gradient(135deg, #f093fb 0%, #f5576c 100%);
        box-shadow: 0 8px 25px rgba(245, 87, 108, 0.3);
    }
    .score-card.after {
        background: linear-gradient(135deg, #4facfe 0%, #00f2fe 100%);
        box-shadow: 0 8px 25px rgba(79, 172, 254, 0.3);
    }
    .score-number {
        font-size: 3rem;
        font-weight: 800;
        line-height: 1;
    }
    .score-label {
        font-size: 0.85rem;
        font-weight: 500;
        text-transform: uppercase;
        letter-spacing: 1px;
        opacity: 0.9;
        margin-top: 0.3rem;
    }
    .score-grade {
        font-size: 1rem;
        font-weight: 600;
        margin-top: 0.3rem;
    }

    /* Improvement badge */
    .improvement-badge {
        background: linear-gradient(135deg, #11998e 0%, #38ef7d 100%);
        padding: 1rem 1.5rem;
        border-radius: 12px;
        text-align: center;
        color: white;
        box-shadow: 0 4px 15px rgba(56, 239, 125, 0.3);
    }
    .improvement-number {
        font-size: 2.2rem;
        font-weight: 800;
    }

    /* Keyword badges */
    .keyword-matched {
        display: inline-block;
        background: rgba(56, 239, 125, 0.15);
        color: #0d7a3e;
        padding: 4px 12px;
        border-radius: 20px;
        font-size: 0.82rem;
        font-weight: 500;
        margin: 3px;
        border: 1px solid rgba(56, 239, 125, 0.3);
    }
    .keyword-missing {
        display: inline-block;
        background: rgba(245, 87, 108, 0.12);
        color: #c0392b;
        padding: 4px 12px;
        border-radius: 20px;
        font-size: 0.82rem;
        font-weight: 500;
        margin: 3px;
        border: 1px solid rgba(245, 87, 108, 0.3);
    }
    .keyword-partial {
        display: inline-block;
        background: rgba(241, 196, 15, 0.15);
        color: #7d6608;
        padding: 4px 12px;
        border-radius: 20px;
        font-size: 0.82rem;
        font-weight: 500;
        margin: 3px;
        border: 1px solid rgba(241, 196, 15, 0.3);
    }

    /* Section cards */
    .section-card {
        background: #ffffff;
        border: 1px solid #e8e8f0;
        border-radius: 12px;
        padding: 1.5rem;
        margin-bottom: 1rem;
        box-shadow: 0 2px 8px rgba(0,0,0,0.04);
    }
    .section-card h3 {
        color: #302b63;
        font-weight: 700;
        margin-bottom: 0.8rem;
        font-size: 1.1rem;
    }

    /* Suggestion list */
    .suggestion-item {
        background: #f8f7ff;
        border-left: 4px solid #667eea;
        padding: 0.8rem 1rem;
        margin-bottom: 0.5rem;
        border-radius: 0 8px 8px 0;
        font-size: 0.9rem;
        color: #333;
    }

    /* Tab styling */
    .stTabs [data-baseweb="tab-list"] {
        gap: 8px;
    }
    .stTabs [data-baseweb="tab"] {
        border-radius: 8px;
        padding: 8px 20px;
        font-weight: 500;
    }

    /* Sidebar */
    [data-testid="stSidebar"] {
        background: linear-gradient(180deg, #f8f7ff 0%, #eee8ff 100%);
    }
    [data-testid="stSidebar"] h1 {
        color: #302b63;
        font-size: 1.3rem;
    }

    /* Hide Streamlit branding */
    #MainMenu {visibility: hidden;}
    footer {visibility: hidden;}

    /* Text area styling */
    .stTextArea textarea {
        border-radius: 10px;
        border: 2px solid #e0ddf5;
        font-family: 'Inter', sans-serif;
        font-size: 0.9rem;
    }
    .stTextArea textarea:focus {
        border-color: #667eea;
        box-shadow: 0 0 0 3px rgba(102, 126, 234, 0.15);
    }

    /* Download button */
    .stDownloadButton button {
        background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
        color: white;
        border: none;
        border-radius: 10px;
        font-weight: 600;
        padding: 0.6rem 1.5rem;
        transition: all 0.2s ease;
    }
    .stDownloadButton button:hover {
        transform: translateY(-1px);
        box-shadow: 0 4px 15px rgba(102, 126, 234, 0.4);
    }
</style>
""", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Header
# ---------------------------------------------------------------------------

st.markdown("""
<div class="main-header">
    <h1>🎯 AI Resume Builder</h1>
    <p>Tailored to Job Descriptions with ATS Score Estimation</p>
</div>
""", unsafe_allow_html=True)


# ---------------------------------------------------------------------------
# Sidebar — Input section
# ---------------------------------------------------------------------------

with st.sidebar:
    st.markdown("## 📋 Inputs")

    # Load sample data buttons
    st.markdown("#### Quick Start — Load Samples")
    col_s1, col_s2 = st.columns(2)

    sample_jd_text = ""
    sample_resume_text = ""

    with col_s1:
        if st.button("📄 Sample JD", use_container_width=True):
            try:
                base_dir = os.path.dirname(os.path.abspath(__file__))
                jd_path = os.path.join(base_dir, "data", "sample_jds", "data_analyst_techcorp.txt")
                with open(jd_path, "r") as f:
                    st.session_state['sample_jd'] = f.read()
            except Exception as e:
                st.session_state['sample_jd'] = f"Failed to load: {str(e)}"

    with col_s2:
        if st.button("📋 Sample Resume", use_container_width=True):
            try:
                base_dir = os.path.dirname(os.path.abspath(__file__))
                cv_path = os.path.join(base_dir, "data", "sample_resumes", "sample_resume_moderate.txt")
                with open(cv_path, "r") as f:
                    st.session_state['sample_resume'] = f.read()
            except Exception as e:
                st.session_state['sample_resume'] = f"Failed to load: {str(e)}"

    st.markdown("---")

    # Settings
    st.markdown("#### ⚙️ Settings")
    use_semantic = st.checkbox(
        "Enable Semantic Matching",
        value=False,
        help="Uses sentence-transformers for deeper matching. Slower but more accurate."
    )
    fuzzy_threshold = st.slider(
        "Fuzzy Match Threshold",
        min_value=60, max_value=100, value=80,
        help="Minimum similarity score for fuzzy keyword matching (higher = stricter)"
    )

    st.markdown("---")
    st.markdown(
        "#### 💡 How it works\n"
        "1. Paste a **Job Description**\n"
        "2. Paste your **Resume** or upload a file\n"
        "3. Click **Analyze**\n"
        "4. Review your ATS score and suggestions\n"
        "5. Download your tailored resume"
    )


# ---------------------------------------------------------------------------
# Main content — Input tabs
# ---------------------------------------------------------------------------

input_tab, results_tab, tailored_tab, export_tab = st.tabs([
    "📝 Input", "📊 Analysis", "✏️ Tailored Resume", "📥 Export"
])

with input_tab:
    col1, col2 = st.columns(2)

    with col1:
        st.markdown("### 📄 Job Description")
        jd_input = st.text_area(
            "Paste the job description here",
            value=st.session_state.get('sample_jd', ''),
            height=400,
            placeholder="Paste the full job description including responsibilities, requirements, and preferred qualifications...",
            key="jd_input",
        )

    with col2:
        st.markdown("### 📋 Your Resume")

        # File upload option
        uploaded_file = st.file_uploader(
            "Upload resume (PDF or DOCX)",
            type=["pdf", "docx", "txt"],
            key="file_upload",
        )

        resume_input = st.text_area(
            "Or paste your resume text",
            value=st.session_state.get('sample_resume', ''),
            height=350,
            placeholder="Paste your complete resume text here...",
            key="resume_input",
        )

    # Handle file upload
    if uploaded_file:
        file_ext = uploaded_file.name.split('.')[-1].lower()
        try:
            if file_ext == 'pdf':
                parsed = parse_resume(uploaded_file.getvalue(), input_type='pdf')
                resume_input = parsed['cleaned']
                st.success(f"✅ Parsed PDF: {uploaded_file.name}")
            elif file_ext == 'docx':
                parsed = parse_resume(uploaded_file.getvalue(), input_type='docx')
                resume_input = parsed['cleaned']
                st.success(f"✅ Parsed DOCX: {uploaded_file.name}")
            elif file_ext == 'txt':
                resume_input = uploaded_file.getvalue().decode('utf-8')
                st.success(f"✅ Loaded TXT: {uploaded_file.name}")
        except Exception as e:
            st.error(f"Error parsing file: {str(e)}")

    # Analyze button
    st.markdown("")
    analyze_clicked = st.button(
        "🔍 Analyze & Optimize Resume",
        type="primary",
        use_container_width=True,
    )

    if analyze_clicked:
        if not jd_input.strip():
            st.error("Please paste a job description.")
        elif not resume_input.strip():
            st.error("Please paste your resume or upload a file.")
        else:
            with st.spinner("Analyzing your resume against the job description..."):
                # --- Run the full pipeline ---

                # Step 1: Parse JD
                parsed_jd = parse_jd(jd_input)

                # Step 2: Parse Resume
                parsed_resume = parse_resume(resume_input, input_type='text')

                # Step 3: Extract keywords from JD
                jd_keywords = extract_keywords(parsed_jd['full_text'])

                # Step 4: Match keywords
                match_results = match_keywords(
                    jd_keywords,
                    parsed_resume['cleaned'],
                    fuzzy_threshold=fuzzy_threshold,
                    use_semantic=use_semantic,
                )

                # Step 5: Calculate BEFORE ATS score
                ats_before = calculate_ats_score(
                    match_results, parsed_resume, parsed_jd, jd_keywords
                )

                # Step 6: Tailor resume
                tailoring_results = tailor_resume(
                    parsed_resume, match_results, jd_keywords, parsed_jd
                )

                # Step 7: Parse tailored resume and recalculate
                parsed_tailored = parse_resume(
                    tailoring_results['tailored_text'], input_type='text'
                )
                match_results_after = match_keywords(
                    jd_keywords,
                    parsed_tailored['cleaned'],
                    fuzzy_threshold=fuzzy_threshold,
                    use_semantic=use_semantic,
                )
                ats_after = calculate_ats_score(
                    match_results_after, parsed_tailored, parsed_jd, jd_keywords
                )

                # Store results in session state
                st.session_state['analysis_complete'] = True
                st.session_state['parsed_jd'] = parsed_jd
                st.session_state['parsed_resume'] = parsed_resume
                st.session_state['jd_keywords'] = jd_keywords
                st.session_state['match_results'] = match_results
                st.session_state['ats_before'] = ats_before
                st.session_state['ats_after'] = ats_after
                st.session_state['tailoring_results'] = tailoring_results
                st.session_state['match_results_after'] = match_results_after

            st.success("✅ Analysis complete! Check the **Analysis** and **Tailored Resume** tabs.")


# ---------------------------------------------------------------------------
# Results tab
# ---------------------------------------------------------------------------

with results_tab:
    if not st.session_state.get('analysis_complete'):
        st.info("👆 Paste a job description and resume in the **Input** tab, then click **Analyze**.")
    else:
        ats_before = st.session_state['ats_before']
        ats_after = st.session_state['ats_after']
        match_results = st.session_state['match_results']
        jd_keywords = st.session_state['jd_keywords']

        # --- Score overview ---
        st.markdown("### 📊 ATS Score Comparison")

        col_before, col_imp, col_after = st.columns([2, 1, 2])

        with col_before:
            before_score = ats_before['total_score']
            st.markdown(f"""
            <div class="score-card before">
                <div class="score-label">Before Optimization</div>
                <div class="score-number">{before_score}</div>
                <div class="score-grade">{ats_before['grade']}</div>
            </div>
            """, unsafe_allow_html=True)

        with col_imp:
            improvement = ats_after['total_score'] - ats_before['total_score']
            st.markdown(f"""
            <div class="improvement-badge" style="margin-top: 1rem;">
                <div class="score-label">Improvement</div>
                <div class="improvement-number">{improvement:+.1f}</div>
                <div class="score-label">Points</div>
            </div>
            """, unsafe_allow_html=True)

        with col_after:
            after_score = ats_after['total_score']
            st.markdown(f"""
            <div class="score-card after">
                <div class="score-label">After Optimization</div>
                <div class="score-number">{after_score}</div>
                <div class="score-grade">{ats_after['grade']}</div>
            </div>
            """, unsafe_allow_html=True)

        st.markdown("")

        # --- Score breakdown chart ---
        st.markdown("### 📈 Score Breakdown")

        before_bd = ats_before['breakdown']
        after_bd = ats_after['breakdown']

        factors = list(before_bd.keys())
        factor_labels = [f.replace('_', ' ').title() for f in factors]
        before_vals = [before_bd[f] for f in factors]
        after_vals = [after_bd[f] for f in factors]

        fig_bar = go.Figure()
        fig_bar.add_trace(go.Bar(
            name='Before',
            x=factor_labels,
            y=before_vals,
            marker_color='#f5576c',
            marker_line_width=0,
            opacity=0.85,
        ))
        fig_bar.add_trace(go.Bar(
            name='After',
            x=factor_labels,
            y=after_vals,
            marker_color='#4facfe',
            marker_line_width=0,
            opacity=0.85,
        ))
        fig_bar.update_layout(
            barmode='group',
            plot_bgcolor='rgba(0,0,0,0)',
            paper_bgcolor='rgba(0,0,0,0)',
            font=dict(family='Inter', size=12),
            legend=dict(
                orientation='h', yanchor='bottom', y=1.02,
                xanchor='right', x=1
            ),
            margin=dict(l=20, r=20, t=40, b=20),
            yaxis=dict(
                title='Score (%)',
                range=[0, 105],
                gridcolor='rgba(0,0,0,0.05)',
            ),
            xaxis=dict(tickangle=-30),
            height=380,
        )
        st.plotly_chart(fig_bar, use_container_width=True)

        # --- Gauge charts ---
        st.markdown("### 🎯 ATS Score Gauges")
        col_g1, col_g2 = st.columns(2)

        with col_g1:
            fig_gauge_before = go.Figure(go.Indicator(
                mode="gauge+number",
                value=before_score,
                title={'text': "BEFORE", 'font': {'size': 16, 'family': 'Inter'}},
                gauge={
                    'axis': {'range': [0, 100], 'tickwidth': 2},
                    'bar': {'color': "#f5576c"},
                    'bgcolor': "white",
                    'steps': [
                        {'range': [0, 50], 'color': 'rgba(245,87,108,0.1)'},
                        {'range': [50, 70], 'color': 'rgba(241,196,15,0.1)'},
                        {'range': [70, 85], 'color': 'rgba(79,172,254,0.1)'},
                        {'range': [85, 100], 'color': 'rgba(56,239,125,0.1)'},
                    ],
                    'threshold': {
                        'line': {'color': "#f5576c", 'width': 4},
                        'thickness': 0.8,
                        'value': before_score,
                    },
                },
            ))
            fig_gauge_before.update_layout(
                height=250, margin=dict(l=20, r=20, t=50, b=20),
                paper_bgcolor='rgba(0,0,0,0)',
                font=dict(family='Inter'),
            )
            st.plotly_chart(fig_gauge_before, use_container_width=True)

        with col_g2:
            fig_gauge_after = go.Figure(go.Indicator(
                mode="gauge+number",
                value=after_score,
                title={'text': "AFTER", 'font': {'size': 16, 'family': 'Inter'}},
                gauge={
                    'axis': {'range': [0, 100], 'tickwidth': 2},
                    'bar': {'color': "#4facfe"},
                    'bgcolor': "white",
                    'steps': [
                        {'range': [0, 50], 'color': 'rgba(245,87,108,0.1)'},
                        {'range': [50, 70], 'color': 'rgba(241,196,15,0.1)'},
                        {'range': [70, 85], 'color': 'rgba(79,172,254,0.1)'},
                        {'range': [85, 100], 'color': 'rgba(56,239,125,0.1)'},
                    ],
                    'threshold': {
                        'line': {'color': "#4facfe", 'width': 4},
                        'thickness': 0.8,
                        'value': after_score,
                    },
                },
            ))
            fig_gauge_after.update_layout(
                height=250, margin=dict(l=20, r=20, t=50, b=20),
                paper_bgcolor='rgba(0,0,0,0)',
                font=dict(family='Inter'),
            )
            st.plotly_chart(fig_gauge_after, use_container_width=True)

        # --- Keywords section ---
        st.markdown("### 🔑 Keyword Analysis")

        kw_col1, kw_col2, kw_col3 = st.columns(3)

        with kw_col1:
            st.markdown("#### ✅ Matched Keywords")
            matched_kws = match_results.get('matched', [])
            if matched_kws:
                kw_html = ''.join(
                    f'<span class="keyword-matched">{kw}</span>'
                    for kw, cat, method in matched_kws
                )
                st.markdown(kw_html, unsafe_allow_html=True)
            else:
                st.caption("No exact matches found")

        with kw_col2:
            st.markdown("#### ⚠️ Partial Matches")
            partial_kws = match_results.get('partial', [])
            if partial_kws:
                kw_html = ''.join(
                    f'<span class="keyword-partial">{kw} ≈ {matched_to[:30]}</span>'
                    for kw, cat, matched_to, score in partial_kws
                )
                st.markdown(kw_html, unsafe_allow_html=True)
            else:
                st.caption("No partial matches")

        with kw_col3:
            st.markdown("#### ❌ Missing Keywords")
            missing_kws = match_results.get('missing', [])
            if missing_kws:
                kw_html = ''.join(
                    f'<span class="keyword-missing">{kw}</span>'
                    for kw, cat in missing_kws
                )
                st.markdown(kw_html, unsafe_allow_html=True)
            else:
                st.caption("Great — no missing keywords!")

        # --- Category match rates ---
        st.markdown("### 📂 Match Rate by Category")

        cat_stats = match_results.get('by_category', {})
        if cat_stats:
            cat_names = [c.replace('_', ' ').title() for c in cat_stats.keys()]
            cat_rates = [cat_stats[c]['rate'] * 100 for c in cat_stats.keys()]
            cat_colors = ['#38ef7d' if r >= 70 else '#f1c40f' if r >= 50 else '#f5576c'
                          for r in cat_rates]

            fig_cat = go.Figure(go.Bar(
                x=cat_rates,
                y=cat_names,
                orientation='h',
                marker_color=cat_colors,
                text=[f"{r:.0f}%" for r in cat_rates],
                textposition='auto',
            ))
            fig_cat.update_layout(
                plot_bgcolor='rgba(0,0,0,0)',
                paper_bgcolor='rgba(0,0,0,0)',
                font=dict(family='Inter', size=12),
                margin=dict(l=20, r=20, t=10, b=10),
                xaxis=dict(range=[0, 105], title='Match Rate (%)',
                           gridcolor='rgba(0,0,0,0.05)'),
                height=250,
            )
            st.plotly_chart(fig_cat, use_container_width=True)

        # --- Extracted JD Keywords ---
        with st.expander("📋 All Extracted JD Keywords", expanded=False):
            for category in ['technical_skills', 'soft_skills', 'tools_platforms', 'action_verbs']:
                kws = jd_keywords.get(category, [])
                if kws:
                    cat_label = category.replace('_', ' ').title()
                    st.markdown(f"**{cat_label}:** {', '.join(kws)}")

            edu = jd_keywords.get('education', [])
            if edu:
                st.markdown(f"**Education:** {', '.join(str(e) for e in edu)}")

            exp = jd_keywords.get('experience', [])
            if exp:
                exp_strs = [e['text'] if isinstance(e, dict) else str(e) for e in exp]
                st.markdown(f"**Experience:** {', '.join(exp_strs)}")

        # --- Suggestions ---
        st.markdown("### 💡 Improvement Suggestions")
        suggestions = ats_after.get('suggestions', [])
        if suggestions:
            for sug in suggestions:
                st.markdown(
                    f'<div class="suggestion-item">{sug}</div>',
                    unsafe_allow_html=True
                )
        else:
            st.success("Your resume is well-optimized for this JD!")


# ---------------------------------------------------------------------------
# Tailored Resume tab
# ---------------------------------------------------------------------------

with tailored_tab:
    if not st.session_state.get('analysis_complete'):
        st.info("👆 Run the analysis first from the **Input** tab.")
    else:
        tailoring_results = st.session_state['tailoring_results']

        st.markdown("### ✏️ Your Tailored Resume")

        # Show changes made
        changes = tailoring_results.get('changes_made', [])
        if changes:
            with st.expander(f"📝 Changes Applied ({len(changes)})", expanded=True):
                for change in changes:
                    st.markdown(f"- {change}")

        keywords_added = tailoring_results.get('keywords_added', [])
        if keywords_added:
            with st.expander(f"🔑 Keywords Added ({len(keywords_added)})", expanded=True):
                kw_html = ''.join(
                    f'<span class="keyword-matched">{kw}</span>'
                    for kw in keywords_added
                )
                st.markdown(kw_html, unsafe_allow_html=True)

        # Show tailored resume
        st.markdown("---")
        st.markdown("#### 📄 Optimized Resume Preview")

        tailored_text = tailoring_results.get('tailored_text', '')
        st.text_area(
            "Tailored resume (editable)",
            value=tailored_text,
            height=500,
            key="tailored_preview",
        )

        # Section-by-section view
        with st.expander("🔍 Section-by-Section View", expanded=False):
            enhanced_sections = tailoring_results.get('enhanced_sections', {})
            for section_name, content in enhanced_sections.items():
                if content:
                    st.markdown(f"**{section_name.upper()}**")
                    st.code(content, language=None)
                    st.markdown("")


# ---------------------------------------------------------------------------
# Export tab
# ---------------------------------------------------------------------------

with export_tab:
    if not st.session_state.get('analysis_complete'):
        st.info("👆 Run the analysis first from the **Input** tab.")
    else:
        tailoring_results = st.session_state['tailoring_results']
        tailored_text = tailoring_results.get('tailored_text', '')
        parsed_resume = st.session_state['parsed_resume']
        contact = parsed_resume.get('contact_info', {})
        name = contact.get('name', 'Candidate')

        st.markdown("### 📥 Download Your Optimized Resume")

        col_d1, col_d2, col_d3 = st.columns(3)

        with col_d1:
            st.markdown("#### 📝 DOCX Format")
            st.caption("Best for further editing in Word/Google Docs")
            try:
                docx_bytes = generate_docx(tailored_text, name)
                st.download_button(
                    label="⬇️ Download DOCX",
                    data=docx_bytes,
                    file_name="tailored_resume.docx",
                    mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    use_container_width=True,
                )
            except ImportError as e:
                st.warning(f"DOCX export requires python-docx: {e}")

        with col_d2:
            st.markdown("#### 📄 PDF Format")
            st.caption("Best for submitting applications")
            try:
                pdf_bytes = generate_pdf(tailored_text, name)
                st.download_button(
                    label="⬇️ Download PDF",
                    data=pdf_bytes,
                    file_name="tailored_resume.pdf",
                    mime="application/pdf",
                    use_container_width=True,
                )
            except ImportError as e:
                st.warning(f"PDF export requires fpdf2: {e}")

        with col_d3:
            st.markdown("#### 📊 Analysis Report")
            st.caption("Detailed ATS score breakdown")

            ats_before = st.session_state['ats_before']
            ats_after = st.session_state['ats_after']
            match_results = st.session_state['match_results']

            report = generate_analysis_report(
                ats_before, ats_after, match_results, tailoring_results
            )
            st.download_button(
                label="⬇️ Download Report",
                data=report,
                file_name="ats_analysis_report.txt",
                mime="text/plain",
                use_container_width=True,
            )

        # Show report preview
        st.markdown("---")
        with st.expander("📊 Report Preview", expanded=False):
            st.code(report, language=None)


# ---------------------------------------------------------------------------
# Footer
# ---------------------------------------------------------------------------

st.markdown("---")
st.markdown(
    "<div style='text-align: center; color: #999; font-size: 0.8rem; padding: 1rem;'>"
    "AI Resume Builder | Built with Python, Streamlit, and NLP | "
    "ATS scores are estimates — not exact replicas of real ATS algorithms"
    "</div>",
    unsafe_allow_html=True,
)
