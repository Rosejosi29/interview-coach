from pathlib import Path

from pypdf import PdfReader

import storage
from llm import generate_json


def _extract_pdf_text(path: Path) -> str:
    reader = PdfReader(path)
    return "\n".join(page.extract_text() or "" for page in reader.pages)


async def parse_resume_file(pdf_path: Path) -> dict:
    text = _extract_pdf_text(pdf_path)
    data = await generate_json(
        "You extract structured information from resumes.",
        f"Resume text:\n{text[:8000]}\n\n"
        "Return JSON with keys: projects, experience, skills, education, achievements "
        "(each a list of short strings).",
    )
    storage.write_json(storage.resume_path(), data)
    return data


async def parse_job_description_file(pdf_path: Path) -> dict:
    text = _extract_pdf_text(pdf_path)
    return await _parse_job_description_text(text)


async def parse_job_description_text(text: str) -> dict:
    return await _parse_job_description_text(text)


async def _parse_job_description_text(text: str) -> dict:
    data = await generate_json(
        "You extract structured information from job descriptions.",
        f"Job description text:\n{text[:8000]}\n\n"
        "Return JSON with keys: responsibilities, requirements, technologies, "
        "leadership_expectations, soft_skills (each a list of short strings).",
    )
    storage.write_json(storage.jd_path(), data)
    return data