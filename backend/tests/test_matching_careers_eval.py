import math

import pytest

from app.core.careers import build_roadmap, career_paths, gap_for_job, readiness, skill_demand
from app.core.evaluation import (dcg, evaluate, graded_relevance, ndcg_at_k, precision_at_k, reciprocal_rank)
from app.core.matching import Filters, Matcher, TfIdf, baseline_rank, experience_fit, tokenize
from app.core.resume import parse_resume
from app.data.jobs import JOBS, JOBS_BY_ID, build_jobs
from app.data.roles import ROLES, ROLES_BY_ID
from app.data.skills import SKILLS
from tests.helpers import SAMPLE_RESUME, TODAY

matcher = Matcher(JOBS)
profile = parse_resume(SAMPLE_RESUME, today=TODAY)


# ------------------------------------------------------------------ dataset

def test_job_dataset_is_valid_and_deterministic():
    assert len(JOBS) == len({j["id"] for j in JOBS}) >= 100
    for j in JOBS:
        assert set(j["required"] + j["nice"]) <= set(SKILLS), j["id"]
        assert j["salary_min"] <= j["salary_max"] and j["years_min"] < j["years_max"]
        assert not set(j["required"]) & set(j["nice"]), "a skill cannot be both required and nice-to-have"
        assert j["family"] == ROLES_BY_ID[j["role_id"]]["family"]
    assert build_jobs() == JOBS  # same seed, same data: evaluation numbers are reproducible


def test_every_role_is_reachable_or_a_top_of_ladder():
    targets = {n for r in ROLES for n in r["next"]}
    for r in ROLES:
        assert r["id"] in targets or r["level"] <= 2 or r["family"] in {"management", "marketing"}, r["id"]


# ------------------------------------------------------------------ text similarity

def test_tokenizer_drops_stop_words_and_stems_lightly():
    assert tokenize("We are looking for developers who build APIs") == ["develop", "build", "apis"]
    assert tokenize("the quick developer") == ["quick", "develop"]
    assert tokenize("Building dashboards") == tokenize("build dashboard") == ["build", "dashboard"]
    assert tokenize("C++, node.js and C#") == ["c++", "node.js", "c#"]
    assert tokenize("") == []
    # Technical terms are never stemmed.
    assert tokenize("node.js css aws redis kubernetes express") == ["node.js", "css", "aws", "redis", "kubernetes", "express"]


def test_tfidf_cosine_properties():
    t = TfIdf(["python data pipelines", "react frontend components", "python machine learning"])
    a = t.vector("python data pipelines")
    assert TfIdf.cosine(a, a) == pytest.approx(1.0)
    assert TfIdf.cosine(t.vector("kubernetes terraform"), t.vector("react components")) == 0.0
    assert 0 < TfIdf.cosine(t.vector("python"), t.vector("python data pipelines")) < 1


def test_rarer_terms_weigh_more():
    t = TfIdf(["python python python", "python sql", "python spark", "rarity"])
    assert t.idf["rarity"] > t.idf["python"]


# ------------------------------------------------------------------ scoring parts

def test_experience_fit_is_harsher_on_under_than_over_qualification():
    job = {"years_min": 3, "years_max": 6}
    assert experience_fit(4, job) == 1.0
    under, over = experience_fit(1, job), experience_fit(8, job)
    assert 0 <= under < over < 1.0
    assert experience_fit(30, job) >= 0.45  # never fully disqualified for being senior


def test_nice_to_haves_cannot_make_up_for_missing_required_skills():
    job = {"required": ["python", "sql", "docker", "aws"], "nice": ["redis", "kubernetes"]}
    all_required, _, _, _ = matcher.skill_score({"python", "sql", "docker", "aws"}, job)
    missing_one_all_nice, _, _, _ = matcher.skill_score({"python", "sql", "docker", "redis", "kubernetes"}, job)
    assert all_required == pytest.approx(1.0)
    assert missing_one_all_nice < 0.9


def test_skill_weights_make_rare_skills_count_more_and_soft_skills_less():
    w = matcher.skill_weight
    assert w["communication"] < w["python"]
    rare = min((s for s in SKILLS if matcher.demand.get(s, 0) > 0 and SKILLS[s]["category"] != "soft"), key=lambda s: matcher.demand[s])
    common = max((s for s in SKILLS if SKILLS[s]["category"] != "soft"), key=lambda s: matcher.demand.get(s, 0))
    assert w[rare] > w[common]


# ------------------------------------------------------------------ ranking

def test_ranking_is_sorted_bounded_and_deterministic():
    first = matcher.rank(profile, SAMPLE_RESUME, limit=20)
    again = matcher.rank(profile, SAMPLE_RESUME, limit=20)
    scores = [m.score for m in first]
    assert scores == sorted(scores, reverse=True)
    assert all(0 <= s <= 100 for s in scores)
    assert [m.job["id"] for m in first] == [m.job["id"] for m in again]


def test_backend_resume_gets_backend_jobs_first():
    top = matcher.rank(profile, SAMPLE_RESUME, limit=5)
    assert sum(1 for m in top if m.job["family"] in {"backend", "fullstack"}) >= 4
    assert top[0].job["family"] == "backend"


def test_matches_explain_themselves_consistently():
    for m in matcher.rank(profile, SAMPLE_RESUME, limit=10):
        required = set(m.job["required"])
        assert set(m.matched) | set(m.missing_required) == required
        assert not set(m.matched) & set(m.missing_required)
        assert set(m.matched) <= set(profile.all_skill_names)
        assert m.reasons and set(m.components) == {"skills", "text", "title", "experience"}


def test_an_unrelated_resume_scores_the_backend_job_low():
    chef = parse_resume("Head chef with ten years running kitchens. EXPERIENCE\nChef, Bistro   Jan 2015 – Present\n"
                        "Menu planning, food costing, kitchen management, team leadership and mentoring junior cooks.", today=TODAY)
    be_job = next(j for j in JOBS if j["role_id"] == "be-mid")
    mine = matcher.score_job(profile, matcher.tfidf.vector(SAMPLE_RESUME), be_job).score
    theirs = matcher.score_job(chef, matcher.tfidf.vector("chef kitchens menu"), be_job).score
    assert mine > theirs + 30


@pytest.mark.parametrize("filters,check", [
    (Filters(remote_only=True), lambda j: j["remote"]),
    (Filters(location="berlin"), lambda j: "berlin" in j["location"].lower()),
    (Filters(types=["contract"]), lambda j: j["type"] == "contract"),
    (Filters(levels=["senior", "lead"]), lambda j: j["level"] in {"senior", "lead"}),
    (Filters(salary_min=100_000), lambda j: j["salary_max"] >= 100_000),
    (Filters(family="devops"), lambda j: j["family"] == "devops"),
])
def test_filters_are_hard_constraints(filters, check):
    matches = matcher.rank(profile, SAMPLE_RESUME, filters, limit=50)
    assert matches, "the filter should leave some jobs"
    assert all(check(m.job) for m in matches)


def test_filters_that_match_nothing_return_an_empty_list():
    assert matcher.rank(profile, SAMPLE_RESUME, Filters(location="atlantis"), limit=10) == []


def test_baseline_ranks_by_required_skill_coverage():
    ranked = baseline_rank(profile, JOBS, 10)
    have = set(profile.skill_names)
    cov = [len([s for s in j["required"] if s in have]) / len(j["required"]) for j in ranked]
    assert cov == sorted(cov, reverse=True)


# ------------------------------------------------------------------ careers

def test_readiness_is_bounded_and_monotonic():
    role = ROLES_BY_ID["fe-mid"]
    assert readiness(set(), role) == 0.0
    assert readiness(set(role["core"]), role) == pytest.approx(0.8)
    assert readiness(set(role["core"]) | set(role["nice"]), role) == pytest.approx(1.0)
    assert readiness({role["core"][0]}, role) < readiness(set(role["core"][:3]), role)


def test_roadmap_puts_prerequisites_before_the_skills_that_need_them():
    for role in ROLES:
        steps = build_roadmap(role["core"], set())
        order = {s["skill"]: i for i, s in enumerate(steps)}
        assert len(order) == len(steps), "no duplicates"
        for s in steps:
            for pre in SKILLS[s["skill"]]["requires"]:
                assert order[pre] < order[s["skill"]], f"{pre} must come before {s['skill']} ({role['id']})"


def test_roadmap_skips_skills_you_have_and_pulls_in_missing_prerequisites():
    steps = build_roadmap(["react"], {"html"})
    skills = [s["skill"] for s in steps]
    assert skills[-1] == "react" and "html" not in skills
    assert {"javascript", "css"} <= set(skills)
    assert {s["skill"]: s["is_prerequisite"] for s in steps}["javascript"] is True
    assert build_roadmap([], set()) == []


def test_career_paths_for_a_junior_frontend_profile():
    p = parse_resume("Junior Frontend Developer. EXPERIENCE\nIntern   Jun 2025 – Dec 2025\nBuilt pages with HTML, CSS, JavaScript, React and Git.", today=TODAY)
    paths = career_paths(p)
    assert paths["fit_now"][0]["id"] == "fe-junior" and paths["fit_now"][0]["readiness"] >= 0.8  # all core skills held
    assert [r["id"] for r in paths["fit_now"]] == ["fe-junior"]  # a mid-level role at ~46% readiness is not "fits now"
    next_ids = [r["id"] for r in paths["next_steps"]]
    assert next_ids[0] == "fe-mid"  # the nearest step comes first
    assert "fs-mid" in next_ids  # a second hop: fe-mid leads to full-stack
    assert not set(next_ids) & {r["id"] for r in paths["fit_now"]}
    nxt = paths["next_steps"][0]
    assert nxt["missing_core"] and nxt["roadmap"] and nxt["readiness"] < 0.6


def test_next_steps_never_go_backwards_and_follow_the_career_graph():
    paths = career_paths(profile)  # an 8-year backend developer
    fit_levels = [ROLES_BY_ID[r["id"]]["level"] for r in paths["fit_now"]]
    assert paths["fit_now"][0]["id"] == "be-mid"
    for r in paths["next_steps"]:
        assert ROLES_BY_ID[r["id"]]["level"] >= min(fit_levels), f"{r['id']} is a step backwards"
    ids = [r["id"] for r in paths["next_steps"]]
    assert "be-senior" in ids
    assert not any(i.endswith("-junior") for i in ids)


def test_fit_now_requires_real_readiness():
    p = parse_resume("Cook. EXPERIENCE\nCook, Bistro   Jan 2020 – Present\nPrepared meals, managed inventory and trained new kitchen staff every day for years.", today=TODAY)
    assert career_paths(p)["fit_now"] == []


def test_gap_for_job_partitions_required_skills():
    job = JOBS_BY_ID[next(j["id"] for j in JOBS if j["role_id"] == "devops-mid")]
    gap = gap_for_job(job, {"linux", "git"})
    assert set(gap["have"]) | set(gap["missing_required"]) == set(job["required"])
    assert not set(gap["have"]) & set(gap["missing_required"])
    assert {s["skill"] for s in gap["roadmap"]} >= set(gap["missing_required"])


def test_skill_demand_is_sorted():
    counts = [d["jobs"] for d in skill_demand(20)]
    assert counts == sorted(counts, reverse=True) and counts[0] > 0


# ------------------------------------------------------------------ evaluation metrics and the claim itself

def test_ranking_metrics_match_hand_computed_values():
    assert precision_at_k([2, 0, 1, 2, 2], 5) == pytest.approx(0.6)
    assert precision_at_k([0, 0], 5) == 0.0
    assert reciprocal_rank([0, 1, 2]) == pytest.approx(1 / 3)
    assert reciprocal_rank([1, 1]) == 0.0
    assert dcg([2, 0, 1], 3) == pytest.approx(3 + 1 / math.log2(4))
    assert ndcg_at_k([2, 0, 1], [2, 1, 0], 3) == pytest.approx((3 + 0.5) / (3 + 1 / math.log2(3)))
    assert ndcg_at_k([2, 1, 0], [2, 1, 0], 3) == pytest.approx(1.0)
    assert ndcg_at_k([0, 0], [0, 0], 2) == 0.0


def test_graded_relevance():
    job = {"family": "backend", "level_num": 3}
    assert graded_relevance(job, "backend", 3, []) == 2
    assert graded_relevance(job, "backend", 5, []) == 1
    assert graded_relevance(job, "frontend", 3, ["backend"]) == 1
    assert graded_relevance(job, "frontend", 3, []) == 0


def test_matcher_beats_the_baseline_on_the_synthetic_benchmark():
    """A regression guard: if a change makes ranking worse than naive keyword overlap, this fails."""
    r = evaluate()
    assert r["personas"] >= 15
    for metric in ("precision@5", "mrr", "ndcg@10"):
        assert r["matcher"][metric] >= r["baseline"][metric], metric
    assert r["matcher"]["ndcg@10"] > r["baseline"]["ndcg@10"] + 0.03
    assert evaluate() == r  # fully deterministic
