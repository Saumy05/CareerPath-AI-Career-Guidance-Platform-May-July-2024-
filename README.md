# CareerPath AI

Upload or paste a resume and get **ranked job matches, the skills you're missing, and a step-by-step learning plan** toward your next role.

- **Frontend:** React 19, React Router, Tailwind CSS (Vite)
- **Backend:** Python, FastAPI. Resume parsing, skill extraction, TF-IDF matching and career guidance are implemented from scratch (no external AI service, no API keys)
- **Private by design:** resumes are analyzed in memory and never stored, and names, emails and phone numbers are never extracted

> The jobs, companies and test resumes in this repository are **synthetic demo data**.

## What it does

1. **Reads your resume** (PDF, DOCX, TXT or pasted text) and pulls out skills, years of experience, education level, job titles and seniority
2. **Ranks jobs for you** with a score from 0 to 100 and a plain-language explanation: which required skills you have, which you're missing, and how experience, title and wording fit
3. **Filters** by location, remote, job type, level, minimum salary and career area
4. **Shows your skill gap** for any job, with a learning roadmap that puts prerequisites first (you can't learn React before JavaScript)
5. **Suggests career paths**: roles that fit you now and realistic next steps from a 36-role career graph, each with a readiness score and a learning plan

## How the matching works

```
 resume ──► text extraction ──► skill extraction ──► profile ──┐
 (PDF/DOCX/TXT)                 (taxonomy + aliases)           │
                                                               ▼
 job ─────────────────────────────────────────────►  score = 0.50 × skills
                                                            + 0.20 × text similarity (TF-IDF)
                                                            + 0.15 × title / career-area fit
                                                            + 0.15 × experience fit
```

- **Skill extraction:** a 122-skill taxonomy with 300+ aliases ("ReactJS", "k8s", "Postgres"). Terms are matched as whole words, so "react" never matches inside "reaction". Ambiguous terms such as "Go" and "R" only count when the same line names other skills.
- **Implied skills:** naming React implies JavaScript, HTML and CSS, so a resume isn't penalised for leaving out the obvious.
- **Skill score:** share of a job's required skills you hold, weighted so rare skills count more than ubiquitous ones and soft skills count less. Nice-to-haves add up to 10% but can never make up for a missing requirement.
- **Experience:** years are computed from the dates in the Experience section, merging overlapping jobs and counting internships at half weight. Education dates are not counted.
- **Explainable:** every match shows its four component scores and the reasons behind them.

Full details, including formulas and the dataset, are in [docs/methodology.md](docs/methodology.md).

## How good is it? (measured, with caveats)

`python scripts/evaluate.py` compares the matcher against a naive baseline (rank jobs by the share of required skills named on the resume) on 15 synthetic test resumes with known target career areas:

| Method | Precision@5 | MRR | NDCG@10 |
|---|---|---|---|
| Keyword-overlap baseline | 0.867 | 0.943 | 0.894 |
| CareerPath matcher | 0.947 | 1.000 | 0.957 |

That is **+9.2% precision@5 and +7.0% NDCG@10** over the baseline. The matcher is slightly worse than the baseline on three of the fifteen resumes (`devops_mid`, `pm_mid`, `marketer_mid`).

**Do not read this as "it is X% accurate".** The resumes and jobs are synthetic and written by the same author, so they share vocabulary and the numbers are optimistic: real resumes are messier. There are only 15 test resumes and no held-out set, the relevance labels come from each resume's intended career area, and the component weights were chosen before the evaluation and not tuned on it. What the benchmark does show is that the matcher ranks better than naive keyword counting, and a test guards against regressions: the build fails if the matcher ever stops beating the baseline. Measuring it on real resumes with human judgements is the obvious next step.

## Quick start

You need Python 3.10+ and Node 20+.

```bash
# 1. Backend
cd backend
python3 -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
uvicorn app.main:app --port 8000

# 2. Frontend (new terminal)
cd frontend
npm install
npm run dev                  # open http://localhost:5175
```

If the backend runs on another port, start the frontend with `API_PROXY_TARGET=http://localhost:PORT npm run dev`. Try it with the resume text in `backend/tests/helpers.py`, or your own.

## API

Interactive docs are at `http://localhost:8000/docs`.

| Method | Path | Purpose |
|---|---|---|
| `POST` | `/api/analyze` | Resume (`file` or `text`) plus optional filters. Returns the profile, ranked matches and career paths |
| `GET` | `/api/jobs` | Browse jobs with `q`, `location`, `remote_only`, `types`, `levels`, `salary_min`, `family`, paging |
| `GET` | `/api/jobs/{id}` | One job |
| `POST` | `/api/jobs/{id}/gap` | Skill gap and ordered roadmap for a job, given `{ "skills": [...] }` |
| `GET` | `/api/skills/demand` | Most requested skills in the dataset |
| `GET` | `/api/evaluation` | The matcher-vs-baseline results above |
| `GET` | `/api/meta`, `/api/health` | Filter options and limits; liveness |

Files are limited to 2 MB (413 otherwise) and text to 30,000 characters. Bad files give a 400 with a plain explanation, e.g. a scanned PDF with no text layer.

## Project structure

```
backend/
  app/
    main.py, api.py, config.py       FastAPI app and routes
    core/
      resume.py                      Text extraction (PDF/DOCX/TXT), sections, experience, education, titles
      skills.py                      Taxonomy-based skill extraction
      matching.py                    TF-IDF, scoring, ranking, baseline
      careers.py                     Readiness, career paths, learning roadmaps
      evaluation.py                  Ranking metrics and the baseline comparison
    data/                            Skills taxonomy, role graph, synthetic jobs and test resumes
  scripts/evaluate.py                Prints the evaluation table
  tests/                             107 tests
frontend/
  src/
    pages/                           Analyze, Browse, Job detail, Accuracy
    components/                      Results (profile, match cards, career paths), Inputs
    lib/                             API client, formatting helpers
    context/                         Per-tab analysis state
  tests/                             23 tests
docs/methodology.md
```

## Tests

```bash
cd backend && pip install -r requirements-dev.txt && pytest     # 107 tests
cd frontend && npm install && npm test                          # 23 tests
```

The backend tests cover skill extraction (aliases, special tokens like `C++` and `.NET`, whole-word matching, the ambiguity guard), experience estimation (merging overlapping jobs, half-weight internships, excluding education, `Present` ranges), education and seniority, real hand-built PDF and DOCX files (including en dashes in date ranges), TF-IDF properties, every scoring component, hard filters, roadmap ordering (prerequisites always first, for every role), career paths (including that next steps never go backwards), hand-computed ranking metrics, and every API route with its error cases. Frontend tests cover formatting, request building, error mapping and the main components, including that text from the API is escaped.

## Privacy

- Resumes are processed in memory and are not written to disk, stored or logged.
- Names, emails, phone numbers and addresses are not extracted, and a test checks that they never appear in a response.
- The browser keeps the latest result in `sessionStorage` for the current tab only; closing the tab clears it.

## Limitations

- English resumes only. Skills outside the 122-skill taxonomy are invisible to the matcher.
- Scanned (image-only) PDFs are not supported; there is no OCR.
- Jobs are a synthetic set of 108 postings; there is no live job feed.
- The matching is classical information retrieval, not a language model, so it can't read between the lines the way a person does.
- Experience estimation depends on dates being written in common formats.

## Roadmap

- Evaluate on real resumes with human relevance judgements
- Pull live job listings from an open API
- Semantic matching with sentence embeddings, compared against the current matcher on the same benchmark
- OCR for scanned resumes
- Save analyses to an account

## License

MIT, see [LICENSE](LICENSE).
