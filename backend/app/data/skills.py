"""Skills taxonomy: canonical name -> category, spoken aliases and prerequisite skills.

Aliases are matched as whole terms (so "react" never matches inside "reaction").
Ambiguous aliases such as "go" and "r" are only matched with other skills nearby;
see AMBIGUOUS and app/core/skills.py.
"""
from __future__ import annotations

from typing import Dict, List

# category -> list of (name, aliases, prerequisites)
_RAW = {
    "language": [
        ("python", ["python3", "py"], []),
        ("javascript", ["js", "es6", "ecmascript", "vanilla js"], []),
        ("typescript", ["ts"], ["javascript"]),
        ("java", [], []),
        ("c++", ["cpp"], []),
        ("c#", ["csharp", "c sharp"], []),
        ("go", ["golang"], []),
        ("rust", [], []),
        ("sql", ["structured query language"], []),
        ("r", ["r language", "r programming"], []),
        ("kotlin", [], []),
        ("swift", [], []),
        ("php", [], []),
        ("ruby", [], []),
        ("bash", ["shell scripting", "shell script", "shell"], []),
        ("dart", [], []),
    ],
    "frontend": [
        ("html", ["html5"], []),
        ("css", ["css3", "scss", "sass"], []),
        ("react", ["reactjs", "react.js", "react js"], ["javascript", "html", "css"]),
        ("angular", ["angularjs", "angular.js"], ["typescript"]),
        ("vue", ["vuejs", "vue.js"], ["javascript"]),
        ("next.js", ["nextjs", "next js"], ["react"]),
        ("redux", ["redux toolkit"], ["react"]),
        ("tailwind css", ["tailwind", "tailwindcss"], ["css"]),
        ("webpack", ["vite", "bundlers"], ["javascript"]),
        ("accessibility", ["a11y", "wcag"], ["html"]),
        ("responsive design", ["mobile-first", "responsive web design"], ["css"]),
    ],
    "backend": [
        ("node.js", ["node", "nodejs", "node js"], ["javascript"]),
        ("express", ["express.js", "expressjs"], ["node.js"]),
        ("django", [], ["python"]),
        ("flask", [], ["python"]),
        ("fastapi", ["fast api"], ["python"]),
        ("spring boot", ["spring", "springboot"], ["java"]),
        ("graphql", [], []),
        ("rest apis", ["rest api", "restful", "restful apis", "rest", "api design", "web apis"], []),
        ("microservices", ["micro-services", "service-oriented architecture"], ["rest apis"]),
        ("authentication", ["jwt", "oauth", "oauth2", "authn"], []),
        (".net", ["dotnet", "asp.net", ".net core"], ["c#"]),
    ],
    "mobile": [
        ("android", ["android development", "android sdk"], ["kotlin"]),
        ("ios", ["ios development", "uikit", "swiftui"], ["swift"]),
        ("flutter", [], ["dart"]),
        ("react native", ["react-native"], ["react"]),
    ],
    "database": [
        ("mongodb", ["mongo", "mongoose"], []),
        ("postgresql", ["postgres", "psql"], ["sql"]),
        ("mysql", ["mariadb"], ["sql"]),
        ("redis", [], []),
        ("elasticsearch", ["elastic search", "opensearch"], []),
        ("firebase", ["firestore"], []),
        ("data modeling", ["database design", "schema design", "data modelling"], ["sql"]),
    ],
    "cloud_devops": [
        ("aws", ["amazon web services", "ec2", "s3", "lambda"], []),
        ("azure", ["microsoft azure"], []),
        ("gcp", ["google cloud", "google cloud platform"], []),
        ("docker", ["containers", "containerization", "dockerfile"], ["linux"]),
        ("kubernetes", ["k8s"], ["docker"]),
        ("terraform", ["infrastructure as code", "iac"], ["aws"]),
        ("ci/cd", ["cicd", "ci cd", "continuous integration", "continuous delivery", "continuous deployment"], ["git"]),
        ("github actions", ["gitlab ci", "jenkins", "circleci"], ["ci/cd"]),
        ("linux", ["unix", "ubuntu"], []),
        ("git", ["github", "gitlab", "version control", "bitbucket"], []),
        ("monitoring", ["prometheus", "grafana", "observability", "datadog"], []),
        ("ansible", ["configuration management", "puppet", "chef"], ["linux"]),
    ],
    "data": [
        ("pandas", [], ["python"]),
        ("numpy", [], ["python"]),
        ("statistics", ["statistical analysis", "hypothesis testing", "probability"], []),
        ("data visualization", ["data viz", "matplotlib", "seaborn", "plotly", "dashboards", "dashboarding"], []),
        ("excel", ["microsoft excel", "spreadsheets", "google sheets", "vlookup", "pivot tables"], []),
        ("tableau", [], ["data visualization"]),
        ("power bi", ["powerbi"], ["data visualization"]),
        ("etl", ["data pipelines", "data pipeline", "elt", "data engineering"], ["sql"]),
        ("spark", ["pyspark", "apache spark"], ["python", "sql"]),
        ("airflow", ["apache airflow", "dbt"], ["python", "etl"]),
        ("a/b testing", ["ab testing", "experimentation", "split testing"], ["statistics"]),
        ("data analysis", ["exploratory data analysis", "eda", "analytics", "data analytics"], ["sql", "excel"]),
    ],
    "ml": [
        ("machine learning", ["ml", "predictive modeling", "predictive modelling", "supervised learning"], ["python", "statistics"]),
        ("scikit-learn", ["sklearn", "scikit learn"], ["machine learning", "pandas"]),
        ("deep learning", ["neural networks", "dl", "cnn", "rnn", "transformers"], ["machine learning"]),
        ("tensorflow", ["keras"], ["deep learning"]),
        ("pytorch", ["torch"], ["deep learning"]),
        ("nlp", ["natural language processing", "text mining", "language models", "llm", "llms"], ["machine learning"]),
        ("computer vision", ["opencv", "image processing", "object detection"], ["deep learning"]),
        ("mlops", ["model deployment", "model serving", "mlflow", "kubeflow"], ["machine learning", "docker"]),
    ],
    "testing": [
        ("unit testing", ["unit tests", "tdd", "test-driven development", "junit", "jest", "pytest", "mocha"], []),
        ("test automation", ["automated testing", "automation testing", "e2e testing", "end-to-end testing", "cypress"], ["unit testing"]),
        ("selenium", ["webdriver"], ["test automation"]),
        ("playwright", [], ["test automation"]),
        ("manual testing", ["test cases", "test plans", "exploratory testing", "regression testing"], []),
        ("performance testing", ["load testing", "jmeter", "k6", "locust"], []),
    ],
    "design": [
        ("figma", ["sketch", "adobe xd"], []),
        ("ux research", ["user research", "usability testing", "user interviews", "user testing"], []),
        ("wireframing", ["wireframes", "low-fidelity mockups"], []),
        ("prototyping", ["interactive prototypes", "prototypes"], ["wireframing"]),
        ("design systems", ["design system", "component library", "style guides"], ["figma"]),
        ("visual design", ["ui design", "graphic design", "typography", "brand design"], []),
        ("interaction design", ["ux design", "user experience", "user flows", "information architecture"], []),
    ],
    "product_business": [
        ("product management", ["product manager", "product ownership", "product strategy"], []),
        ("roadmapping", ["product roadmap", "roadmap planning", "prioritization"], []),
        ("agile", ["kanban", "sprint planning", "agile methodologies"], []),
        ("scrum", ["scrum master", "scrum ceremonies"], ["agile"]),
        ("jira", ["confluence", "trello", "asana"], []),
        ("stakeholder management", ["stakeholder communication", "cross-functional collaboration", "cross-functional teams"], []),
        ("requirements gathering", ["user stories", "business requirements", "requirements analysis", "prd"], []),
        ("project management", ["project planning", "program management", "pmp"], []),
        ("budgeting", ["financial modeling", "forecasting", "p&l"], []),
    ],
    "marketing": [
        ("seo", ["search engine optimization", "keyword research"], []),
        ("content marketing", ["content strategy", "blogging", "content creation", "editorial calendar"], []),
        ("google analytics", ["ga4", "web analytics", "google tag manager"], []),
        ("email marketing", ["mailchimp", "newsletters", "email campaigns", "hubspot"], []),
        ("social media marketing", ["social media", "community management", "instagram", "linkedin marketing"], []),
        ("copywriting", ["copy editing", "ad copy"], []),
        ("paid advertising", ["google ads", "sem", "ppc", "facebook ads", "performance marketing"], []),
        ("brand strategy", ["brand management", "positioning", "market research"], []),
    ],
    "security": [
        ("cybersecurity", ["information security", "infosec", "security operations", "soc"], []),
        ("penetration testing", ["pentesting", "pen testing", "ethical hacking", "red team"], ["cybersecurity"]),
        ("owasp", ["owasp top 10", "web security", "application security", "appsec"], ["cybersecurity"]),
        ("network security", ["firewalls", "intrusion detection", "vpn", "tcp/ip", "networking"], []),
        ("incident response", ["threat hunting", "siem", "splunk", "forensics"], ["cybersecurity"]),
        ("cryptography", ["encryption", "tls", "pki"], []),
    ],
    "soft": [
        ("communication", ["written communication", "presentation skills", "public speaking", "presentations"], []),
        ("leadership", ["team leadership", "people management", "team lead", "managed a team", "led a team"], []),
        ("mentoring", ["coaching", "mentorship", "mentored"], []),
        ("problem solving", ["analytical thinking", "critical thinking", "troubleshooting"], []),
        ("collaboration", ["teamwork", "pair programming", "code review", "code reviews"], []),
    ],
}

SKILLS: Dict[str, dict] = {}
for _category, _entries in _RAW.items():
    for _name, _aliases, _requires in _entries:
        SKILLS[_name] = {"category": _category, "aliases": _aliases, "requires": _requires}

# Having the key skill strongly suggests these others (a React developer knows JavaScript).
# Used to avoid penalising resumes that name the framework but not the language underneath.
IMPLIES: Dict[str, List[str]] = {
    "fastapi": ["python", "rest apis"], "flask": ["python", "rest apis"], "django": ["python", "rest apis"],
    "pandas": ["python"], "numpy": ["python"], "scikit-learn": ["python", "machine learning"],
    "pytorch": ["python", "deep learning", "machine learning"], "tensorflow": ["python", "deep learning", "machine learning"],
    "deep learning": ["machine learning"], "nlp": ["machine learning"], "computer vision": ["machine learning"],
    "react": ["javascript", "html", "css"], "next.js": ["react", "javascript", "html", "css"], "redux": ["react", "javascript"],
    "angular": ["typescript", "javascript", "html", "css"], "vue": ["javascript", "html", "css"],
    "typescript": ["javascript"], "node.js": ["javascript"], "express": ["node.js", "javascript", "rest apis"],
    "react native": ["react", "javascript"], "tailwind css": ["css", "html"],
    "postgresql": ["sql"], "mysql": ["sql"], "spring boot": ["java", "rest apis"], ".net": ["c#"],
    "flutter": ["dart"], "kubernetes": ["docker"], "github actions": ["ci/cd", "git"], "tableau": ["data visualization"],
    "power bi": ["data visualization"], "playwright": ["test automation"], "selenium": ["test automation"],
    "penetration testing": ["cybersecurity"], "owasp": ["cybersecurity"], "incident response": ["cybersecurity"],
}

# Single-letter or very common words: only counted when the same line also names other known skills.
AMBIGUOUS: List[str] = ["go", "r", "swift", "shell", "rest", "node", "spring", "ml", "dl", "py", "ts",
                        "social media", "prototypes", "analytics", "positioning", "containers"]

# Soft skills count for less in matching: nearly everyone lists them.
SOFT_WEIGHT = 0.35

CATEGORY_LABELS = {
    "language": "Languages", "frontend": "Frontend", "backend": "Backend", "mobile": "Mobile", "database": "Databases",
    "cloud_devops": "Cloud & DevOps", "data": "Data & analytics", "ml": "Machine learning", "testing": "Testing & QA",
    "design": "Design", "product_business": "Product & business", "marketing": "Marketing", "security": "Security",
    "soft": "Professional skills",
}

for _k, _v in IMPLIES.items():
    assert _k in SKILLS and all(x in SKILLS for x in _v), f"bad IMPLIES entry: {_k}"

# Every prerequisite must itself be a known skill.
_unknown = {r for s in SKILLS.values() for r in s["requires"]} - set(SKILLS)
assert not _unknown, f"unknown prerequisite skills: {_unknown}"
