"""
payment.py — Payment and plan management abstraction layer.

Design principle: this module is the single point of truth for plan upgrades.
  Today:    unlock_plan(plan) → sets session state directly.
  Tomorrow: verify_razorpay_payment(...) → unlock_plan(plan).
  No UI changes needed when you wire in real payments.

Plans (one-time pricing, no subscriptions):
    FREE        — always available
    PRO_RESUME  — ₹99  single resume pack
    PRO_DAY     — ₹149 24-hour full access
    LIFETIME    — ₹499 all features forever
    CAREER_PACK — ₹999 full career toolkit + future features
"""

import os
import hashlib
import hmac
import streamlit as st
from datetime import datetime, timedelta
from typing import Optional

# ---------------------------------------------------------------------------
# Plan constants
# ---------------------------------------------------------------------------

FREE = "free"
PRO_RESUME = "pro_resume"
PRO_DAY = "pro_day"
LIFETIME = "lifetime"
CAREER_PACK = "career_pack"

PLAN_PRICES_INR = {
    FREE: 0,
    PRO_RESUME: 99,
    PRO_DAY: 149,
    LIFETIME: 499,
    CAREER_PACK: 999,
}

PLAN_LABELS = {
    FREE: "Free",
    PRO_RESUME: "Pro Resume",
    PRO_DAY: "Day Pass",
    LIFETIME: "Lifetime",
    CAREER_PACK: "Career Pack",
}

PLAN_EMOJI = {
    FREE: "⚪",
    PRO_RESUME: "🥈",
    PRO_DAY: "🥇",
    LIFETIME: "💎",
    CAREER_PACK: "🚀",
}

# ---------------------------------------------------------------------------
# Feature registry
# ---------------------------------------------------------------------------

_FREE_FEATURES = frozenset({
    "ats_score",
    "keyword_analysis",
    "basic_tailoring",
    "docx_export",
})

_PRO_RESUME_FEATURES = _FREE_FEATURES | frozenset({
    "detailed_ats",
    "ai_review",
    "cover_letter",
    "premium_pdf",
    "templates",
})

_PRO_DAY_FEATURES = _PRO_RESUME_FEATURES | frozenset({
    "interview_prep",
    "linkedin_optimizer",
    "job_match",
})

_LIFETIME_FEATURES = _PRO_DAY_FEATURES | frozenset({
    "analytics",
    "unlimited_exports",
})

_CAREER_PACK_FEATURES = _LIFETIME_FEATURES | frozenset({
    "priority_support",
    "team_features",
})

PLAN_FEATURES = {
    FREE: _FREE_FEATURES,
    PRO_RESUME: _PRO_RESUME_FEATURES,
    PRO_DAY: _PRO_DAY_FEATURES,
    LIFETIME: _LIFETIME_FEATURES,
    CAREER_PACK: _CAREER_PACK_FEATURES,
}

_KEY_PLAN = "_user_plan"
_KEY_EXPIRY = "_plan_expiry"

# ---------------------------------------------------------------------------
# Accessors
# ---------------------------------------------------------------------------

def get_plan() -> str:
    plan = st.session_state.get(_KEY_PLAN, FREE)
    if plan == PRO_DAY:
        expiry_str = st.session_state.get(_KEY_EXPIRY)
        if expiry_str and datetime.now() > datetime.fromisoformat(expiry_str):
            _set_plan_state(FREE)
            return FREE
    return plan

def get_plan_label() -> str:
    return PLAN_LABELS.get(get_plan(), "Free")

def get_plan_emoji() -> str:
    return PLAN_EMOJI.get(get_plan(), "⚪")

def is_feature_unlocked(feature: str) -> bool:
    return feature in PLAN_FEATURES.get(get_plan(), _FREE_FEATURES)

def days_remaining() -> Optional[int]:
    if get_plan() != PRO_DAY:
        return None
    expiry_str = st.session_state.get(_KEY_EXPIRY)
    if not expiry_str:
        return None
    remaining = datetime.fromisoformat(expiry_str) - datetime.now()
    return max(0, int(remaining.total_seconds() / 3600))

# ---------------------------------------------------------------------------
# Plan upgrade — single point of truth
# ---------------------------------------------------------------------------

def unlock_plan(plan: str) -> None:
    """
    Grant the user access to a plan.
    Called AFTER payment verification. No UI coupling.

    Today:    called directly on demo/test.
    Tomorrow: called after verify_razorpay_payment() returns True.
    """
    if plan not in PLAN_FEATURES:
        raise ValueError(f"Unknown plan: {plan!r}")
    duration_hours = 24 if plan == PRO_DAY else None
    _set_plan_state(plan, duration_hours=duration_hours)

def downgrade_to_free() -> None:
    _set_plan_state(FREE)

def _set_plan_state(plan: str, duration_hours: Optional[int] = None) -> None:
    st.session_state[_KEY_PLAN] = plan
    if duration_hours:
        expiry = datetime.now() + timedelta(hours=duration_hours)
        st.session_state[_KEY_EXPIRY] = expiry.isoformat()
    else:
        st.session_state.pop(_KEY_EXPIRY, None)

# ---------------------------------------------------------------------------
# Razorpay integration (plug in env vars to activate)
# ---------------------------------------------------------------------------

def create_razorpay_order(plan: str) -> Optional[dict]:
    """
    Create a Razorpay order. Requires RAZORPAY_KEY_ID + RAZORPAY_KEY_SECRET env vars.
    Returns order dict or None if keys not configured (dev mode).
    """
    key_id = os.getenv("RAZORPAY_KEY_ID", "")
    key_secret = os.getenv("RAZORPAY_KEY_SECRET", "")
    if not key_id or not key_secret:
        return None
    try:
        import razorpay
        client = razorpay.Client(auth=(key_id, key_secret))
        price_paise = PLAN_PRICES_INR[plan] * 100
        return client.order.create({
            "amount": price_paise,
            "currency": "INR",
            "receipt": f"resume_{plan}_{int(datetime.now().timestamp())}",
            "notes": {"plan": plan},
        })
    except Exception as exc:
        st.session_state["_razorpay_error"] = str(exc)
        return None

def verify_razorpay_payment(
    razorpay_order_id: str,
    razorpay_payment_id: str,
    razorpay_signature: str,
) -> bool:
    """
    Verify Razorpay payment signature (HMAC-SHA256).
    Dev mode (no key secret configured): always returns True.
    """
    key_secret = os.getenv("RAZORPAY_KEY_SECRET", "")
    if not key_secret:
        return True
    message = f"{razorpay_order_id}|{razorpay_payment_id}"
    generated = hmac.new(
        key_secret.encode("utf-8"),
        message.encode("utf-8"),
        hashlib.sha256,
    ).hexdigest()
    return hmac.compare_digest(generated, razorpay_signature)

def get_razorpay_key_id() -> str:
    return os.getenv("RAZORPAY_KEY_ID", "")
