"""Rank jobs for a resume: weighted skill coverage + TF-IDF text similarity + title fit + experience fit.

Every score is explainable: each match carries its matched and missing skills, the four component
scores and plain-language reasons.
"""
from __future__ import annotations

import math
import re
from collections import Counter
from dataclasses import dataclass, field
from typing import Dict, Iterable, List, Optional, Sequence

from ..data.skills import SKILLS, SOFT_WEIGHT

# Technical skill names must never be stemmed: "node.js" is not "node.j".
_PROTECTED = {name for name in SKILLS if " " not in name}
from .resume import Profile

# Component weights (sum to 1). Skills dominate because they are the clearest signal.
WEIGHTS = {"skills": 0.50, "text": 0.20, "title": 0.15, "experience": 0.15}
NICE_TO_HAVE_BONUS = 0.10  # full nice-to-have coverage lifts the skill score by up to 10%

_STOP = frozenset("""a an and are as at be but by for from has have i in is it its of on or our that the their this to
with we you your will can may not all any more most such than then them they these those was were who which what when where
about also into over per using use used within across etc experience work working team looking join role years year strong good
ability skills skill knowledge""".split())
_TOKEN = re.compile(r"[a-z][a-z0-9+#.]*[a-z0-9+#]|[a-z]")


def tokenize(text: str) -> List[str]:
    """Lowercase word tokens with a light stemmer, minus stop words."""
    out = []
    for tok in _TOKEN.findall(text.lower()):
        tok = tok.strip(".")
        if len(tok) < 2 or tok in _STOP:
            continue
        if tok in _PROTECTED or any(c in tok for c in ".+#"):
            out.append(tok)
            continue
        for suffix in ("ing", "ers", "er", "ed", "es", "s"):
            if tok.endswith(suffix) and len(tok) - len(suffix) >= 4:
                tok = tok[: -len(suffix)]
                break
        out.append(tok)
    return out


class TfIdf:
    """A small TF-IDF vector space (sparse dict vectors, cosine similarity)."""

    def __init__(self, documents: Iterable[str]):
        docs = [set(tokenize(d)) for d in documents]
        n = len(docs)
        df = Counter(t for d in docs for t in d)
        self.idf = {t: math.log((1 + n) / (1 + c)) + 1.0 for t, c in df.items()}
        self._default_idf = math.log(1 + n) + 1.0

    def vector(self, text: str) -> Dict[str, float]:
        counts = Counter(tokenize(text))
        vec = {t: (1 + math.log(c)) * self.idf.get(t, self._default_idf) for t, c in counts.items()}
        norm = math.sqrt(sum(v * v for v in vec.values())) or 1.0
        return {t: v / norm for t, v in vec.items()}

    @staticmethod
    def cosine(a: Dict[str, float], b: Dict[str, float]) -> float:
        if len(a) > len(b):
            a, b = b, a
        return sum(v * b.get(t, 0.0) for t, v in a.items())


@dataclass
class Filters:
    location: str = ""
    remote_only: bool = False
    types: Sequence[str] = ()
    levels: Sequence[str] = ()
    salary_min: Optional[int] = None
    family: str = ""

    def allows(self, job: dict) -> bool:
        if self.location and self.location.lower() not in job["location"].lower() and not (job["remote"] and "remote" in self.location.lower()):
            return False
        if self.remote_only and not job["remote"]:
            return False
        if self.types and job["type"] not in self.types:
            return False
        if self.levels and job["level"] not in self.levels:
            return False
        if self.salary_min and job["salary_max"] < self.salary_min:
            return False
        if self.family and job["family"] != self.family:
            return False
        return True


@dataclass
class Match:
    job: dict
    score: float  # 0-100
    components: Dict[str, float]
    matched: List[str]
    missing_required: List[str]
    matched_nice: List[str]
    reasons: List[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return {
            "job": self.job, "score": round(self.score, 1),
            "components": {k: round(v, 3) for k, v in self.components.items()},
            "matched_skills": self.matched, "missing_skills": self.missing_required,
            "matched_nice": self.matched_nice, "reasons": self.reasons,
        }


def experience_fit(years: float, job: dict) -> float:
    """1.0 inside the job's range; falls off faster when under-qualified than when over-qualified."""
    lo, hi = job["years_min"], job["years_max"]
    if lo <= years <= hi:
        return 1.0
    if years < lo:
        return max(0.0, 1.0 - 0.28 * (lo - years))
    return max(0.45, 1.0 - 0.07 * (years - hi))


class Matcher:
    def __init__(self, jobs: List[dict]):
        self.jobs = jobs
        n = len(jobs)
        demand = Counter(s for j in jobs for s in set(j["required"] + j["nice"]))
        self.demand = demand
        # Rarer skills say more about fit than ubiquitous ones; soft skills count for less.
        self.skill_weight = {
            s: (1.0 + math.log((1 + n) / (1 + demand.get(s, 0)))) * (SOFT_WEIGHT if SKILLS[s]["category"] == "soft" else 1.0)
            for s in SKILLS
        }
        self.tfidf = TfIdf(f"{j['title']} {j['description']}" for j in jobs)
        self._job_vectors = {j["id"]: self.tfidf.vector(f"{j['title']} {j['title']} {j['description']} {' '.join(j['required'])}") for j in jobs}

    # ------------------------------------------------------------ scoring parts
    def skill_score(self, have: set, job: dict):
        """Weighted share of required skills held, with a small bonus for nice-to-haves.

        The bonus multiplies the required coverage, so nice-to-have skills can polish a strong match
        but can never make up for missing requirements.
        """
        w = self.skill_weight
        req = job["required"]
        req_total = sum(w[s] for s in req) or 1.0
        nice_total = sum(w[s] for s in job["nice"])
        matched = [s for s in req if s in have]
        matched_nice = [s for s in job["nice"] if s in have]
        req_cov = sum(w[s] for s in matched) / req_total
        nice_cov = (sum(w[s] for s in matched_nice) / nice_total) if nice_total else 0.0
        score = min(1.0, req_cov * (1.0 + NICE_TO_HAVE_BONUS * nice_cov))
        return score, matched, [s for s in req if s not in have], matched_nice

    @staticmethod
    def title_score(profile: Profile, job: dict) -> float:
        job_tokens = set(tokenize(job["title"]))
        best = 0.0
        for title in profile.titles:
            tt = set(tokenize(title))
            if tt and job_tokens:
                best = max(best, len(tt & job_tokens) / len(tt | job_tokens))
        top = {f["family"]: f["score"] for f in profile.families}
        family_fit = top.get(job["family"], 0.0)
        return min(1.0, 0.55 * best + 0.6 * family_fit)

    # ------------------------------------------------------------ ranking
    def score_job(self, profile: Profile, resume_vec: Dict[str, float], job: dict) -> Match:
        have = set(profile.all_skill_names)
        skills, matched, missing, matched_nice = self.skill_score(have, job)
        text = min(1.0, TfIdf.cosine(resume_vec, self._job_vectors[job["id"]]) * 2.0)
        title = self.title_score(profile, job)
        exp = experience_fit(profile.years, job)
        comps = {"skills": skills, "text": text, "title": title, "experience": exp}
        score = 100.0 * sum(WEIGHTS[k] * v for k, v in comps.items())
        return Match(job=job, score=score, components=comps, matched=matched, missing_required=missing,
                     matched_nice=matched_nice, reasons=self._reasons(profile, job, matched, missing, matched_nice, comps))

    @staticmethod
    def _reasons(profile, job, matched, missing, matched_nice, comps) -> List[str]:
        reasons = [f"You have {len(matched)} of {len(job['required'])} required skills"
                   + (f" ({', '.join(matched[:4])}{'…' if len(matched) > 4 else ''})" if matched else "") + "."]
        lo, hi = job["years_min"], job["years_max"]
        if lo <= profile.years <= hi:
            reasons.append(f"Your {profile.years:g} years of experience fit the {lo}–{hi} year range.")
        elif profile.years < lo:
            reasons.append(f"This role asks for {lo}+ years; you have {profile.years:g}, so it is a stretch.")
        else:
            reasons.append(f"You have more experience ({profile.years:g} years) than the {lo}–{hi} years asked for.")
        if matched_nice:
            reasons.append(f"Bonus: you also have {', '.join(matched_nice[:3])}.")
        if missing:
            reasons.append(f"To close the gap, learn: {', '.join(missing[:3])}.")
        if comps["title"] >= 0.6:
            reasons.append("Your background lines up with this job title.")
        return reasons

    def rank(self, profile: Profile, resume_text: str, filters: Optional[Filters] = None, limit: int = 10) -> List[Match]:
        filters = filters or Filters()
        resume_vec = self.tfidf.vector(resume_text)
        matches = [self.score_job(profile, resume_vec, j) for j in self.jobs if filters.allows(j)]
        matches.sort(key=lambda m: (-m.score, m.job["posted_days_ago"], m.job["id"]))
        return matches[:limit]


def baseline_rank(profile: Profile, jobs: List[dict], limit: int = 10) -> List[dict]:
    """The naive approach to beat: fraction of a job's required skills that appear in the resume."""
    have = set(profile.skill_names)
    scored = [(len([s for s in j["required"] if s in have]) / len(j["required"]), j) for j in jobs]
    scored.sort(key=lambda t: (-t[0], t[1]["id"]))
    return [j for _, j in scored[:limit]]
