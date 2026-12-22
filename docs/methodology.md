# Methodology

## Data

Everything is synthetic and deterministic.

- **Skills** (`backend/app/data/skills.py`): 122 skills in 14 categories, each with aliases and prerequisites. `IMPLIES` lists skills a person almost certainly has if they name another (React implies JavaScript, HTML, CSS). Both tables are validated when the module loads: an unknown skill name fails fast.
- **Roles** (`roles.py`): 36 roles in 14 career families, each with core skills, nice-to-have skills, a typical experience range and the roles it leads to.
- **Jobs** (`jobs.py`): 108 postings generated from the roles with a fixed random seed (3 per role). Postings vary the company, location, salary, required skills (one core skill may be dropped, one nice-to-have may be promoted) and experience range. A test asserts that regenerating them gives identical data.
- **Test resumes** (`personas.py`): 15 hand-written resumes in different styles (aliases, abbreviations, missing sections), each labelled with the career family it should match.

## From resume to profile

1. **Text:** PDFs via `pypdf` (a PDF with no text layer is rejected), DOCX by reading `word/document.xml`, otherwise UTF-8 text. The file type is detected from the bytes, not just the name.
2. **Sections:** headings such as Experience, Education, Projects, Skills are detected so that dates are only counted where they describe jobs.
3. **Skills:** a single regular expression over all skill names and aliases, longest first ("react native" before "react"), with boundaries that treat `+`, `#` and a leading `.` as part of a term (`c++`, `c#`, `.net`). Ambiguous terms (`go`, `r`, `shell`, …) need at least two other skills on the same line.
4. **Experience:** date ranges (`Jan 2020 – Present`, `06/2018 – 12/2020`, `2018 - 2020`) inside the Experience section. Each calendar month is counted once, at the highest weight of any job covering it, so overlapping jobs aren't double counted and an internship (weight 0.5) can't reduce a full-time stretch. If there are no dates, a statement such as "7 years of experience" is used as a fallback.
5. **Education:** the highest of doctorate, master's, bachelor's, diploma found in the text.
6. **Seniority:** from years of experience and title keywords.
7. **Career areas:** for each family, the best core-skill coverage of any role in it.

Personal identifiers are never extracted or returned.

## Scoring a job

```
score = 100 × (0.50 · skills + 0.20 · text + 0.15 · title + 0.15 · experience)
```

- **skills** = weighted share of the job's required skills you hold, multiplied by `1 + 0.10 × nice-to-have coverage` and capped at 1. A skill's weight is `1 + ln((1+N)/(1+df))` over the job set (rarer is heavier), times 0.35 for soft skills. Because the bonus multiplies the required coverage, nice-to-haves can never compensate for a missing requirement.
- **text** = cosine similarity between TF-IDF vectors of the resume and the job (title, description and required skills), doubled and capped at 1. Technical terms are never stemmed.
- **title** = `min(1, 0.55 × best title word overlap + 0.6 × career-area fit)`.
- **experience** = 1 inside the job's range; below it `1 − 0.28 × years short` (floor 0); above it `1 − 0.07 × years over` (floor 0.45). Being under-qualified costs more than being over-qualified.

The weights were set by judgement before any evaluation and have not been tuned on the test resumes.

## Career guidance

- **Readiness** for a role = `0.8 × core-skill coverage + 0.2 × nice-to-have coverage`.
- **Fits you now:** roles with readiness ≥ 0.6 at or just above your level.
- **Next steps:** walk the career graph up to two hops from those roles; never suggest a role below your current ones; nearer steps first.
- **Roadmap:** the missing skills, most in-demand first, with every missing prerequisite inserted before the skill that needs it (checked by a test for every role).

## Evaluation

For each test resume, jobs get a graded relevance: **2** = same career family and within one level, **1** = same family at another level or an explicitly acceptable neighbouring family, **0** otherwise. We report:

- **Precision@5**: share of the top 5 with relevance 2
- **MRR**: reciprocal rank of the first relevance-2 job
- **NDCG@10**: gain `2^rel − 1`, normalised by the ideal ordering

The baseline ranks jobs by the share of required skills explicitly named on the resume (no implied skills, no text, title or experience signals). Run `python scripts/evaluate.py` to reproduce the numbers; they are deterministic.

### Why the numbers are optimistic

- The resumes and jobs are synthetic and share a vocabulary (the same taxonomy generated the jobs and informed the resumes).
- 15 resumes is a small sample, there is no held-out set, and relevance is defined by each resume's intended family rather than by human judges.
- Part of the improvement over the baseline comes from implied skills, which is a modelling choice, not a measurement of real-world gains.

A real evaluation needs real resumes, real postings and human relevance judgements.
