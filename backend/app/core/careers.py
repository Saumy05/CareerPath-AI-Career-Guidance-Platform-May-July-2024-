"""Career guidance: which roles fit now, which are reachable next, and what to learn (in order)."""
from __future__ import annotations

from collections import Counter
from typing import Dict, List, Optional

from ..data.jobs import JOBS
from ..data.roles import FAMILIES, LEVELS, ROLES, ROLES_BY_ID
from ..data.skills import CATEGORY_LABELS, SKILLS
from .resume import Profile

FIT_NOW_THRESHOLD = 0.6      # at least this ready (core skills mostly held) to count as "fits you now"
_DEMAND = Counter(s for j in JOBS for s in set(j["required"] + j["nice"]))
LEVEL_NUM = {name: num for num, name in LEVELS.items()}


def readiness(have: set, role: dict) -> float:
    """0-1: how ready someone with `have` is for `role` (core skills 80%, nice-to-have 20%)."""
    core = [s for s in role["core"]]
    nice = role["nice"]
    core_cov = sum(1 for s in core if s in have) / len(core) if core else 1.0
    nice_cov = sum(1 for s in nice if s in have) / len(nice) if nice else 0.0
    return 0.8 * core_cov + 0.2 * nice_cov


def build_roadmap(missing: List[str], have: set) -> List[dict]:
    """Order skills to learn so prerequisites come first; more in-demand skills come earlier."""
    wanted = set(missing)
    steps: Dict[str, dict] = {}

    def add(skill: str, requested: bool) -> None:
        if skill in have or skill in steps:
            return
        for pre in SKILLS[skill]["requires"]:
            add(pre, False)
        steps[skill] = {"skill": skill, "category": SKILLS[skill]["category"],
                        "category_label": CATEGORY_LABELS[SKILLS[skill]["category"]],
                        "demand": _DEMAND.get(skill, 0), "is_prerequisite": not requested,
                        "requires": [p for p in SKILLS[skill]["requires"] if p not in have]}

    # Most in-demand first; a skill's own prerequisites are inserted before it.
    for skill in sorted(wanted, key=lambda s: (-_DEMAND.get(s, 0), s)):
        add(skill, True)
    for skill in wanted:
        steps[skill]["is_prerequisite"] = False
    order = list(steps)
    return [dict(steps[s], order=i + 1) for i, s in enumerate(order)]


def gap_for_job(job: dict, have: set) -> dict:
    missing_req = [s for s in job["required"] if s not in have]
    missing_nice = [s for s in job["nice"] if s not in have]
    return {
        "job_id": job["id"], "title": job["title"],
        "have": [s for s in job["required"] if s in have], "missing_required": missing_req, "missing_nice": missing_nice,
        "roadmap": build_roadmap(missing_req, have),
    }


def _role_summary(role: dict, have: set) -> dict:
    missing_core = [s for s in role["core"] if s not in have]
    return {
        "id": role["id"], "title": role["title"], "family": role["family"], "family_label": FAMILIES[role["family"]],
        "level": LEVELS[role["level"]], "years": list(role["years"]), "blurb": role["blurb"],
        "readiness": round(readiness(have, role), 3), "have": [s for s in role["core"] if s in have],
        "missing_core": missing_core, "roadmap": build_roadmap(missing_core, have),
    }


def career_paths(profile: Profile, top_current: int = 3, top_next: int = 4) -> dict:
    """Roles that fit now and realistic next steps, each with a gap analysis and learning roadmap."""
    have = set(profile.all_skill_names)
    level = LEVEL_NUM.get(profile.seniority, 3)
    scored = [(readiness(have, r), r) for r in ROLES]

    # Fits now: roles you are mostly ready for, at or just above your level.
    fit = [(s, r) for s, r in scored if s >= FIT_NOW_THRESHOLD and r["level"] <= level + 1]
    fit.sort(key=lambda t: (-t[0], abs(t[1]["level"] - level), t[1]["id"]))
    fit_roles = [r for _, r in fit[:top_current]]
    current = [_role_summary(r, have) for r in fit_roles]
    current_ids = {c["id"] for c in current}

    # Next steps: follow the career graph out from the roles that fit you, up to two hops. Never suggest a
    # role below your current ones, and rank nearer steps ahead of further ones.
    floor = min((r["level"] for r in fit_roles), default=level)
    depth: Dict[str, int] = {}
    frontier = [r["id"] for r in fit_roles]
    for hop in (1, 2):
        following = []
        for rid in frontier:
            for nxt in ROLES_BY_ID[rid]["next"]:
                if nxt not in depth and nxt not in current_ids and ROLES_BY_ID[nxt]["level"] >= floor:
                    depth[nxt] = hop
                    following.append(nxt)
        frontier = following
    ranked = sorted(depth, key=lambda rid: (depth[rid], -readiness(have, ROLES_BY_ID[rid]), rid))
    return {"fit_now": current, "next_steps": [_role_summary(ROLES_BY_ID[rid], have) for rid in ranked[:top_next]]}


def skill_demand(limit: int = 15) -> List[dict]:
    """The most requested skills across the job dataset."""
    return [{"skill": s, "jobs": n, "category": SKILLS[s]["category"]} for s, n in _DEMAND.most_common(limit)]
