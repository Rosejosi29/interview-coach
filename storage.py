import contextvars
import json
import re
from datetime import datetime, timezone
from pathlib import Path
from typing import Any

STORAGE_ROOT = Path(__file__).parent / "storage"
INTERVIEWS_DIR = STORAGE_ROOT / "interviews"
PROGRESS_DIR = STORAGE_ROOT / "progress"
RESUMES_DIR = STORAGE_ROOT / "resumes"
JD_DIR = STORAGE_ROOT / "job_descriptions"

for _d in (INTERVIEWS_DIR, PROGRESS_DIR, RESUMES_DIR, JD_DIR):
    _d.mkdir(parents=True, exist_ok=True)

current_user_id: contextvars.ContextVar[str] = contextvars.ContextVar(
    "current_user_id", default="default_user"
)


def slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", text.lower()).strip("_") or "session"


def now_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def user_dir(base: Path) -> Path:
    d = base / current_user_id.get()
    d.mkdir(parents=True, exist_ok=True)
    return d


def read_json(path: Path, default: Any) -> Any:
    if not path.exists():
        return default
    with open(path) as f:
        return json.load(f)


def write_json(path: Path, data: Any) -> None:
    with open(path, "w") as f:
        json.dump(data, f, indent=2)


def interview_path(session_id: str) -> Path:
    return user_dir(INTERVIEWS_DIR) / f"{session_id}.json"


def all_interview_paths() -> list[Path]:
    return sorted(user_dir(INTERVIEWS_DIR).glob("*.json"))


def progress_path() -> Path:
    return user_dir(PROGRESS_DIR) / "progress.json"


def resume_path() -> Path:
    return user_dir(RESUMES_DIR) / "resume.json"


def jd_path() -> Path:
    return user_dir(JD_DIR) / "job_description.json"