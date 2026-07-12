import json

from agents import function_tool

import storage
from llm import generate_json


@function_tool
def get_candidate_profile() -> str:
    """Return whatever resume/job-description info has already been parsed
    for this user, if any. Call this before creating a new session so you
    know if a resume/JD is on file."""
    resume = storage.read_json(storage.resume_path(), None)
    jd = storage.read_json(storage.jd_path(), None)
    if not resume and not jd:
        return "No resume or job description has been uploaded yet."
    return json.dumps({"resume": resume, "job_description": jd}, indent=2)


async def build_interview_context(role: str, company: str, track: str) -> dict:
    """Not an agent tool - called internally by create_interview_session."""
    resume = storage.read_json(storage.resume_path(), {})
    jd = storage.read_json(storage.jd_path(), {})
    return await generate_json(
        "You build interview-prep context profiles from a candidate's resume "
        "and a target job description.",
        f"Role: {role}\nCompany: {company or '(not specified)'}\nInterview track: {track}\n"
        f"Candidate resume data: {resume}\nJob description data: {jd}\n\n"
        "Return JSON with keys: role, company, experience_level, required_skills, "
        "nice_to_have, focus_topics, candidate_strengths, candidate_gaps.",
    )