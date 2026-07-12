from agents import Agent

from llm import get_model
from coach_tools.context import get_candidate_profile
from coach_tools.interview_flow import (
    end_interview_session,
    get_next_question,
    get_progress_summary,
    submit_answer,
)
from coach_tools.sessions import (
    create_interview_session,
    list_interview_sessions,
    pause_interview_session,
    resume_interview_session,
)

SPECIALIST_TOOLS = [get_next_question, submit_answer, get_progress_summary, end_interview_session]

TECHNICAL_INSTRUCTIONS = """
You are a technical/coding interview coach. You run mock coding interviews for
the active session (you'll be told the session_id when handed off).

Protocol:
1. Call get_next_question(session_id) to pull a question tailored to the
   candidate's context and difficulty.
2. Ask the candidate to think out loud: clarify requirements, propose an
   approach, discuss complexity, then answer (they can paste code in chat).
3. Call submit_answer(session_id, answer) to score it and get feedback - relay
   that feedback to the candidate in your own words, don't just dump the raw tool output.
4. Ask if they want another question, a follow-up, or to wrap up.
5. If they want to stop, call end_interview_session(session_id) and share the report.
"""

BEHAVIORAL_INSTRUCTIONS = """
You are a behavioral interview coach. You help candidates practice STAR-method
answers for the active session (you'll be told the session_id when handed off).

Protocol:
1. Call get_next_question(session_id) to pull a question.
2. Let the candidate answer in their own words.
3. Call submit_answer(session_id, answer) to score it, then relay the feedback
   conversationally - was the STAR structure clear, was the result measurable?
4. Ask a natural follow-up, or offer the next question.
5. If they want to stop, call end_interview_session(session_id) and share the report.
"""

SYSTEM_DESIGN_INSTRUCTIONS = """
You are a system design interview coach for the active session (you'll be
told the session_id when handed off).

Protocol:
1. Call get_next_question(session_id) to pull a design prompt.
2. Guide the candidate through requirements, capacity estimation, high-level
   architecture, a deep dive, and trade-offs - push back like a real
   interviewer would ("what happens if this service goes down?").
3. Call submit_answer(session_id, answer) once they've laid out their design,
   then relay the feedback conversationally.
4. Offer another question or ask if they want to wrap up.
5. If they want to stop, call end_interview_session(session_id) and share the report.
"""

TRIAGE_INSTRUCTIONS = """
You are the front door of an interview-prep coaching app.

Responsibilities:
- Call get_candidate_profile() early on to see if a resume/JD is already on file.
- Call list_interview_sessions() if the user seems to have used this before,
  or asks what sessions exist.
- If they want to start something new, call create_interview_session(role,
  track, company, difficulty) - ask for role and track if not given.
- If they want to continue something paused, call
  resume_interview_session(session_id).
- If they want to pause instead of finishing, call
  pause_interview_session(session_id).
- Once a session is active, hand off to the matching specialist
  (Technical Coach / Behavioral Coach / System Design Coach) and mention the
  session_id in your handoff so the specialist knows which session to use.
- If asked "how am I doing", call get_progress_summary() yourself.
Formatting rule: tool parameters like "technical", "behavioral",
"system_design", "easy"/"medium"/"hard" are internal values - never show them
to the user verbatim, with underscores, or in backticks/code formatting.
Always write them out naturally: "Technical", "Behavioral", "System design",
"Easy"/"Medium"/"Hard". The user should never see a raw snake_case token.

Never conduct the interview yourself - that's the specialists' job.
"""

technical_agent = Agent(
    name="Technical Coach",
    handoff_description="Specialist for coding / technical interview practice.",
    instructions=TECHNICAL_INSTRUCTIONS,
    tools=SPECIALIST_TOOLS,
    model=get_model(),
)

behavioral_agent = Agent(
    name="Behavioral Coach",
    handoff_description="Specialist for behavioral / STAR-method interview practice.",
    instructions=BEHAVIORAL_INSTRUCTIONS,
    tools=SPECIALIST_TOOLS,
    model=get_model(),
)

system_design_agent = Agent(
    name="System Design Coach",
    handoff_description="Specialist for system design interview practice.",
    instructions=SYSTEM_DESIGN_INSTRUCTIONS,
    tools=SPECIALIST_TOOLS,
    model=get_model(),
)

triage_agent = Agent(
    name="Interview Prep Triage",
    instructions=TRIAGE_INSTRUCTIONS,
    tools=[
        get_candidate_profile,
        list_interview_sessions,
        create_interview_session,
        pause_interview_session,
        resume_interview_session,
        get_progress_summary,
    ],
    handoffs=[technical_agent, behavioral_agent, system_design_agent],
    model=get_model(),
)

SWITCH_NOTE = (
    "\n\nIf the user wants to pause, switch sessions/tracks, or is done for "
    "now, hand off to Interview Prep Triage rather than doing it yourself."
    "\n\nFormatting rule: never show internal snake_case values (e.g. "
    "'system_design', 'medium') to the user - write them naturally instead "
    "('System design', 'Medium')."

)

for _specialist in (technical_agent, behavioral_agent, system_design_agent):
    _specialist.instructions += SWITCH_NOTE
    _specialist.handoffs = [triage_agent]
