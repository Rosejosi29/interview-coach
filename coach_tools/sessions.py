"""Session manager - the tools that let the triage agent create, list, pause,
and resume interview sessions. Each session is one JSON file on disk."""

from agents import function_tool

import storage
from coach_tools.context import build_interview_context

VALID_TRACKS = {"technical", "behavioral", "system_design"}


@function_tool
async def create_interview_session(
    role: str, track: str, company: str = "", difficulty: str = "medium"
) -> str:
    """Create a new interview session and make it active.

    Args:
        role: Job role/title, e.g. "Backend Developer".
        track: One of "technical", "behavioral", "system_design".
        company: Optional target company name.
        difficulty: Starting difficulty - "easy", "medium", or "hard".
    """
    if track not in VALID_TRACKS:
        return f"Invalid track '{track}'. Must be one of {sorted(VALID_TRACKS)}."

    session_id = storage.slugify(f"{role}_{company}" if company else role)
    context = await build_interview_context(role, company, track)
    data = {
        "session_id": session_id,
        "role": role,
        "company": company,
        "track": track,
        "status": "active",
        "difficulty": difficulty,
        "context": context,
        "current_question": None,
        "completed_questions": [],
        "created_at": storage.now_iso(),
        "updated_at": storage.now_iso(),
    }
    storage.write_json(storage.interview_path(session_id), data)
    return (
        f"Created session '{session_id}' for {role}"
        f"{' at ' + company if company else ''} ({track}). Ready to start - "
        "call get_next_question when you hand off to the specialist."
    )


@function_tool
def list_interview_sessions() -> str:
    """List all interview sessions for this user with their status and progress."""
    paths = storage.all_interview_paths()
    if not paths:
        return "No interview sessions yet."
    lines = []
    for path in paths:
        d = storage.read_json(path, {})
        lines.append(
            f"- {d.get('session_id')}: {d.get('role')} ({d.get('track')}) - "
            f"{d.get('status')}, {len(d.get('completed_questions', []))} questions done"
        )
    return "\n".join(lines)


@function_tool
def pause_interview_session(session_id: str) -> str:
    """Pause an active interview session so it can be resumed later."""
    path = storage.interview_path(session_id)
    data = storage.read_json(path, None)
    if not data:
        return f"No session found with id '{session_id}'."
    data["status"] = "paused"
    data["updated_at"] = storage.now_iso()
    storage.write_json(path, data)
    return f"Paused '{session_id}'. You can resume it any time."


@function_tool
def resume_interview_session(session_id: str) -> str:
    """Resume a paused interview session, returning where it left off."""
    path = storage.interview_path(session_id)
    data = storage.read_json(path, None)
    if not data:
        return f"No session found with id '{session_id}'."
    data["status"] = "active"
    data["updated_at"] = storage.now_iso()
    storage.write_json(path, data)

    current_q = data.get("current_question")
    progress_note = (
        f"Current question: {current_q['question']}"
        if current_q
        else "Ready for a new question."
    )
    return (
        f"Resumed '{session_id}' ({data['role']}, {data['track']}). "
        f"{len(data['completed_questions'])} questions completed so far. {progress_note}"
    )
