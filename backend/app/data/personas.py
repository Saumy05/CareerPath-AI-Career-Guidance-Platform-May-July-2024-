"""Synthetic test resumes with a known target career family, used to evaluate the matcher.

These are NOT real people. Each is written in a different style (aliases, abbreviations, missing
sections) and labelled with the family it should match, so ranking quality can be measured.
"""
from __future__ import annotations

from datetime import date

EVAL_TODAY = date(2026, 1, 1)  # fixed so "Present" ranges, and therefore results, never drift

# (id, family, level_num, also_ok families, resume text)
PERSONAS = [
    ("fe_junior", "frontend", 2, ["fullstack"], """
Junior Frontend Developer
SUMMARY
Recent graduate building responsive websites.
EXPERIENCE
Frontend Intern, Brightside Web   Jun 2025 – Dec 2025
Built landing pages with HTML5, CSS3 and ReactJS. Used Git and GitHub daily. Styled with Tailwind.
SKILLS
HTML, CSS, JavaScript, React, Git, Tailwind
"""),
    ("fe_senior", "frontend", 4, ["fullstack"], """
Senior Frontend Engineer
SUMMARY
8 years building web apps used by millions.
EXPERIENCE
Senior Frontend Engineer, Skyline   Mar 2021 – Present
Led migration to TypeScript and React with Next.js. Improved accessibility (WCAG) and added Jest unit tests. Mentored four developers. Set up CI/CD with GitHub Actions. Designed a component library.
Frontend Developer, Pixel Forge   Feb 2018 – Feb 2021
Built SPAs with React and Redux, REST APIs integration, Webpack builds.
SKILLS
TypeScript, React, Next.js, Redux, CSS, accessibility, Jest, GraphQL
"""),
    ("be_python_junior", "backend", 2, ["data-science", "fullstack"], """
Backend Developer (Python)
EXPERIENCE
Software Engineer, Cartly   Aug 2024 – Present
Developed REST APIs in Flask backed by Postgres. Wrote SQL queries and used Git. Dockerized services.
EDUCATION
B.Tech Computer Science 2020 – 2024
SKILLS
Python, Flask, SQL, PostgreSQL, Docker, Git
"""),
    ("be_node_mid", "backend", 3, ["fullstack", "devops"], """
Backend Engineer
EXPERIENCE
Backend Engineer, Parcelo   Jan 2022 – Present
Designed Node.js and Express services, MongoDB data layer and JWT authentication. Deployed to AWS with Docker and CI/CD pipelines. Redis caching. Wrote unit tests with Jest.
Junior Developer, Webbly   2020 - 2022
Maintained PHP services and SQL reports.
SKILLS
Node, Express, MongoDB, SQL, AWS, Docker, Redis, Git
"""),
    ("fullstack_mid", "fullstack", 3, ["frontend", "backend"], """
Full Stack Developer
EXPERIENCE
Full Stack Developer, Gigstack   Sep 2021 – Present
MERN stack developer: React front-ends, Node.js/Express REST APIs and MongoDB. Styled with Tailwind CSS, wrote TypeScript, deployed on AWS. Added unit tests.
Web Developer, Studio 9   Jun 2019 – Aug 2021
HTML, CSS, JavaScript sites for clients.
SKILLS
React, Node.js, Express, MongoDB, TypeScript, HTML, CSS, Git, AWS
"""),
    ("mobile_mid", "mobile", 3, [], """
Android Developer
EXPERIENCE
Mobile Developer, Tripster   Apr 2021 – Present
Built Android apps in Kotlin, integrated REST APIs, wrote unit tests and set up CI/CD. Published to Play Store. Firebase push notifications.
Junior Android Dev, Appsmith   2019 - 2021
Java Android development.
SKILLS
Kotlin, Android, Java, Firebase, REST, Git, CI/CD
"""),
    ("devops_mid", "devops", 3, ["backend"], """
DevOps Engineer
EXPERIENCE
DevOps Engineer, Cloudnine   May 2020 – Present
Run production k8s clusters, wrote Terraform (infrastructure as code) for AWS, built Jenkins and GitHub Actions pipelines, set up Prometheus and Grafana monitoring. Bash scripting on Linux.
SysAdmin, Datahaus   2018 - 2020
Linux servers, Ansible automation.
SKILLS
Kubernetes, Docker, Terraform, AWS, Linux, CI/CD, Prometheus, Bash, Python, Git
"""),
    ("analyst_junior", "data-analytics", 2, ["data-science"], """
Data Analyst
EXPERIENCE
Business Analyst, Retailio   Jul 2024 – Present
Built dashboards in Tableau, pulled data with SQL and Excel pivot tables, presented weekly KPIs to managers.
SKILLS
SQL, Excel, Tableau, Data visualization, Statistics, Communication
"""),
    ("ds_mid", "data-science", 3, ["ml-engineering", "data-analytics"], """
Data Scientist
EXPERIENCE
Data Scientist, Insightly   Feb 2022 – Present
Built churn prediction models with scikit-learn and pandas, ran A/B tests, and presented results to product. NLP experiments with transformers. SQL and Spark for large datasets.
Data Analyst, Metricly   2019 - 2022
SQL reporting and matplotlib dashboards.
SKILLS
Python, pandas, NumPy, scikit-learn, statistics, SQL, Spark, machine learning, NLP
"""),
    ("mle_senior", "ml-engineering", 4, ["data-science"], """
Machine Learning Engineer
EXPERIENCE
Senior ML Engineer, Visionary AI   Jan 2019 – Present
Trained PyTorch deep learning models for computer vision and deployed them with Docker and Kubernetes on AWS. Built MLOps pipelines with MLflow and CI/CD, mentored juniors. Microservices for model serving.
SKILLS
Python, PyTorch, deep learning, computer vision, MLOps, Docker, Kubernetes, AWS, CI/CD
"""),
    ("designer_mid", "design", 3, ["product"], """
Product Designer
EXPERIENCE
Product Designer, Flowly   Mar 2021 – Present
Ran user research and usability testing, created wireframes and interactive prototypes in Figma, and maintained our design system. Worked closely with PMs and engineers, stakeholder workshops.
UX Designer, Agency North   2019 - 2021
Interaction design and accessibility reviews.
SKILLS
Figma, user research, wireframing, prototyping, design systems, UX design, accessibility
"""),
    ("pm_mid", "product", 3, ["design"], """
Product Manager
EXPERIENCE
Product Manager, Payly   Jan 2021 – Present
Owned the product roadmap, wrote user stories and requirements, ran sprint planning in Jira, analysed funnels with SQL and ran A/B tests. Managed stakeholders across engineering, design and sales.
Associate PM, Trackr   2018 - 2020
Agile delivery and customer interviews.
SKILLS
Product management, roadmapping, agile, Jira, A/B testing, data analysis, stakeholder management
"""),
    ("marketer_mid", "marketing", 3, [], """
Digital Marketing Manager
EXPERIENCE
Digital Marketing Manager, Shopwell   Feb 2020 – Present
Ran SEO and content strategy, Google Ads campaigns, email marketing in Mailchimp and reporting in Google Analytics. Managed the quarterly budget and brand positioning.
Marketing Executive, Brandy   2018 - 2020
Social media and copywriting.
SKILLS
SEO, content marketing, Google Analytics, email marketing, paid advertising, copywriting, budgeting
"""),
    ("qa_junior", "qa", 2, [], """
QA Engineer
EXPERIENCE
QA Tester, Releasely   Sep 2024 – Present
Wrote test cases and ran regression testing, logged bugs in Jira, and started automating with Selenium and Python.
SKILLS
Manual testing, test cases, Jira, Selenium, Python, Git
"""),
    ("security_mid", "security", 3, ["devops", "backend"], """
Application Security Engineer
EXPERIENCE
Security Engineer, Fortis   Jun 2021 – Present
Ran penetration testing against web apps using the OWASP Top 10, reviewed authentication flows and cryptography, triaged incident response alerts with Splunk. Scripted tools in Python and Bash.
SKILLS
Penetration testing, OWASP, cybersecurity, cryptography, Python, Bash, network security
"""),
]
