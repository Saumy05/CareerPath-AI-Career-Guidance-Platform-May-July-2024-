"""HTTP routes. Resumes are analyzed in memory and never stored or logged."""
from __future__ import annotations

import functools
from typing import List, Optional

from fastapi import APIRouter, File, Form, HTTPException, Query, UploadFile
from pydantic import BaseModel, Field

from . import config
from .core.careers import career_paths, gap_for_job, skill_demand
from .core.evaluation import evaluate
from .core.matching import Filters, Matcher
from .core.resume import ResumeError, extract_text, parse_resume
from .data.jobs import JOBS, JOBS_BY_ID
from .data.roles import FAMILIES, LEVELS
from .data.skills import SKILLS

router = APIRouter(prefix="/api")

JOB_TYPES = {"full-time", "part-time", "contract"}
LEVEL_NAMES = set(LEVELS.values())


@functools.lru_cache(maxsize=1)
def get_matcher() -> Matcher:
    return Matcher(JOBS)


def _csv(value: Optional[str], allowed: set, what: str) -> List[str]:
    items = [v.strip() for v in (value or "").split(",") if v.strip()]
    bad = [v for v in items if v not in allowed]
    if bad:
        raise HTTPException(422, f"Unknown {what}: {', '.join(bad)}. Allowed: {', '.join(sorted(allowed))}.")
    return items


def _filters(location: str, remote_only: bool, types: Optional[str], levels: Optional[str],
             salary_min: Optional[int], family: str) -> Filters:
    if family and family not in FAMILIES:
        raise HTTPException(422, f"Unknown family: {family}.")
    return Filters(location=location.strip()[:100], remote_only=remote_only,
                   types=_csv(types, JOB_TYPES, "job type"), levels=_csv(levels, LEVEL_NAMES, "level"),
                   salary_min=salary_min, family=family)


@router.get("/health")
def health():
    return {"status": "ok", "jobs": len(JOBS), "skills": len(SKILLS)}


@router.get("/meta")
def meta():
    return {
        "families": [{"id": k, "label": v} for k, v in FAMILIES.items()],
        "levels": [v for k, v in sorted(LEVELS.items()) if k >= 2],
        "types": sorted(JOB_TYPES),
        "locations": sorted({j["location"] for j in JOBS}),
        "limits": {"max_file_mb": config.MAX_FILE_BYTES // (1024 * 1024), "max_text_chars": config.MAX_TEXT_CHARS},
    }


@router.post("/analyze")
async def analyze(
    file: Optional[UploadFile] = File(None),
    text: Optional[str] = Form(None),
    location: str = Form(""),
    remote_only: bool = Form(False),
    types: Optional[str] = Form(None),
    levels: Optional[str] = Form(None),
    salary_min: Optional[int] = Form(None, ge=0, le=10_000_000),
    family: str = Form(""),
    limit: int = Form(10, ge=1, le=25),
):
    """Parse a resume (uploaded file or pasted text), rank jobs for it, and suggest career paths."""
    filters = _filters(location, remote_only, types, levels, salary_min, family)
    if file is not None and file.filename:
        data = await file.read(config.MAX_FILE_BYTES + 1)
        if len(data) > config.MAX_FILE_BYTES:
            raise HTTPException(413, f"The file is larger than {config.MAX_FILE_BYTES // (1024 * 1024)} MB.")
        try:
            content = extract_text(file.filename, data)
        except ResumeError as exc:
            raise HTTPException(400, str(exc)) from exc
    elif text and text.strip():
        content = text
    else:
        raise HTTPException(400, "Upload a resume file or paste its text.")
    if len(content) > config.MAX_TEXT_CHARS:
        content = content[: config.MAX_TEXT_CHARS]
    try:
        profile = parse_resume(content)
    except ResumeError as exc:
        raise HTTPException(400, str(exc)) from exc

    matches = get_matcher().rank(profile, content, filters, limit)
    return {
        "profile": profile.to_dict(),
        "matches": [m.to_dict() for m in matches],
        "careers": career_paths(profile),
        "filters_applied": {"location": filters.location, "remote_only": filters.remote_only, "types": list(filters.types),
                            "levels": list(filters.levels), "salary_min": filters.salary_min, "family": filters.family},
    }


@router.get("/jobs")
def list_jobs(
    q: str = Query("", max_length=100), location: str = "", remote_only: bool = False,
    types: Optional[str] = None, levels: Optional[str] = None, salary_min: Optional[int] = Query(None, ge=0),
    family: str = "", limit: int = Query(20, ge=1, le=50), offset: int = Query(0, ge=0),
):
    """Browse the job dataset without a resume."""
    filters = _filters(location, remote_only, types, levels, salary_min, family)
    needle = q.strip().lower()
    items = [j for j in JOBS if filters.allows(j)
             and (not needle or needle in j["title"].lower() or needle in j["company"].lower() or any(needle in s for s in j["required"]))]
    items.sort(key=lambda j: (j["posted_days_ago"], j["id"]))
    return {"items": items[offset: offset + limit], "total": len(items), "offset": offset, "limit": limit}


@router.get("/jobs/{job_id}")
def get_job(job_id: str):
    job = JOBS_BY_ID.get(job_id)
    if not job:
        raise HTTPException(404, "Job not found.")
    return {"job": job}


class GapRequest(BaseModel):
    skills: List[str] = Field(default_factory=list, max_length=200)


@router.post("/jobs/{job_id}/gap")
def job_gap(job_id: str, body: GapRequest):
    """Skill gap and ordered learning roadmap for one job, given the skills a person has."""
    job = JOBS_BY_ID.get(job_id)
    if not job:
        raise HTTPException(404, "Job not found.")
    have = {s.strip().lower() for s in body.skills if s.strip().lower() in SKILLS}
    return gap_for_job(job, have)


@router.get("/skills/demand")
def demand(limit: int = Query(15, ge=1, le=50)):
    return {"items": skill_demand(limit)}


@functools.lru_cache(maxsize=1)
def _evaluation() -> dict:
    return evaluate()


@router.get("/evaluation")
def evaluation():
    """How the matcher compares with a keyword baseline on the bundled synthetic test resumes."""
    return _evaluation()
