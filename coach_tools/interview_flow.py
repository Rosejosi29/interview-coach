from collections import Counter

from agents import function_tool

import storage
from llm import generate_json

TRACK_LABELS = {
    "technical": "technical/coding",
    "behavioral": "behavioral",
    "system_design": "system design",
}


def _recurring_weaknesses(session_id: str | None, limit: int = 20) -> list[str]:
    progress = storage.read_json(storage.progress_path(), [])
    if session_id:
        progress = [p for p in progress if p["session_id"] == session_id]
    counter: Counter = Counter()
    for entry in progress[-limit:]:
        for w in entry.get("scorecard", {}).get("weaknesses", []):
            counter[w] += 1
    return [w for w, _ in counter.most_common(5)]


@function_tool
async def get_next_question(session_id: str) -> str:
    """Generate the next interview question for this session, tailored to the
    candidate's context, difficulty, and past weak areas."""
    path = storage.interview_path(session_id)
    data = storage.read_json(path, None)
    if not data:
        return f"No session found with id '{session_id}'."

    weaknesses = _recurring_weaknesses(session_id)
    result = await generate_json(
        f"You write {TRACK_LABELS.get(data['track'], data['track'])} interview questions.",
        f"Context: {data['context']}\nDifficulty: {data['difficulty']}\n"
        f"Previously asked: {[q.get('question') for q in data['completed_questions']]}\n"
        f"Candidate's recurring weaknesses: {weaknesses}\n\n"
        "Return JSON with keys: question, competency, difficulty, follow_ups (list of strings).",
    )
    data["current_question"] = result
    data["updated_at"] = storage.now_iso()
    storage.write_json(path, data)
    return result.get("question", "(failed to generate a question - try again)")


@function_tool
async def submit_answer(session_id: str, answer: str) -> str:
    """Score the candidate's answer to the current question, log it, and
    update their progress/weakness tracking."""
    path = storage.interview_path(session_id)
    data = storage.read_json(path, None)
    if not data:
        return f"No session found with id '{session_id}'."
    question = data.get("current_question")
    if not question:
        return "There's no active question to answer - call get_next_question first."

    scorecard = await generate_json(
        "You grade interview answers the way an experienced interviewer would.",
        f"Question: {question.get('question')}\n"
        f"Expected competency: {question.get('competency')}\n"
        f"Candidate's answer: {answer}\n\n"
        "Return JSON with keys: communication, technical_accuracy, depth, confidence, "
        "structure, overall (all integers 1-10), strengths (list of strings), "
        "weaknesses (list of strings), feedback (string).",
    )

    entry = {
        "timestamp": storage.now_iso(),
        "session_id": session_id,
        "track": data["track"],
        "question": question.get("question"),
        "answer": answer,
        "scorecard": scorecard,
    }
    progress = storage.read_json(storage.progress_path(), [])
    progress.append(entry)
    storage.write_json(storage.progress_path(), progress)

    data["completed_questions"].append(question)
    data["current_question"] = None
    data["updated_at"] = storage.now_iso()
    storage.write_json(path, data)

    follow_ups = question.get("follow_ups") or []
    return (
        f"Scores - overall {scorecard.get('overall', '?')}/10 "
        f"(communication {scorecard.get('communication', '?')}, "
        f"technical accuracy {scorecard.get('technical_accuracy', '?')}, "
        f"depth {scorecard.get('depth', '?')}, confidence {scorecard.get('confidence', '?')}, "
        f"structure {scorecard.get('structure', '?')}).\n"
        f"Feedback: {scorecard.get('feedback', '')}\n"
        f"Suggested follow-up: {follow_ups[0] if follow_ups else '(none)'}"
    )


@function_tool
def get_progress_summary(session_id: str = "") -> str:
    """Summarize practice history and recurring weaknesses - for one session
    (pass session_id) or across all of this user's sessions (leave blank)."""
    progress = storage.read_json(storage.progress_path(), [])
    if session_id:
        progress = [p for p in progress if p["session_id"] == session_id]
    if not progress:
        return "No practice history yet."

    overalls = [p["scorecard"].get("overall", 0) for p in progress if "scorecard" in p]
    avg = sum(overalls) / len(overalls) if overalls else 0
    weaknesses = _recurring_weaknesses(session_id or None)
    return (
        f"Attempts: {len(progress)}\n"
        f"Average overall score: {avg:.1f}/10\n"
        f"Most common weaknesses: {', '.join(weaknesses) if weaknesses else 'none identified yet'}"
    )


@function_tool
def end_interview_session(session_id: str) -> str:
    """Wrap up an interview session: mark it complete and produce a summary report."""
    path = storage.interview_path(session_id)
    data = storage.read_json(path, None)
    if not data:
        return f"No session found with id '{session_id}'."

    all_progress = storage.read_json(storage.progress_path(), [])
    session_progress = [p for p in all_progress if p["session_id"] == session_id]
    overalls = [p["scorecard"].get("overall", 0) for p in session_progress if "scorecard" in p]
    avg = sum(overalls) / len(overalls) if overalls else 0
    weaknesses = _recurring_weaknesses(session_id)

    data["status"] = "completed"
    data["updated_at"] = storage.now_iso()
    storage.write_json(path, data)

    return (
        f"Session report for '{session_id}' ({data['role']}, {data['track']})\n"
        f"Questions answered: {len(session_progress)}\n"
        f"Average score: {avg:.1f}/10\n"
        f"Repeated weaknesses: {', '.join(weaknesses) if weaknesses else 'none'}\n"
        "Recommended practice: revisit the weaknesses above before your next mock interview."
    )