"""Stats for the UI's right-hand panel - not agent tools, just display helpers."""

from datetime import datetime

import storage

TARGET_QUESTIONS = 10

TRACK_LABELS = {
    "technical": "Technical",
    "behavioral": "Behavioral",
    "system_design": "System design",
}


def get_session_stats(session_id: str) -> dict | None:
    data = storage.read_json(storage.interview_path(session_id), None)
    if not data:
        return None

    all_progress = storage.read_json(storage.progress_path(), [])
    session_progress = [p for p in all_progress if p["session_id"] == session_id]

    questions_answered = len(data.get("completed_questions", []))
    current_round = questions_answered + (1 if data.get("current_question") else 0)
    percent = min(100, round((questions_answered / TARGET_QUESTIONS) * 100))

    try:
        started = datetime.fromisoformat(data["created_at"])
        updated = datetime.fromisoformat(data["updated_at"])
        minutes_spent = max(0, round((updated - started).total_seconds() / 60))
    except (KeyError, ValueError):
        minutes_spent = 0

    current_question = data.get("current_question") or {}
    competency = current_question.get("competency", "")
    track_label = TRACK_LABELS.get(data["track"], data["track"])
    current_focus = f"{track_label} - {competency}" if competency else track_label

    dims = ["communication", "structure", "confidence", "depth", "overall"]
    labels = {"communication": "Communication", "structure": "Structure", "confidence": "Confidence",
              "depth": "Depth", "overall": "Overall score"}
    performance = {}
    for dim in dims:
        values = [p["scorecard"].get(dim) for p in session_progress if p.get("scorecard", {}).get(dim) is not None]
        performance[labels[dim]] = round(sum(values) / len(values), 1) if values else None

    recent_insight = None
    if session_progress:
        last = session_progress[-1].get("scorecard", {})
        recent_insight = last.get("feedback") or None

    return {
        "session_id": session_id,
        "role": data.get("role"),
        "track": data.get("track"),
        "status": data.get("status"),
        "current_round": current_round,
        "total_rounds": TARGET_QUESTIONS,
        "questions_answered": questions_answered,
        "percent_complete": percent,
        "minutes_spent": minutes_spent,
        "current_focus": current_focus,
        "performance": performance,
        "recent_insight": recent_insight,
    }