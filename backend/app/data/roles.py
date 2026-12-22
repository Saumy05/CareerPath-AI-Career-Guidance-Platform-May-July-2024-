"""Career role graph: each role lists core skills, nice-to-have skills, typical experience and the roles it leads to."""
from __future__ import annotations

from typing import Dict, List

LEVELS = {1: "intern", 2: "junior", 3: "mid", 4: "senior", 5: "lead"}


def _r(rid, title, family, level, years, core, nice, nxt, blurb):
    return {"id": rid, "title": title, "family": family, "level": level, "years": years,
            "core": core, "nice": nice, "next": nxt, "blurb": blurb}


FAMILIES = {
    "frontend": "Frontend engineering", "backend": "Backend engineering", "fullstack": "Full-stack engineering",
    "mobile": "Mobile development", "devops": "DevOps & cloud", "data-analytics": "Data analytics",
    "data-science": "Data science", "ml-engineering": "Machine learning engineering", "design": "Product design",
    "product": "Product management", "marketing": "Digital marketing", "qa": "Quality engineering",
    "security": "Security",
}

ROLES: List[dict] = [
    # ---- frontend
    _r("fe-junior", "Junior Frontend Developer", "frontend", 2, (0, 2), ["html", "css", "javascript", "react", "git"],
       ["responsive design", "typescript", "unit testing"], ["fe-mid"], "Build and fix UI features under guidance."),
    _r("fe-mid", "Frontend Developer", "frontend", 3, (2, 5), ["javascript", "typescript", "react", "css", "rest apis", "git", "unit testing"],
       ["redux", "next.js", "accessibility", "tailwind css", "webpack"], ["fe-senior", "fs-mid"], "Own UI features end to end."),
    _r("fe-senior", "Senior Frontend Engineer", "frontend", 4, (5, 12), ["javascript", "typescript", "react", "accessibility", "unit testing", "ci/cd", "mentoring"],
       ["next.js", "design systems", "performance testing", "graphql"], ["eng-manager"], "Set frontend architecture and standards."),
    # ---- backend
    _r("be-junior", "Junior Backend Developer", "backend", 2, (0, 2), ["python", "sql", "rest apis", "git", "postgresql"],
       ["docker", "unit testing", "flask"], ["be-mid"], "Implement API endpoints and database queries."),
    _r("be-mid", "Backend Developer", "backend", 3, (2, 5), ["node.js", "express", "rest apis", "mongodb", "sql", "git", "unit testing", "authentication"],
       ["docker", "redis", "aws", "ci/cd"], ["be-senior", "devops-mid", "fs-mid"], "Design and operate production APIs."),
    _r("be-senior", "Senior Backend Engineer", "backend", 4, (5, 12), ["rest apis", "microservices", "postgresql", "docker", "aws", "ci/cd", "data modeling", "mentoring"],
       ["kubernetes", "redis", "graphql", "monitoring"], ["eng-manager"], "Own system design for critical services."),
    # ---- full stack
    _r("fs-mid", "Full-Stack Developer", "fullstack", 3, (2, 5), ["javascript", "react", "node.js", "express", "mongodb", "rest apis", "git", "html", "css"],
       ["typescript", "docker", "aws", "unit testing", "tailwind css"], ["fs-senior"], "Ship features across the whole stack."),
    _r("fs-senior", "Senior Full-Stack Engineer", "fullstack", 4, (5, 12), ["javascript", "typescript", "react", "node.js", "postgresql", "docker", "aws", "ci/cd", "microservices", "mentoring"],
       ["next.js", "graphql", "kubernetes", "monitoring"], ["eng-manager"], "Lead delivery of full product areas."),
    # ---- mobile
    _r("mob-junior", "Junior Mobile Developer", "mobile", 2, (0, 2), ["flutter", "dart", "git", "rest apis", "firebase"],
       ["unit testing", "react native"], ["mob-mid"], "Build screens and features for a mobile app."),
    _r("mob-mid", "Mobile Developer", "mobile", 3, (2, 6), ["android", "kotlin", "rest apis", "git", "unit testing", "ci/cd"],
       ["flutter", "firebase", "ios", "swift"], ["fs-mid"], "Own mobile features, releases and performance."),
    # ---- devops
    _r("devops-junior", "Junior DevOps Engineer", "devops", 2, (0, 2), ["linux", "git", "bash", "docker", "ci/cd"],
       ["aws", "python", "monitoring"], ["devops-mid"], "Maintain pipelines and environments."),
    _r("devops-mid", "DevOps Engineer", "devops", 3, (2, 6), ["linux", "docker", "kubernetes", "aws", "terraform", "ci/cd", "monitoring", "bash", "git"],
       ["python", "ansible", "github actions", "azure"], ["devops-senior"], "Automate infrastructure and delivery."),
    _r("devops-senior", "Senior Site Reliability Engineer", "devops", 4, (5, 12), ["kubernetes", "terraform", "aws", "monitoring", "ci/cd", "linux", "incident response", "python", "mentoring"],
       ["gcp", "microservices", "performance testing"], ["eng-manager"], "Keep large systems reliable and fast."),
    # ---- data analytics
    _r("da-junior", "Junior Data Analyst", "data-analytics", 2, (0, 2), ["sql", "excel", "data visualization", "statistics", "communication"],
       ["python", "tableau", "power bi"], ["da-mid"], "Answer business questions with data."),
    _r("da-mid", "Data Analyst", "data-analytics", 3, (2, 5), ["sql", "python", "pandas", "data visualization", "tableau", "statistics", "data analysis", "stakeholder management"],
       ["power bi", "a/b testing", "excel", "etl"], ["ds-mid", "da-senior"], "Own analytics for a product or function."),
    _r("da-senior", "Senior Analytics Lead", "data-analytics", 4, (5, 12), ["sql", "python", "data modeling", "a/b testing", "data visualization", "stakeholder management", "leadership", "mentoring"],
       ["etl", "airflow", "spark"], ["eng-manager"], "Define metrics and lead analysts."),
    # ---- data science
    _r("ds-mid", "Data Scientist", "data-science", 3, (2, 6), ["python", "pandas", "numpy", "machine learning", "scikit-learn", "statistics", "sql", "data visualization"],
       ["deep learning", "nlp", "a/b testing", "spark"], ["ds-senior", "mle-mid"], "Build and evaluate predictive models."),
    _r("ds-senior", "Senior Data Scientist", "data-science", 4, (5, 12), ["python", "machine learning", "statistics", "deep learning", "sql", "a/b testing", "stakeholder management", "mentoring"],
       ["nlp", "mlops", "spark", "pytorch"], ["eng-manager"], "Lead modeling work from question to impact."),
    # ---- ml engineering
    _r("mle-mid", "Machine Learning Engineer", "ml-engineering", 3, (2, 6), ["python", "machine learning", "deep learning", "pytorch", "docker", "git", "sql", "mlops"],
       ["tensorflow", "kubernetes", "aws", "nlp", "computer vision"], ["mle-senior"], "Take models from notebook to production."),
    _r("mle-senior", "Senior ML Engineer", "ml-engineering", 4, (5, 12), ["python", "deep learning", "pytorch", "mlops", "kubernetes", "aws", "microservices", "ci/cd", "mentoring"],
       ["nlp", "computer vision", "spark", "terraform"], ["eng-manager"], "Own ML platform and serving infrastructure."),
    # ---- design
    _r("des-junior", "Junior UX/UI Designer", "design", 2, (0, 2), ["figma", "wireframing", "visual design", "prototyping", "communication"],
       ["ux research", "html", "css"], ["des-mid"], "Design screens and flows with guidance."),
    _r("des-mid", "Product Designer", "design", 3, (2, 6), ["figma", "ux research", "wireframing", "prototyping", "interaction design", "design systems", "stakeholder management"],
       ["accessibility", "visual design", "a/b testing"], ["des-senior", "pm-mid"], "Own design for a product area."),
    _r("des-senior", "Senior Product Designer", "design", 4, (5, 12), ["figma", "ux research", "design systems", "interaction design", "accessibility", "stakeholder management", "leadership", "mentoring"],
       ["a/b testing", "roadmapping"], ["eng-manager"], "Lead design direction and critique."),
    # ---- product
    _r("pm-junior", "Associate Product Manager", "product", 2, (0, 2), ["requirements gathering", "agile", "jira", "communication", "data analysis"],
       ["sql", "wireframing", "scrum"], ["pm-mid"], "Support a PM with specs, research and launches."),
    _r("pm-mid", "Product Manager", "product", 3, (3, 7), ["product management", "roadmapping", "stakeholder management", "requirements gathering", "agile", "data analysis", "a/b testing", "communication"],
       ["sql", "ux research", "project management"], ["pm-senior"], "Own a product's strategy and delivery."),
    _r("pm-senior", "Senior Product Manager", "product", 4, (6, 14), ["product management", "roadmapping", "stakeholder management", "a/b testing", "leadership", "mentoring", "budgeting", "communication"],
       ["data analysis", "ux research"], ["eng-manager"], "Lead a product line and its team."),
    # ---- marketing
    _r("mkt-junior", "Marketing Associate", "marketing", 2, (0, 2), ["social media marketing", "content marketing", "copywriting", "google analytics", "communication"],
       ["seo", "email marketing"], ["mkt-mid"], "Run campaigns and publish content."),
    _r("mkt-mid", "Digital Marketing Manager", "marketing", 3, (3, 7), ["seo", "content marketing", "google analytics", "email marketing", "paid advertising", "brand strategy", "budgeting", "data analysis"],
       ["a/b testing", "copywriting", "stakeholder management"], ["mkt-senior"], "Plan and measure multi-channel campaigns."),
    _r("mkt-senior", "Head of Growth Marketing", "marketing", 5, (7, 15), ["brand strategy", "paid advertising", "seo", "google analytics", "a/b testing", "budgeting", "leadership", "stakeholder management"],
       ["data analysis", "mentoring"], [], "Own acquisition strategy and the marketing team."),
    # ---- QA
    _r("qa-junior", "QA Tester", "qa", 2, (0, 2), ["manual testing", "jira", "git", "communication", "problem solving"],
       ["sql", "test automation"], ["qa-mid"], "Execute test plans and report defects."),
    _r("qa-mid", "QA Automation Engineer", "qa", 3, (2, 6), ["test automation", "playwright", "javascript", "unit testing", "ci/cd", "git", "rest apis"],
       ["selenium", "python", "performance testing", "docker"], ["qa-senior"], "Build and maintain automated test suites."),
    _r("qa-senior", "Senior Quality Engineer", "qa", 4, (5, 12), ["test automation", "ci/cd", "performance testing", "python", "unit testing", "microservices", "mentoring", "leadership"],
       ["playwright", "docker", "monitoring"], ["eng-manager"], "Define quality strategy across teams."),
    # ---- security
    _r("sec-junior", "Junior Security Analyst", "security", 2, (0, 2), ["cybersecurity", "network security", "linux", "incident response", "communication"],
       ["python", "owasp"], ["sec-mid"], "Monitor alerts and triage incidents."),
    _r("sec-mid", "Application Security Engineer", "security", 3, (2, 6), ["owasp", "penetration testing", "cybersecurity", "authentication", "cryptography", "python", "git", "rest apis"],
       ["bash", "docker", "aws"], ["sec-senior"], "Find and fix vulnerabilities in applications."),
    _r("sec-senior", "Senior Security Engineer", "security", 4, (5, 12), ["penetration testing", "incident response", "cryptography", "network security", "aws", "python", "leadership", "mentoring"],
       ["terraform", "kubernetes", "monitoring"], ["eng-manager"], "Lead security architecture and response."),
    # ---- management (cross-family destination)
    _r("eng-manager", "Engineering Manager", "management", 5, (7, 20), ["leadership", "mentoring", "stakeholder management", "agile", "project management", "communication", "roadmapping"],
       ["budgeting", "product management"], [], "Lead a team and its delivery."),
]

FAMILIES["management"] = "Management"

ROLES_BY_ID: Dict[str, dict] = {r["id"]: r for r in ROLES}

# Every referenced role and skill must exist (checked at import so data mistakes fail fast).
from .skills import SKILLS as _SKILLS  # noqa: E402

for _role in ROLES:
    for _n in _role["next"]:
        assert _n in ROLES_BY_ID, f"{_role['id']} -> unknown next role {_n}"
    for _s in _role["core"] + _role["nice"]:
        assert _s in _SKILLS, f"{_role['id']}: unknown skill {_s!r}"
    assert _role["family"] in FAMILIES, f"{_role['id']}: unknown family"
