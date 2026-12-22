"""Synthetic job postings, generated deterministically from the role templates.

Every company and posting is fictional. Generation uses a fixed seed, so the dataset is
identical on every run and the evaluation numbers are reproducible.
"""
from __future__ import annotations

import random
from typing import List

from .roles import LEVELS, ROLES

COMPANIES = [
    "Northwind Systems", "Lumen Studio", "Orbital Labs", "Brightpath", "Quanta Retail", "Helix Health",
    "Cobalt Finance", "Meridian Logistics", "Pioneer Learning", "Aurora Media", "Verdant Energy",
    "Skybridge Travel", "Tessera Analytics", "Fernhill Foods", "Granite Insurance", "Lighthouse Games",
]
LOCATIONS = [
    ("Berlin, Germany", False), ("Pune, India", False), ("Austin, USA", False), ("Lisbon, Portugal", False),
    ("Toronto, Canada", False), ("London, UK", False), ("Bengaluru, India", False), ("Remote", True),
    ("New York, USA", False), ("Remote", True), ("Amsterdam, Netherlands", False), ("Indore, India", False),
]
SALARY_BASE = {2: 40_000, 3: 62_000, 4: 95_000, 5: 125_000}
FAMILY_FACTOR = {
    "frontend": 1.0, "backend": 1.05, "fullstack": 1.05, "mobile": 1.0, "devops": 1.15, "data-analytics": 0.95,
    "data-science": 1.15, "ml-engineering": 1.25, "design": 0.95, "product": 1.15, "marketing": 0.9,
    "qa": 0.9, "security": 1.2, "management": 1.3,
}

# Each family has a few responsibility sentences so descriptions read like real postings.
RESPONSIBILITIES = {
    "frontend": ["Turn designs into fast, accessible, responsive interfaces.", "Review pull requests and keep the component library tidy.", "Work with designers and backend engineers to ship features every sprint."],
    "backend": ["Design, build and maintain the services behind our product.", "Model data, write queries and keep response times low.", "Take part in on-call rotations and incident reviews."],
    "fullstack": ["Deliver features across the browser, the API and the database.", "Own small projects from idea to deployment.", "Write tests and documentation alongside the code."],
    "mobile": ["Build and ship features for our iOS and Android apps.", "Profile app performance and fix crashes reported by users.", "Collaborate with designers on native-feeling interactions."],
    "devops": ["Automate builds, deployments and infrastructure changes.", "Improve monitoring, alerting and recovery times.", "Reduce cloud costs and harden our environments."],
    "data-analytics": ["Turn business questions into queries, dashboards and clear recommendations.", "Define metrics and keep reporting accurate and trusted.", "Present findings to non-technical stakeholders."],
    "data-science": ["Explore data, build predictive models and measure their impact.", "Design experiments and explain results to product teams.", "Hand models to engineers and monitor them in production."],
    "ml-engineering": ["Productionise models and build the pipelines that train and serve them.", "Optimise inference latency and cost.", "Work with data scientists to make research reproducible."],
    "design": ["Run research, sketch flows and iterate on prototypes with users.", "Maintain our design system and hand off clean specs.", "Facilitate critique and align designs with product goals."],
    "product": ["Talk to customers, define the problem and write clear requirements.", "Prioritise the roadmap with engineering and design.", "Track launch metrics and decide what to build next."],
    "marketing": ["Plan, run and measure campaigns across search, email and social.", "Write and edit content that supports the funnel.", "Report on spend, conversion and return to leadership."],
    "qa": ["Plan test coverage and find defects before customers do.", "Build and maintain automated suites that run in CI.", "Work with developers to reproduce and prevent regressions."],
    "security": ["Assess applications and infrastructure for vulnerabilities.", "Triage alerts, run investigations and write post-incident reports.", "Help teams build secure defaults into their work."],
    "management": ["Hire, coach and grow a team of engineers.", "Plan delivery with product and design and remove blockers.", "Report progress and risks to senior leadership."],
}


def build_jobs(postings_per_role: int = 3, seed: int = 42) -> List[dict]:
    rng = random.Random(seed)
    jobs: List[dict] = []
    for role in ROLES:
        for _ in range(postings_per_role):
            company = rng.choice(COMPANIES)
            location, remote_ok = rng.choice(LOCATIONS)
            core, nice = list(role["core"]), list(role["nice"])
            required = list(core)
            if len(required) > 5 and rng.random() < 0.5:  # not every posting asks for every core skill
                required.remove(rng.choice(required[2:]))
            optional = list(nice)
            if optional and rng.random() < 0.4:  # sometimes a nice-to-have becomes a requirement
                promoted = rng.choice(optional)
                optional.remove(promoted)
                required.append(promoted)
            years_min = max(0, role["years"][0] + rng.choice([-1, 0, 0, 1]))
            years_max = max(years_min + 1, role["years"][1] + rng.choice([0, 1]))
            base = SALARY_BASE[min(role["level"], 5)] * FAMILY_FACTOR[role["family"]] * rng.uniform(0.9, 1.15)
            salary_min = int(round(base / 1000.0)) * 1000
            salary_max = int(round(base * rng.uniform(1.25, 1.45) / 1000.0)) * 1000
            responsibilities = " ".join(rng.sample(RESPONSIBILITIES[role["family"]], 2))
            description = (
                f"{company} is looking for a {role['title']} to join our team. {role['blurb']} {responsibilities} "
                f"You will work with {', '.join(required[:4])}"
                f"{' and ' + required[4] if len(required) > 4 else ''}. "
                f"We ask for {years_min} to {years_max} years of relevant experience."
                f"{' Experience with ' + ', '.join(optional[:3]) + ' is a plus.' if optional else ''}"
            )
            jobs.append({
                "id": f"job-{len(jobs) + 1:03d}",
                "title": role["title"], "company": company, "location": location, "remote": remote_ok or rng.random() < 0.3,
                "type": "full-time" if rng.random() < 0.85 else rng.choice(["contract", "part-time"]),
                "salary_min": salary_min, "salary_max": salary_max, "currency": "USD",
                "level": LEVELS[role["level"]], "level_num": role["level"], "family": role["family"], "role_id": role["id"],
                "years_min": years_min, "years_max": years_max, "required": required, "nice": optional,
                "description": description, "posted_days_ago": rng.randint(0, 30),
            })
    return jobs


JOBS: List[dict] = build_jobs()
JOBS_BY_ID = {j["id"]: j for j in JOBS}
