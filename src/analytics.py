"""
analytics.py — Local usage analytics stored in outputs/analytics.json.

Tracks: resumes analyzed, ATS improvements, feature usage, downloads.
All data stays on disk — no external services.
"""

import json
from pathlib import Path
from datetime import datetime

_FILE = Path(__file__).parent.parent / "outputs" / "analytics.json"


def log_event(event: str, **metadata) -> None:
    """Append a timestamped event to the analytics log."""
    data = _load()
    data["events"].append({"ts": datetime.now().isoformat(), "event": event, **metadata})
    data["summary"] = _compute(data["events"])
    _save(data)


def get_summary() -> dict:
    return _load().get("summary", _empty_summary())


def _load() -> dict:
    try:
        _FILE.parent.mkdir(parents=True, exist_ok=True)
        if _FILE.exists():
            return json.loads(_FILE.read_text())
    except Exception:
        pass
    return {"events": [], "summary": _empty_summary()}


def _save(data: dict) -> None:
    try:
        _FILE.parent.mkdir(parents=True, exist_ok=True)
        _FILE.write_text(json.dumps(data, indent=2))
    except Exception:
        pass


def _empty_summary() -> dict:
    return {
        "resumes_analyzed": 0,
        "avg_ats_before": 0.0,
        "avg_ats_after": 0.0,
        "avg_improvement": 0.0,
        "cover_letters": 0,
        "interview_preps": 0,
        "linkedin_optimized": 0,
        "downloads": 0,
        "templates_used": {},
        "reviews_generated": 0,
    }


def _compute(events: list) -> dict:
    s = _empty_summary()
    befores, afters = [], []

    for e in events:
        ev = e.get("event", "")
        if ev == "analyze":
            s["resumes_analyzed"] += 1
            if "ats_before" in e: befores.append(e["ats_before"])
            if "ats_after"  in e: afters.append(e["ats_after"])
        elif ev == "cover_letter":
            s["cover_letters"] += 1
        elif ev == "interview_prep":
            s["interview_preps"] += 1
        elif ev == "linkedin_optimize":
            s["linkedin_optimized"] += 1
        elif ev == "download":
            s["downloads"] += 1
            t = e.get("template", "classic")
            s["templates_used"][t] = s["templates_used"].get(t, 0) + 1
        elif ev == "ai_review":
            s["reviews_generated"] += 1

    if befores: s["avg_ats_before"] = round(sum(befores) / len(befores), 1)
    if afters:  s["avg_ats_after"]  = round(sum(afters)  / len(afters),  1)
    if befores and afters:
        s["avg_improvement"] = round(s["avg_ats_after"] - s["avg_ats_before"], 1)

    return s
