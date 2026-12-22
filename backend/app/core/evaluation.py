"""Ranking-quality metrics and a comparison of the matcher against the naive baseline."""
from __future__ import annotations

import math
from typing import Callable, Dict, List, Sequence

from ..data.jobs import JOBS
from ..data.personas import EVAL_TODAY, PERSONAS
from .matching import Matcher, baseline_rank
from .resume import parse_resume


def graded_relevance(job: dict, family: str, level: int, also_ok: Sequence[str]) -> int:
    """2 = right family and about the right level, 1 = right family (or a close one), 0 = not relevant."""
    if job["family"] == family:
        return 2 if abs(job["level_num"] - level) <= 1 else 1
    if job["family"] in also_ok:
        return 1
    return 0


def precision_at_k(grades: Sequence[int], k: int) -> float:
    top = list(grades)[:k]
    return sum(1 for g in top if g >= 2) / k if top else 0.0


def reciprocal_rank(grades: Sequence[int]) -> float:
    for i, g in enumerate(grades, start=1):
        if g >= 2:
            return 1.0 / i
    return 0.0


def dcg(grades: Sequence[int], k: int) -> float:
    return sum((2 ** g - 1) / math.log2(i + 2) for i, g in enumerate(list(grades)[:k]))


def ndcg_at_k(grades: Sequence[int], ideal: Sequence[int], k: int) -> float:
    best = dcg(sorted(ideal, reverse=True), k)
    return dcg(grades, k) / best if best else 0.0


def _score(rank_fn: Callable[[object, str], List[dict]], families_all: Dict) -> Dict[str, float]:
    p5, rr, nd = [], [], []
    for pid, family, level, also_ok, text in PERSONAS:
        profile = parse_resume(text, today=EVAL_TODAY)
        ranked = rank_fn(profile, text)
        grades = [graded_relevance(j, family, level, also_ok) for j in ranked]
        ideal = [graded_relevance(j, family, level, also_ok) for j in JOBS]
        p5.append(precision_at_k(grades, 5))
        rr.append(reciprocal_rank(grades))
        nd.append(ndcg_at_k(grades, ideal, 10))
    n = len(PERSONAS)
    return {"precision@5": sum(p5) / n, "mrr": sum(rr) / n, "ndcg@10": sum(nd) / n}


def evaluate() -> dict:
    """Compare the full matcher with the keyword-overlap baseline on the synthetic personas."""
    matcher = Matcher(JOBS)
    baseline = _score(lambda profile, text: baseline_rank(profile, JOBS, 10), {})
    full = _score(lambda profile, text: [m.job for m in matcher.rank(profile, text, limit=10)], {})
    per_persona = []
    for pid, family, level, also_ok, text in PERSONAS:
        profile = parse_resume(text, today=EVAL_TODAY)
        ideal = [graded_relevance(j, family, level, also_ok) for j in JOBS]
        row = {"persona": pid, "family": family}
        for name, ranked in (("baseline", baseline_rank(profile, JOBS, 10)), ("matcher", [m.job for m in matcher.rank(profile, text, limit=10)])):
            grades = [graded_relevance(j, family, level, also_ok) for j in ranked]
            row[name] = {"precision@5": round(precision_at_k(grades, 5), 3), "ndcg@10": round(ndcg_at_k(grades, ideal, 10), 3)}
        per_persona.append(row)
    return {"personas": len(PERSONAS), "jobs": len(JOBS), "baseline": baseline, "matcher": full, "per_persona": per_persona}
