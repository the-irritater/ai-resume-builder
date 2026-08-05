"""
app.py — AI Career Toolkit: Streamlit Dashboard
Freemium model with Razorpay-ready payment layer.
Plans: Free | Pro Resume ₹99 | Day Pass ₹149 | Lifetime ₹499 | Career Pack ₹999
"""

import streamlit as st
import plotly.graph_objects as go
import json
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from src.jd_parser import parse_jd, get_requirements_text
from src.resume_parser import parse_resume, check_section_completeness
from src.keyword_extractor import extract_keywords, get_required_vs_preferred
from src.skill_matcher import match_keywords
from src.ats_scorer import calculate_ats_score
from src.resume_rewriter import tailor_resume
from src.export_handler import (
    generate_docx, generate_pdf, generate_analysis_report,
    generate_premium_pdf, get_template_names,
)
from src.utils import DATA_DIR
from src.payment import (
    get_plan, get_plan_label, get_plan_emoji, is_feature_unlocked,
    unlock_plan, PLAN_PRICES_INR, PLAN_LABELS, PLAN_EMOJI,
    FREE, PRO_RESUME, PRO_DAY, LIFETIME, CAREER_PACK,
)
from src.cover_letter import generate_cover_letter
from src.interview_prep import generate_interview_questions
from src.linkedin_optimizer import optimize_linkedin
from src.premium_features import generate_ai_review
from src.analytics import log_event, get_summary


# ─────────────────────────────────────────────
# Page config
# ─────────────────────────────────────────────

st.set_page_config(
    page_title="AI Career Toolkit | ATS Score + Career Tools",
    page_icon="🚀",
    layout="wide",
    initial_sidebar_state="expanded",
)

# ─────────────────────────────────────────────
# CSS
# ─────────────────────────────────────────────

st.markdown("""
<style>
@import url('https://fonts.googleapis.com/css2?family=Inter:wght@300;400;500;600;700;800&display=swap');

.stApp { font-family: 'Inter', sans-serif; }

/* ── Header ── */
.main-header {
    background: linear-gradient(135deg, #0f0c29 0%, #302b63 50%, #24243e 100%);
    padding: 1.8rem 2.5rem; border-radius: 16px; margin-bottom: 1.5rem;
    text-align: center; box-shadow: 0 8px 32px rgba(48,43,99,0.35);
}
.main-header h1 { color:#fff; font-size:2rem; font-weight:800; margin:0; letter-spacing:-0.5px; }
.main-header p  { color:#b8b5ff; font-size:.95rem; margin-top:.4rem; font-weight:300; }

/* ── Plan badge ── */
.plan-badge {
    display:inline-block; padding:4px 14px; border-radius:20px;
    font-size:.78rem; font-weight:700; letter-spacing:.5px; text-transform:uppercase;
}
.badge-free     { background:rgba(160,160,160,.15); color:#888; border:1px solid #ccc; }
.badge-pro_resume { background:rgba(102,126,234,.15); color:#667eea; border:1px solid #667eea; }
.badge-pro_day  { background:rgba(241,196,15,.15); color:#b8860b; border:1px solid #f1c40f; }
.badge-lifetime { background:rgba(79,172,254,.15); color:#1a8fe0; border:1px solid #4facfe; }
.badge-career_pack { background:rgba(56,239,125,.15); color:#0a7a3e; border:1px solid #38ef7d; }

/* ── Score cards ── */
.score-card {
    background:linear-gradient(135deg,#667eea 0%,#764ba2 100%);
    padding:1.5rem; border-radius:16px; text-align:center; color:#fff;
    box-shadow:0 8px 25px rgba(102,126,234,.3); transition:transform .2s;
}
.score-card:hover { transform:translateY(-2px); }
.score-card.before { background:linear-gradient(135deg,#f093fb 0%,#f5576c 100%); box-shadow:0 8px 25px rgba(245,87,108,.3); }
.score-card.after  { background:linear-gradient(135deg,#4facfe 0%,#00f2fe 100%); box-shadow:0 8px 25px rgba(79,172,254,.3); }
.score-number { font-size:3rem; font-weight:800; line-height:1; }
.score-label  { font-size:.82rem; font-weight:500; text-transform:uppercase; letter-spacing:1px; opacity:.9; margin-top:.3rem; }
.score-grade  { font-size:1rem; font-weight:600; margin-top:.3rem; }
.improvement-badge {
    background:linear-gradient(135deg,#11998e 0%,#38ef7d 100%);
    padding:1rem 1.5rem; border-radius:12px; text-align:center; color:#fff;
    box-shadow:0 4px 15px rgba(56,239,125,.3);
}
.improvement-number { font-size:2.2rem; font-weight:800; }

/* ── Keywords ── */
.keyword-matched { display:inline-block; background:rgba(56,239,125,.15); color:#0d7a3e; padding:3px 10px; border-radius:20px; font-size:.8rem; font-weight:500; margin:2px; border:1px solid rgba(56,239,125,.3); }
.keyword-missing { display:inline-block; background:rgba(245,87,108,.12); color:#c0392b; padding:3px 10px; border-radius:20px; font-size:.8rem; font-weight:500; margin:2px; border:1px solid rgba(245,87,108,.3); }
.keyword-partial { display:inline-block; background:rgba(241,196,15,.15); color:#7d6608; padding:3px 10px; border-radius:20px; font-size:.8rem; font-weight:500; margin:2px; border:1px solid rgba(241,196,15,.3); }

/* ── Section cards ── */
.section-card { background:#fff; border:1px solid #e8e8f0; border-radius:12px; padding:1.4rem; margin-bottom:.8rem; box-shadow:0 2px 8px rgba(0,0,0,.04); }
.section-card h3 { color:#302b63; font-weight:700; margin-bottom:.7rem; font-size:1rem; }
.suggestion-item { background:#f8f7ff; border-left:4px solid #667eea; padding:.7rem 1rem; margin-bottom:.4rem; border-radius:0 8px 8px 0; font-size:.88rem; color:#333; }

/* ── Premium lock ── */
.premium-lock {
    background:linear-gradient(135deg,rgba(102,126,234,.08),rgba(118,75,162,.08));
    border:2px dashed rgba(102,126,234,.35); border-radius:12px;
    padding:2rem; text-align:center; margin:1rem 0;
}
.premium-lock .lock-icon { font-size:2.2rem; margin-bottom:.5rem; }
.premium-lock .lock-msg  { color:#555; font-size:.95rem; margin-bottom:1rem; }

/* ── Report card ── */
.report-card {
    background:#fff; border:1px solid #e0e0f0; border-radius:14px;
    padding:1.2rem; text-align:center; transition:transform .15s;
    box-shadow:0 3px 12px rgba(0,0,0,.06);
}
.report-card:hover { transform:translateY(-2px); }
.report-grade { font-size:2.2rem; font-weight:800; line-height:1; }
.report-label { font-size:.75rem; font-weight:600; text-transform:uppercase; letter-spacing:.8px; color:#666; margin-top:.3rem; }
.report-score { font-size:.95rem; font-weight:600; margin-top:.2rem; }
.grade-A  { color:#27ae60; }
.grade-B  { color:#2980b9; }
.grade-C  { color:#e67e22; }
.grade-D  { color:#e74c3c; }
.grade-F  { color:#c0392b; }

/* ── Upgrade plan cards ── */
.plan-card {
    background:#fff; border:2px solid #e0e0f0; border-radius:14px;
    padding:1.4rem; text-align:center; transition:all .2s; height:100%;
}
.plan-card:hover { border-color:#667eea; box-shadow:0 8px 24px rgba(102,126,234,.15); }
.plan-card.featured { border-color:#667eea; box-shadow:0 8px 24px rgba(102,126,234,.2); }
.plan-price { font-size:2rem; font-weight:800; color:#302b63; }
.plan-price sup { font-size:1rem; vertical-align:top; margin-top:.4rem; }
.plan-name  { font-size:.8rem; font-weight:600; text-transform:uppercase; color:#667eea; letter-spacing:.8px; margin-bottom:.5rem; }
.plan-feature { font-size:.85rem; color:#555; padding:.2rem 0; }
.plan-feature.yes::before { content:"✅ "; }
.plan-feature.no::before  { content:"❌ "; }

/* ── Tabs ── */
.stTabs [data-baseweb="tab-list"] { gap:6px; }
.stTabs [data-baseweb="tab"] { border-radius:8px; padding:7px 18px; font-weight:500; }

/* ── Misc ── */
[data-testid="stSidebar"] h1 { font-size:1.2rem; }
#MainMenu { visibility:hidden; } footer { visibility:hidden; }
.stTextArea textarea { border-radius:10px; border:2px solid #e0ddf5; font-family:'Inter',sans-serif; font-size:.88rem; }
.stTextArea textarea:focus { border-color:#667eea; box-shadow:0 0 0 3px rgba(102,126,234,.12); }
.stDownloadButton button { background:linear-gradient(135deg,#667eea 0%,#764ba2 100%); color:#fff; border:none; border-radius:10px; font-weight:600; transition:all .2s; }
.stDownloadButton button:hover { transform:translateY(-1px); box-shadow:0 4px 15px rgba(102,126,234,.4); }
.template-chip { display:inline-block; padding:5px 14px; border-radius:20px; border:1.5px solid #ddd; font-size:.82rem; cursor:pointer; margin:3px; transition:all .15s; }
.template-chip:hover { border-color:#667eea; color:#667eea; }
.linkedin-box { background:#f0f7ff; border:1px solid #c0d8f0; border-radius:10px; padding:1rem; margin-bottom:.8rem; }
.interview-q  { background:#f9f8ff; border-left:4px solid #667eea; padding:.8rem 1rem; border-radius:0 8px 8px 0; margin-bottom:.6rem; font-weight:500; }
.star-hint    { font-size:.82rem; color:#777; margin-top:.3rem; font-style:italic; }
</style>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────────
# Header
# ─────────────────────────────────────────────

st.markdown("""
<div class="main-header">
    <h1>🚀 AI Career Toolkit</h1>
    <p>Resume · Cover Letter · Interview Prep · LinkedIn · ATS Score — all in one place</p>
</div>
""", unsafe_allow_html=True)


# ─────────────────────────────────────────────
# Upgrade dialog
# ─────────────────────────────────────────────

@st.dialog("⭐ Upgrade Your Plan", width="large")
def show_upgrade_dialog():
    plan_features = {
        FREE:        ["ATS Score", "Keyword Analysis", "Basic Tailoring", "DOCX Export"],
        PRO_RESUME:  ["+ Detailed ATS Explanation", "+ AI Review Report Card", "+ Cover Letter", "+ 11 PDF Templates"],
        PRO_DAY:     ["+ Interview Questions", "+ LinkedIn Optimizer", "+ Job Match Breakdown"],
        LIFETIME:    ["+ Analytics Dashboard", "+ Unlimited Exports", "+ All Future Features"],
        CAREER_PACK: ["+ Priority Support", "+ Team Features (coming)"],
    }

    cols = st.columns(4)
    plans = [PRO_RESUME, PRO_DAY, LIFETIME, CAREER_PACK]
    featured = LIFETIME

    for col, plan in zip(cols, plans):
        with col:
            price = PLAN_PRICES_INR[plan]
            label = PLAN_LABELS[plan]
            emoji = PLAN_EMOJI[plan]
            feats = plan_features.get(plan, [])
            border = "2px solid #667eea" if plan == featured else "1.5px solid #e0e0f0"
            st.markdown(f"""
            <div style="border:{border};border-radius:14px;padding:1.2rem;text-align:center;background:#fff;height:100%;">
                <div style="font-size:1.5rem">{emoji}</div>
                <div style="font-size:.75rem;font-weight:700;text-transform:uppercase;color:#667eea;letter-spacing:.8px;margin:.4rem 0">{label}</div>
                <div style="font-size:2rem;font-weight:800;color:#302b63">₹{price}</div>
                <div style="font-size:.75rem;color:#999;margin-bottom:.8rem">{"one-time" if plan != PRO_DAY else "24-hour access"}</div>
                {"".join(f'<div style="font-size:.8rem;color:#555;padding:.15rem 0">✅ {f}</div>' for f in feats)}
            </div>
            """, unsafe_allow_html=True)

    st.markdown("---")
    st.markdown("#### 🔓 Activate a Plan")

    razorpay_ready = bool(os.getenv("RAZORPAY_KEY_ID"))
    if razorpay_ready:
        st.info("💳 Razorpay is configured. Real payments enabled.")
        # TODO: Render Razorpay checkout JS here
        # See src/payment.py → create_razorpay_order() + verify_razorpay_payment()
    else:
        st.caption("💡 Razorpay not configured yet — set RAZORPAY_KEY_ID + RAZORPAY_KEY_SECRET in .env to enable real payments.")

    col_sel, col_btn = st.columns([2, 1])
    with col_sel:
        chosen = st.selectbox(
            "Select plan to activate",
            options=[PRO_RESUME, PRO_DAY, LIFETIME, CAREER_PACK],
            format_func=lambda p: f"{PLAN_EMOJI[p]} {PLAN_LABELS[p]} — ₹{PLAN_PRICES_INR[p]}",
        )
    with col_btn:
        st.markdown("<br>", unsafe_allow_html=True)
        if st.button("✅ Activate Plan", type="primary", use_container_width=True):
            unlock_plan(chosen)
            st.success(f"🎉 {PLAN_LABELS[chosen]} activated! Enjoy all premium features.")
            st.rerun()

    if get_plan() != FREE:
        st.markdown("---")
        if st.button("⬇️ Downgrade to Free"):
            from src.payment import downgrade_to_free
            downgrade_to_free()
            st.rerun()


# ─────────────────────────────────────────────
# Sidebar
# ─────────────────────────────────────────────

with st.sidebar:
    # Plan status
    plan = get_plan()
    badge_class = f"badge-{plan}"
    st.markdown(f"""
    <div style="display:flex;align-items:center;gap:.6rem;margin-bottom:.5rem;">
        <span class="plan-badge {badge_class}">{get_plan_emoji()} {get_plan_label()}</span>
    </div>
    """, unsafe_allow_html=True)

    if plan == FREE:
        if st.button("⭐ Upgrade Plan", use_container_width=True, type="primary"):
            show_upgrade_dialog()
    else:
        if st.button("⚙️ Manage Plan", use_container_width=True):
            show_upgrade_dialog()

    st.markdown("---")
    st.markdown("## 📋 Inputs")

    col_s1, col_s2 = st.columns(2)
    with col_s1:
        if st.button("📄 Sample JD", use_container_width=True):
            try:
                jd_path = DATA_DIR / "sample_jds" / "data_analyst_techcorp.txt"
                with open(jd_path) as f:
                    st.session_state['jd_input'] = f.read()
            except Exception as e:
                st.session_state['jd_input'] = f"Failed to load: {e}"
    with col_s2:
        if st.button("📋 Sample CV", use_container_width=True):
            try:
                cv_path = DATA_DIR / "sample_resumes" / "sample_resume_moderate.txt"
                with open(cv_path) as f:
                    st.session_state['resume_input'] = f.read()
            except Exception as e:
                st.session_state['resume_input'] = f"Failed to load: {e}"

    st.markdown("---")
    st.markdown("#### ⚙️ Settings")
    use_semantic = st.checkbox("Enable Semantic Matching", value=False,
        help="sentence-transformers for deeper matching — slower but more accurate")
    fuzzy_threshold = st.slider("Fuzzy Match Threshold", 60, 100, 80,
        help="Minimum similarity for fuzzy keyword matching")

    st.markdown("---")
    st.markdown("""#### 💡 Workflow
1. Paste **Job Description**
2. Paste / upload **Resume**
3. Click **Analyze**
4. Explore **Career Toolkit** tab
5. Download your tailored resume""")


# ─────────────────────────────────────────────
# Main tabs
# ─────────────────────────────────────────────

tab_input, tab_analysis, tab_resume, tab_toolkit, tab_export, tab_analytics = st.tabs([
    "📝 Input", "📊 Analysis", "✏️ Resume",
    "🧰 Career Toolkit", "📥 Export", "📈 Analytics",
])


# ══════════════════════════════════════════════
# TAB 1 — INPUT
# ══════════════════════════════════════════════

with tab_input:
    col1, col2 = st.columns(2)

    with col1:
        st.markdown("### 📄 Job Description")
        jd_input = st.text_area("Paste the job description here", height=380,
            placeholder="Paste the full job description including responsibilities, requirements, and preferred qualifications...",
            key="jd_input")

    with col2:
        st.markdown("### 📋 Your Resume")
        uploaded_file = st.file_uploader("Upload resume (PDF, DOCX, or TXT)",
            type=["pdf","docx","txt"], key="file_upload")
        resume_input = st.text_area("Or paste your resume text", height=320,
            placeholder="Paste your complete resume text here...", key="resume_input")

    if uploaded_file:
        ext = uploaded_file.name.split('.')[-1].lower()
        try:
            if ext == 'pdf':
                parsed = parse_resume(uploaded_file.getvalue(), input_type='pdf')
                resume_input = parsed['cleaned']
                st.success(f"✅ Parsed PDF: {uploaded_file.name}")
            elif ext == 'docx':
                parsed = parse_resume(uploaded_file.getvalue(), input_type='docx')
                resume_input = parsed['cleaned']
                st.success(f"✅ Parsed DOCX: {uploaded_file.name}")
            elif ext == 'txt':
                resume_input = uploaded_file.getvalue().decode('utf-8')
                st.success(f"✅ Loaded TXT: {uploaded_file.name}")
        except Exception as e:
            st.error(f"Error parsing file: {e}")

    st.markdown("")
    analyze_clicked = st.button("🔍 Analyze & Optimize Resume", type="primary", use_container_width=True)

    if analyze_clicked:
        if not jd_input.strip():
            st.error("Please paste a job description.")
        elif not resume_input.strip():
            st.error("Please paste your resume or upload a file.")
        else:
            with st.spinner("Analyzing your resume against the job description..."):
                parsed_jd     = parse_jd(jd_input)
                parsed_resume = parse_resume(resume_input, input_type='text')
                jd_keywords   = extract_keywords(parsed_jd['full_text'])
                match_results = match_keywords(jd_keywords, parsed_resume['cleaned'],
                                               fuzzy_threshold=fuzzy_threshold,
                                               use_semantic=use_semantic)
                ats_before    = calculate_ats_score(match_results, parsed_resume, parsed_jd, jd_keywords)
                tailoring     = tailor_resume(parsed_resume, match_results, jd_keywords, parsed_jd)
                parsed_tail   = parse_resume(tailoring['tailored_text'], input_type='text')
                match_after   = match_keywords(jd_keywords, parsed_tail['cleaned'],
                                               fuzzy_threshold=fuzzy_threshold,
                                               use_semantic=use_semantic)
                ats_after     = calculate_ats_score(match_after, parsed_tail, parsed_jd, jd_keywords)

                st.session_state.update({
                    'analysis_complete': True,
                    'parsed_jd': parsed_jd,
                    'parsed_resume': parsed_resume,
                    'jd_keywords': jd_keywords,
                    'match_results': match_results,
                    'ats_before': ats_before,
                    'ats_after': ats_after,
                    'tailoring_results': tailoring,
                    'match_results_after': match_after,
                    # Clear cached premium outputs so they regenerate
                    'cover_letter': None,
                    'interview_qs': None,
                    'linkedin_data': None,
                    'ai_review': None,
                })

                log_event("analyze",
                    ats_before=ats_before['total_score'],
                    ats_after=ats_after['total_score'])

            st.success("✅ Analysis complete! Explore the tabs above.")


# ══════════════════════════════════════════════
# TAB 2 — ANALYSIS
# ══════════════════════════════════════════════

with tab_analysis:
    if not st.session_state.get('analysis_complete'):
        st.info("👆 Paste a job description and resume in **Input**, then click **Analyze**.")
    else:
        ats_before    = st.session_state['ats_before']
        ats_after     = st.session_state['ats_after']
        match_results = st.session_state['match_results']
        jd_keywords   = st.session_state['jd_keywords']

        # ── Score overview ──
        st.markdown("### 📊 ATS Score Comparison")
        c_before, c_imp, c_after = st.columns([2,1,2])

        with c_before:
            bs = ats_before['total_score']
            st.markdown(f"""
            <div class="score-card before">
                <div class="score-label">Before Optimization</div>
                <div class="score-number">{bs}</div>
                <div class="score-grade">{ats_before['grade']}</div>
            </div>""", unsafe_allow_html=True)

        with c_imp:
            imp = ats_after['total_score'] - ats_before['total_score']
            st.markdown(f"""
            <div class="improvement-badge" style="margin-top:1rem">
                <div class="score-label">Improvement</div>
                <div class="improvement-number">{imp:+.1f}</div>
                <div class="score-label">Points</div>
            </div>""", unsafe_allow_html=True)

        with c_after:
            as_ = ats_after['total_score']
            st.markdown(f"""
            <div class="score-card after">
                <div class="score-label">After Optimization</div>
                <div class="score-number">{as_}</div>
                <div class="score-grade">{ats_after['grade']}</div>
            </div>""", unsafe_allow_html=True)

        st.markdown("")

        # ── Score breakdown ──
        st.markdown("### 📈 Score Breakdown")
        bd_b = ats_before['breakdown']; bd_a = ats_after['breakdown']
        factors = list(bd_b.keys())
        fig = go.Figure()
        fig.add_trace(go.Bar(name='Before', x=[f.replace('_',' ').title() for f in factors],
                             y=[bd_b[f] for f in factors], marker_color='#f5576c', opacity=.85))
        fig.add_trace(go.Bar(name='After',  x=[f.replace('_',' ').title() for f in factors],
                             y=[bd_a[f] for f in factors], marker_color='#4facfe', opacity=.85))
        fig.update_layout(barmode='group', plot_bgcolor='rgba(0,0,0,0)',
                          paper_bgcolor='rgba(0,0,0,0)', font=dict(family='Inter',size=12),
                          legend=dict(orientation='h',yanchor='bottom',y=1.02,xanchor='right',x=1),
                          margin=dict(l=20,r=20,t=40,b=20),
                          yaxis=dict(title='Score (%)',range=[0,105],gridcolor='rgba(0,0,0,.05)'),
                          xaxis=dict(tickangle=-30), height=360)
        st.plotly_chart(fig, use_container_width=True)

        # ── Gauges ──
        st.markdown("### 🎯 ATS Score Gauges")
        g1, g2 = st.columns(2)
        for col, score, color, label in [(g1, bs, '#f5576c', 'BEFORE'), (g2, as_, '#4facfe', 'AFTER')]:
            with col:
                gauge = go.Figure(go.Indicator(
                    mode="gauge+number", value=score,
                    title={'text': label, 'font': {'size':16,'family':'Inter'}},
                    gauge={'axis':{'range':[0,100],'tickwidth':2},'bar':{'color':color},
                           'steps':[{'range':[0,50],'color':'rgba(245,87,108,.1)'},
                                    {'range':[50,70],'color':'rgba(241,196,15,.1)'},
                                    {'range':[70,85],'color':'rgba(79,172,254,.1)'},
                                    {'range':[85,100],'color':'rgba(56,239,125,.1)'}],
                           'threshold':{'line':{'color':color,'width':4},'thickness':.8,'value':score}}))
                gauge.update_layout(height=240, margin=dict(l=20,r=20,t=50,b=20),
                                    paper_bgcolor='rgba(0,0,0,0)', font=dict(family='Inter'))
                st.plotly_chart(gauge, use_container_width=True)

        # ── Keywords ──
        st.markdown("### 🔑 Keyword Analysis")
        kc1, kc2, kc3 = st.columns(3)
        with kc1:
            st.markdown("#### ✅ Matched")
            matched = match_results.get('matched',[])
            if matched:
                st.markdown(''.join(f'<span class="keyword-matched">{kw}</span>' for kw,*_ in matched), unsafe_allow_html=True)
            else: st.caption("No matches found")
        with kc2:
            st.markdown("#### ⚠️ Partial")
            partial = match_results.get('partial',[])
            if partial:
                st.markdown(''.join(f'<span class="keyword-partial">{kw} ≈ {mt[:25]}</span>' for kw,_,mt,__ in partial), unsafe_allow_html=True)
            else: st.caption("No partial matches")
        with kc3:
            st.markdown("#### ❌ Missing")
            missing = match_results.get('missing',[])
            if missing:
                st.markdown(''.join(f'<span class="keyword-missing">{kw}</span>' for kw,_ in missing), unsafe_allow_html=True)
            else: st.caption("No missing keywords!")

        # ── Category match rates ──
        cat_stats = match_results.get('by_category',{})
        if cat_stats:
            st.markdown("### 📂 Match Rate by Category")
            cat_names  = [c.replace('_',' ').title() for c in cat_stats]
            cat_rates  = [cat_stats[c]['rate']*100 for c in cat_stats]
            cat_colors = ['#38ef7d' if r>=70 else '#f1c40f' if r>=50 else '#f5576c' for r in cat_rates]
            fig_cat = go.Figure(go.Bar(x=cat_rates, y=cat_names, orientation='h',
                                       marker_color=cat_colors,
                                       text=[f"{r:.0f}%" for r in cat_rates], textposition='auto'))
            fig_cat.update_layout(plot_bgcolor='rgba(0,0,0,0)', paper_bgcolor='rgba(0,0,0,0)',
                                   font=dict(family='Inter',size=12), margin=dict(l=20,r=20,t=10,b=10),
                                   xaxis=dict(range=[0,105],title='Match Rate (%)',gridcolor='rgba(0,0,0,.05)'),
                                   height=230)
            st.plotly_chart(fig_cat, use_container_width=True)

        # ── Premium: detailed ATS explanation ──
        st.markdown("### 💡 ATS Explanation")
        if is_feature_unlocked("detailed_ats"):
            suggestions = ats_after.get('suggestions', [])
            if suggestions:
                for sug in suggestions:
                    st.markdown(f'<div class="suggestion-item">{sug}</div>', unsafe_allow_html=True)
            else:
                st.success("Your resume is well-optimized for this JD!")

            breakdown_detail = ats_after.get('breakdown', {})
            st.caption("**Score Breakdown:** " + " | ".join(
                f"{k.replace('_',' ').title()}: {v:.1f}%" for k,v in breakdown_detail.items()
            ))
        else:
            st.markdown("""
            <div class="premium-lock">
                <div class="lock-icon">⭐</div>
                <div class="lock-msg">Unlock <b>Detailed ATS Explanation</b> — know exactly why your score is what it is:<br>
                "Missing leadership keywords" · "Too many passive verbs" · "Education section too short"</div>
            </div>
            """, unsafe_allow_html=True)
            if st.button("🔓 Unlock Pro Resume — ₹99", key="unlock_ats"):
                show_upgrade_dialog()

        # JD keywords expander (free)
        with st.expander("📋 All Extracted JD Keywords", expanded=False):
            for cat in ['technical_skills','soft_skills','tools_platforms','action_verbs']:
                kws = jd_keywords.get(cat,[])
                if kws: st.markdown(f"**{cat.replace('_',' ').title()}:** {', '.join(kws)}")


# ══════════════════════════════════════════════
# TAB 3 — TAILORED RESUME
# ══════════════════════════════════════════════

with tab_resume:
    if not st.session_state.get('analysis_complete'):
        st.info("👆 Run the analysis first.")
    else:
        tailoring = st.session_state['tailoring_results']
        st.markdown("### ✏️ Your Tailored Resume")

        changes = tailoring.get('changes_made',[])
        if changes:
            with st.expander(f"📝 Changes Applied ({len(changes)})", expanded=True):
                for c in changes: st.markdown(f"- {c}")

        added = tailoring.get('keywords_added',[])
        if added:
            with st.expander(f"🔑 Keywords Injected ({len(added)})", expanded=True):
                st.markdown(''.join(f'<span class="keyword-matched">{kw}</span>' for kw in added), unsafe_allow_html=True)

        st.markdown("---")
        st.markdown("#### 📄 Optimized Resume Preview")
        tailored_text = tailoring.get('tailored_text','')
        st.text_area("Tailored resume (editable)", value=tailored_text, height=480, key="tailored_preview")

        with st.expander("🔍 Section-by-Section View", expanded=False):
            for sec, content in tailoring.get('enhanced_sections',{}).items():
                if content:
                    st.markdown(f"**{sec.upper()}**")
                    st.code(content, language=None)


# ══════════════════════════════════════════════
# TAB 4 — CAREER TOOLKIT  (Premium)
# ══════════════════════════════════════════════

with tab_toolkit:
    if not st.session_state.get('analysis_complete'):
        st.info("👆 Run the analysis first to unlock Career Toolkit features.")
    else:
        parsed_jd     = st.session_state['parsed_jd']
        parsed_resume = st.session_state['parsed_resume']
        jd_keywords   = st.session_state['jd_keywords']
        match_results = st.session_state['match_results']
        ats_after     = st.session_state['ats_after']

        tk_review, tk_cover, tk_interview, tk_linkedin = st.tabs([
            "🤖 AI Review", "📝 Cover Letter", "🎤 Interview Prep", "💼 LinkedIn"
        ])

        # ─── AI REVIEW ───────────────────────────
        with tk_review:
            st.markdown("### 🤖 AI Resume Review — Report Card")
            if not is_feature_unlocked("ai_review"):
                st.markdown("""
                <div class="premium-lock">
                    <div class="lock-icon">⭐</div>
                    <div class="lock-msg">
                        <b>AI Review Report Card</b> gives you a grade per dimension:<br>
                        ATS · Readability · Skills · Achievements · Action Verbs · Formatting<br><br>
                        <i>Not just a score — specific feedback and actionable tips for each area.</i>
                    </div>
                </div>""", unsafe_allow_html=True)
                if st.button("🔓 Unlock Pro Resume — ₹99", key="unlock_review"):
                    show_upgrade_dialog()
            else:
                if st.session_state.get('ai_review') is None:
                    with st.spinner("Generating AI Report Card..."):
                        review = generate_ai_review(
                            parsed_resume, ats_after, match_results, jd_keywords)
                        st.session_state['ai_review'] = review
                        log_event("ai_review")
                else:
                    review = st.session_state['ai_review']

                # Overall grade
                grade = review['overall_grade']
                score = review['overall_score']
                grade_letter = grade[0]
                grade_class  = f"grade-{grade_letter}"
                ready_color  = "#27ae60" if review['ready_to_apply'] else "#e74c3c"

                ov1, ov2, ov3 = st.columns([1,2,1])
                with ov1:
                    st.markdown(f"""
                    <div class="report-card" style="padding:2rem">
                        <div class="report-grade {grade_class}">{grade}</div>
                        <div class="report-label">Overall Grade</div>
                        <div class="report-score" style="color:#667eea">{score}/100</div>
                    </div>""", unsafe_allow_html=True)
                with ov2:
                    st.markdown(f"""
                    <div style="background:{ready_color}22;border:1.5px solid {ready_color}55;border-radius:12px;padding:1.2rem;text-align:center;margin:.5rem 0">
                        <div style="font-size:1.4rem">{"✅" if review["ready_to_apply"] else "⚠️"}</div>
                        <div style="font-weight:700;color:{ready_color};font-size:1rem;margin:.3rem 0">{"Ready to Apply" if review["ready_to_apply"] else "Needs Work"}</div>
                        <div style="font-size:.88rem;color:#555">{review["summary"].split(".",1)[0]}</div>
                    </div>""", unsafe_allow_html=True)
                    if review.get("ai_narrative"):
                        st.markdown(f"> *{review['ai_narrative']}*")
                with ov3:
                    if review['strengths']:
                        st.markdown("**💪 Strengths**")
                        for s in review['strengths']: st.markdown(f"- {s}")
                    if review['improvements']:
                        st.markdown("**🔧 Improve**")
                        for i in review['improvements']: st.markdown(f"- {i}")

                st.markdown("---")
                st.markdown("#### 📋 Dimension Scores")
                dim_cols = st.columns(3)
                for i, (dim_name, dim) in enumerate(review['dimensions'].items()):
                    with dim_cols[i % 3]:
                        g = dim['grade']; gclass = f"grade-{g[0]}"
                        st.markdown(f"""
                        <div class="report-card">
                            <div class="report-grade {gclass}" style="font-size:1.6rem">{g}</div>
                            <div class="report-label">{dim_name}</div>
                            <div class="report-score">{dim["score"]}/100</div>
                        </div>""", unsafe_allow_html=True)
                        with st.expander("Details", expanded=False):
                            st.markdown(dim['feedback'])
                            for tip in dim['tips']:
                                st.markdown(f"- {tip}")

        # ─── COVER LETTER ────────────────────────
        with tk_cover:
            st.markdown("### 📝 Cover Letter Generator")
            if not is_feature_unlocked("cover_letter"):
                st.markdown("""
                <div class="premium-lock">
                    <div class="lock-icon">⭐</div>
                    <div class="lock-msg">Generate a <b>personalized cover letter</b> tailored to this exact job description — using your resume's language, skills, and role title.</div>
                </div>""", unsafe_allow_html=True)
                if st.button("🔓 Unlock Pro Resume — ₹99", key="unlock_cl"):
                    show_upgrade_dialog()
            else:
                tone = st.selectbox("Tone", ["professional","confident","creative"],
                    format_func=lambda t: {"professional":"🤝 Professional","confident":"💪 Confident","creative":"🎨 Creative"}[t],
                    key="cl_tone")
                if st.button("✍️ Generate Cover Letter", type="primary") or st.session_state.get('cover_letter'):
                    if st.session_state.get('cover_letter') is None:
                        with st.spinner("Writing your cover letter..."):
                            cl = generate_cover_letter(parsed_resume, parsed_jd, jd_keywords, match_results, tone)
                            st.session_state['cover_letter'] = cl
                            log_event("cover_letter", method=cl["method"])
                    cl = st.session_state['cover_letter']
                    if cl:
                        st.success(f"✅ Generated using {cl['method'].upper()}")
                        st.markdown(f"**📧 Subject line:** `{cl['subject_line']}`")
                        st.text_area("Cover Letter (editable)", value=cl['text'], height=450, key="cl_preview")
                        col_dl1, col_dl2 = st.columns(2)
                        with col_dl1:
                            st.download_button("⬇️ Download as TXT", data=cl['text'],
                                file_name="cover_letter.txt", mime="text/plain", use_container_width=True)
                        with col_dl2:
                            if st.button("🔄 Regenerate", use_container_width=True):
                                st.session_state['cover_letter'] = None
                                st.rerun()

        # ─── INTERVIEW PREP ──────────────────────
        with tk_interview:
            st.markdown("### 🎤 Interview Preparation")
            if not is_feature_unlocked("interview_prep"):
                st.markdown("""
                <div class="premium-lock">
                    <div class="lock-icon">⭐</div>
                    <div class="lock-msg">Get <b>20 personalized interview questions</b> based on your resume + this JD:<br>
                    Behavioral · Technical · HR · Situational — each with STAR-format answer guides.</div>
                </div>""", unsafe_allow_html=True)
                if st.button("🔓 Unlock Day Pass — ₹149", key="unlock_interview"):
                    show_upgrade_dialog()
            else:
                if st.button("🎯 Generate Interview Questions", type="primary") or st.session_state.get('interview_qs'):
                    if st.session_state.get('interview_qs') is None:
                        with st.spinner("Generating personalized questions..."):
                            qs = generate_interview_questions(parsed_resume, parsed_jd, jd_keywords, match_results)
                            st.session_state['interview_qs'] = qs
                            log_event("interview_prep")
                    qs = st.session_state['interview_qs']
                    if qs:
                        st.success(f"✅ {qs['total']} questions generated")
                        iq1, iq2 = st.columns(2)
                        with iq1:
                            st.markdown("#### 🎭 Behavioral (STAR Format)")
                            for i, q in enumerate(qs['behavioral'], 1):
                                st.markdown(f"""
                                <div class="interview-q">
                                    <b>Q{i}.</b> {q['question']}
                                    <div class="star-hint">💡 {q['star_hint']}</div>
                                </div>""", unsafe_allow_html=True)

                            st.markdown("#### 👔 HR Questions")
                            for i, q in enumerate(qs['hr'], 1):
                                st.markdown(f'<div class="interview-q"><b>HR{i}.</b> {q}</div>', unsafe_allow_html=True)

                        with iq2:
                            st.markdown("#### 💻 Technical Questions")
                            for i, q in enumerate(qs['technical'], 1):
                                st.markdown(f'<div class="interview-q"><b>T{i}.</b> {q}</div>', unsafe_allow_html=True)

                            st.markdown("#### 🧩 Situational Questions")
                            for i, q in enumerate(qs['situational'], 1):
                                st.markdown(f'<div class="interview-q"><b>S{i}.</b> {q}</div>', unsafe_allow_html=True)

                        # Download as text
                        all_qs = []
                        all_qs.append("BEHAVIORAL QUESTIONS (STAR Format)\n" + "="*40)
                        for i,q in enumerate(qs['behavioral'],1):
                            all_qs.append(f"Q{i}. {q['question']}\n   Hint: {q['star_hint']}")
                        all_qs.append("\nTECHNICAL QUESTIONS\n" + "="*40)
                        for i,q in enumerate(qs['technical'],1): all_qs.append(f"T{i}. {q}")
                        all_qs.append("\nHR QUESTIONS\n" + "="*40)
                        for i,q in enumerate(qs['hr'],1): all_qs.append(f"HR{i}. {q}")
                        all_qs.append("\nSITUATIONAL QUESTIONS\n" + "="*40)
                        for i,q in enumerate(qs['situational'],1): all_qs.append(f"S{i}. {q}")
                        st.markdown("---")
                        col_dlq1, col_dlq2 = st.columns(2)
                        with col_dlq1:
                            st.download_button("⬇️ Download Questions", data="\n\n".join(all_qs),
                                file_name="interview_questions.txt", mime="text/plain", use_container_width=True)
                        with col_dlq2:
                            if st.button("🔄 Regenerate", use_container_width=True, key="regen_qs"):
                                st.session_state['interview_qs'] = None
                                st.rerun()

        # ─── LINKEDIN ────────────────────────────
        with tk_linkedin:
            st.markdown("### 💼 LinkedIn Profile Optimizer")
            if not is_feature_unlocked("linkedin_optimizer"):
                st.markdown("""
                <div class="premium-lock">
                    <div class="lock-icon">⭐</div>
                    <div class="lock-msg">Generate an optimized <b>LinkedIn Headline, About section, Top 10 Skills,</b> and experience tips based on your resume and target role.<br><br>
                    <i>Recruiters search LinkedIn more than resumes. Make your profile work for you.</i></div>
                </div>""", unsafe_allow_html=True)
                if st.button("🔓 Unlock Day Pass — ₹149", key="unlock_li"):
                    show_upgrade_dialog()
            else:
                if st.button("⚡ Optimize LinkedIn Profile", type="primary") or st.session_state.get('linkedin_data'):
                    if st.session_state.get('linkedin_data') is None:
                        with st.spinner("Optimizing your LinkedIn profile..."):
                            li = optimize_linkedin(parsed_resume, parsed_jd, jd_keywords, match_results)
                            st.session_state['linkedin_data'] = li
                            log_event("linkedin_optimize")
                    li = st.session_state['linkedin_data']
                    if li:
                        li1, li2 = st.columns([3,2])
                        with li1:
                            st.markdown("#### 🏷️ Optimized Headline")
                            st.markdown(f'<div class="linkedin-box"><b>{li["headline"]}</b><br><span style="font-size:.8rem;color:#888">{len(li["headline"])}/120 characters</span></div>', unsafe_allow_html=True)

                            st.markdown("#### 📖 About Section")
                            st.text_area("Copy this to your LinkedIn About:", value=li["about"], height=280, key="li_about")

                            st.markdown("#### 🎯 Open to Work Settings")
                            st.info(f"💼 Suggested job titles: **{li['open_to_work']}**")

                        with li2:
                            st.markdown("#### 🏆 Top 10 Skills to Add")
                            for skill in li['skills']:
                                st.markdown(f'<span class="keyword-matched">{skill}</span>', unsafe_allow_html=True)

                            st.markdown("#### ✏️ Experience Tips")
                            for tip in li['experience_tips']:
                                st.markdown(f'<div class="suggestion-item">{tip}</div>', unsafe_allow_html=True)

                        if st.button("🔄 Regenerate", key="regen_li"):
                            st.session_state['linkedin_data'] = None
                            st.rerun()


# ══════════════════════════════════════════════
# TAB 5 — EXPORT
# ══════════════════════════════════════════════

with tab_export:
    if not st.session_state.get('analysis_complete'):
        st.info("👆 Run the analysis first.")
    else:
        tailoring    = st.session_state['tailoring_results']
        tailored_txt = tailoring.get('tailored_text','')
        contact      = st.session_state['parsed_resume'].get('contact_info',{})
        name         = contact.get('name','Candidate')

        st.markdown("### 📥 Download Your Optimized Resume")

        # ── Free: DOCX ──
        col_d1, col_d2, col_d3 = st.columns(3)

        with col_d1:
            st.markdown("#### 📝 DOCX — Free")
            st.caption("ATS-safe, editable in Word / Google Docs")
            try:
                docx_bytes = generate_docx(tailored_txt, name)
                st.download_button("⬇️ Download DOCX", data=docx_bytes,
                    file_name="tailored_resume.docx",
                    mime="application/vnd.openxmlformats-officedocument.wordprocessingml.document",
                    use_container_width=True)
                if st.session_state.get("_docx_logged") is None:
                    log_event("download", template="docx")
                    st.session_state["_docx_logged"] = True
            except ImportError as e:
                st.warning(f"DOCX requires python-docx: {e}")

        with col_d2:
            st.markdown("#### 📄 Basic PDF — Free")
            st.caption("Clean, submission-ready")
            try:
                pdf_bytes = generate_pdf(tailored_txt, name)
                st.download_button("⬇️ Download PDF", data=pdf_bytes,
                    file_name="tailored_resume.pdf", mime="application/pdf",
                    use_container_width=True)
            except ImportError as e:
                st.warning(f"PDF requires fpdf2: {e}")

        with col_d3:
            st.markdown("#### 📊 Analysis Report — Free")
            st.caption("Detailed ATS breakdown")
            report = generate_analysis_report(
                st.session_state['ats_before'], st.session_state['ats_after'],
                st.session_state['match_results'], tailoring)
            st.download_button("⬇️ Download Report", data=report,
                file_name="ats_analysis_report.txt", mime="text/plain",
                use_container_width=True)

        st.markdown("---")

        # ── Premium: Templates ──
        st.markdown("### 🎨 Premium PDF Templates")
        if not is_feature_unlocked("templates"):
            st.markdown("""
            <div class="premium-lock">
                <div class="lock-icon">⭐</div>
                <div class="lock-msg">Unlock <b>11 professionally designed templates</b>:<br>
                Classic · Modern Teal · Executive Navy · Minimal · Technical · Data Scientist · Consultant · MBA · Creative · Academic · Student</div>
            </div>""", unsafe_allow_html=True)
            if st.button("🔓 Unlock Pro Resume — ₹99", key="unlock_templates"):
                show_upgrade_dialog()
        else:
            template_names = get_template_names()
            st.markdown("**Select a template:**")
            tmpl_keys = list(template_names.keys())
            tmpl_cols = st.columns(6)
            if 'selected_template' not in st.session_state:
                st.session_state['selected_template'] = 'modern'

            for i, key in enumerate(tmpl_keys):
                with tmpl_cols[i % 6]:
                    sel = st.session_state.get('selected_template') == key
                    btn_style = "primary" if sel else "secondary"
                    if st.button(template_names[key], key=f"tmpl_{key}",
                                 type=btn_style, use_container_width=True):
                        st.session_state['selected_template'] = key

            chosen_tmpl = st.session_state.get('selected_template', 'modern')
            st.markdown(f"**Selected:** {template_names.get(chosen_tmpl, chosen_tmpl)}")

            try:
                premium_pdf = generate_premium_pdf(tailored_txt, name, chosen_tmpl)
                st.download_button(
                    f"⬇️ Download Premium PDF ({template_names.get(chosen_tmpl, chosen_tmpl)})",
                    data=premium_pdf,
                    file_name=f"resume_{chosen_tmpl}.pdf",
                    mime="application/pdf",
                    use_container_width=True,
                    type="primary",
                )
                log_event("download", template=chosen_tmpl)
            except Exception as e:
                st.error(f"Template generation error: {e}")

        # Report preview
        st.markdown("---")
        with st.expander("📊 Report Preview", expanded=False):
            st.code(report, language=None)


# ══════════════════════════════════════════════
# TAB 6 — ANALYTICS
# ══════════════════════════════════════════════

with tab_analytics:
    if not is_feature_unlocked("analytics"):
        st.markdown("### 📈 Usage Analytics")
        st.markdown("""
        <div class="premium-lock">
            <div class="lock-icon">⭐</div>
            <div class="lock-msg">
                <b>Analytics Dashboard</b> (Lifetime plan) — track:<br>
                Resumes analyzed · Average ATS improvement · Features used · Templates popular · Downloads
            </div>
        </div>""", unsafe_allow_html=True)
        if st.button("🔓 Unlock Lifetime — ₹499", key="unlock_analytics"):
            show_upgrade_dialog()

        # Still show basic stats visible to all
        st.markdown("---")
        st.markdown("### 📊 Session Stats")
        s = get_summary()
        col_s1, col_s2, col_s3, col_s4 = st.columns(4)
        metrics = [
            ("📄 Resumes Analyzed", s["resumes_analyzed"]),
            ("📈 Avg ATS Improvement", f"+{s['avg_improvement']:.1f}"),
            ("📝 Cover Letters", s["cover_letters"]),
            ("⬇️ Downloads", s["downloads"]),
        ]
        for col, (label, val) in zip([col_s1,col_s2,col_s3,col_s4], metrics):
            with col: st.metric(label, val)
    else:
        st.markdown("### 📈 Analytics Dashboard")
        s = get_summary()

        cols_m = st.columns(4)
        metrics = [
            ("📄 Resumes Analyzed", s["resumes_analyzed"], None),
            ("📈 Avg Improvement",  f"+{s['avg_improvement']:.1f} pts", None),
            ("📝 Cover Letters",    s["cover_letters"], None),
            ("⬇️ Downloads",        s["downloads"], None),
        ]
        for col, (label, val, delta) in zip(cols_m, metrics):
            with col: st.metric(label, val, delta)

        st.markdown("---")
        ac1, ac2 = st.columns(2)

        with ac1:
            st.markdown("#### ATS Score Averages")
            if s["avg_ats_before"] > 0:
                fig_ats = go.Figure(go.Bar(
                    x=["Before Optimization","After Optimization"],
                    y=[s["avg_ats_before"], s["avg_ats_after"]],
                    marker_color=['#f5576c','#4facfe'],
                    text=[f"{s['avg_ats_before']:.1f}",f"{s['avg_ats_after']:.1f}"],
                    textposition='auto',
                ))
                fig_ats.update_layout(plot_bgcolor='rgba(0,0,0,0)',
                    paper_bgcolor='rgba(0,0,0,0)', font=dict(family='Inter'),
                    yaxis=dict(range=[0,100]), height=280, margin=dict(l=20,r=20,t=20,b=20))
                st.plotly_chart(fig_ats, use_container_width=True)
            else:
                st.info("Analyze some resumes to see ATS score trends.")

        with ac2:
            st.markdown("#### Template Popularity")
            tmpl_used = s.get("templates_used",{})
            if tmpl_used:
                fig_t = go.Figure(go.Pie(
                    labels=list(tmpl_used.keys()),
                    values=list(tmpl_used.values()),
                    hole=.4,
                ))
                fig_t.update_layout(height=280, margin=dict(l=20,r=20,t=20,b=20),
                    paper_bgcolor='rgba(0,0,0,0)', font=dict(family='Inter'))
                st.plotly_chart(fig_t, use_container_width=True)
            else:
                st.info("Download some resumes to see template stats.")

        st.markdown("---")
        st.markdown("#### Feature Usage")
        feat_data = {
            "AI Reviews": s["reviews_generated"],
            "Cover Letters": s["cover_letters"],
            "Interview Preps": s["interview_preps"],
            "LinkedIn Optimized": s["linkedin_optimized"],
        }
        feat_fig = go.Figure(go.Bar(
            x=list(feat_data.keys()), y=list(feat_data.values()),
            marker_color='#667eea', opacity=.85,
        ))
        feat_fig.update_layout(plot_bgcolor='rgba(0,0,0,0)',
            paper_bgcolor='rgba(0,0,0,0)', font=dict(family='Inter'),
            height=250, margin=dict(l=20,r=20,t=10,b=10),
            yaxis=dict(gridcolor='rgba(0,0,0,.05)'))
        st.plotly_chart(feat_fig, use_container_width=True)


# ─────────────────────────────────────────────
# Footer
# ─────────────────────────────────────────────

st.markdown("---")
st.markdown(
    "<div style='text-align:center;color:#999;font-size:.78rem;padding:.8rem'>"
    "AI Career Toolkit · Resume · Cover Letter · Interview Prep · LinkedIn · ATS Score · "
    "Built with Python, Streamlit &amp; NLP · "
    "ATS scores are estimates, not exact replicas of real ATS algorithms"
    "</div>",
    unsafe_allow_html=True,
)
