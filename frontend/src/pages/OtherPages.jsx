import { useEffect, useState } from 'react';
import { Link, useParams } from 'react-router-dom';
import { Alert, Card, Chip, Spinner, btn, inputClass } from '../components/ui.jsx';
import { FilterBar } from '../components/Inputs.jsx';
import { Roadmap } from '../components/Results.jsx';
import { allSkills, useAnalysis } from '../context/AnalysisContext.jsx';
import { DEFAULT_FILTERS, api } from '../lib/api.js';
import { capitalize, formatSalary, timeAgo } from '../lib/format.js';

function JobRow({ job }) {
  const salary = formatSalary(job.salary_min, job.salary_max, job.currency);
  return (
    <article className="rounded-xl border border-slate-200 bg-white p-4 shadow-sm">
      <h3 className="font-semibold"><Link to={`/jobs/${job.id}`} className="hover:text-indigo-700">{job.title}</Link></h3>
      <p className="text-sm text-slate-600">{job.company} · {job.location}{job.remote && job.location !== 'Remote' ? ' · Remote OK' : ''}</p>
      <p className="mt-1 text-xs text-slate-500">{capitalize(job.level)} · {job.type}{salary ? ` · ${salary}` : ''} · posted {timeAgo(job.posted_days_ago)}</p>
      <div className="mt-2 flex flex-wrap gap-1.5">{job.required.slice(0, 6).map((s) => <Chip key={s}>{s}</Chip>)}</div>
    </article>
  );
}

export function BrowsePage() {
  const [q, setQ] = useState('');
  const [filters, setFilters] = useState(DEFAULT_FILTERS);
  const [meta, setMeta] = useState(null);
  const [state, setState] = useState({ loading: true, error: '', data: null });
  const [offset, setOffset] = useState(0);
  const PAGE = 15;

  useEffect(() => { api.meta().then(setMeta).catch(() => {}); }, []);
  useEffect(() => {
    let stale = false;
    setState((s) => ({ ...s, loading: true, error: '' }));
    const timer = setTimeout(() => {
      api.jobs({ q, ...filters }, { limit: PAGE, offset })
        .then((data) => !stale && setState({ loading: false, error: '', data }))
        .catch((e) => !stale && setState({ loading: false, error: e.message, data: null }));
    }, 250); // wait for the user to stop typing
    return () => { stale = true; clearTimeout(timer); };
  }, [q, filters, offset]);

  const { loading, error, data } = state;
  return (
    <div className="space-y-5">
      <h1 className="text-3xl font-bold">Browse jobs</h1>
      <Card>
        <label htmlFor="q" className="block text-sm font-medium text-slate-700">Search title, company or skill</label>
        <input id="q" type="search" className={`${inputClass} mb-4`} value={q} onChange={(e) => { setQ(e.target.value); setOffset(0); }} placeholder="e.g. react, devops, analyst" />
        <FilterBar filters={filters} families={meta?.families} onChange={(f) => { setFilters(f); setOffset(0); }} />
      </Card>
      {error && <Alert>{error}</Alert>}
      {loading && !data && <Spinner />}
      {data && (
        <>
          <p className="text-sm text-slate-600" aria-live="polite">{data.total} job{data.total === 1 ? '' : 's'} found</p>
          <div className={`space-y-3 ${loading ? 'opacity-60' : ''}`}>{data.items.map((j) => <JobRow key={j.id} job={j} />)}</div>
          {data.total > PAGE && (
            <div className="flex items-center justify-center gap-3">
              <button className={btn.secondary} disabled={offset === 0} onClick={() => setOffset(Math.max(0, offset - PAGE))}>Previous</button>
              <span className="text-sm text-slate-600">{offset + 1}–{Math.min(offset + PAGE, data.total)} of {data.total}</span>
              <button className={btn.secondary} disabled={offset + PAGE >= data.total} onClick={() => setOffset(offset + PAGE)}>Next</button>
            </div>
          )}
        </>
      )}
    </div>
  );
}

export function JobDetailPage() {
  const { id } = useParams();
  const { analysis } = useAnalysis();
  const [job, setJob] = useState(null);
  const [gap, setGap] = useState(null);
  const [error, setError] = useState('');
  const skills = allSkills(analysis);

  useEffect(() => {
    let stale = false;
    setJob(null); setGap(null); setError('');
    api.job(id).then(({ job: j }) => !stale && setJob(j)).catch((e) => !stale && setError(e.message));
    if (skills.length) api.gap(id, skills).then((g) => !stale && setGap(g)).catch(() => {});
    return () => { stale = true; };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [id, analysis]);

  if (error) return <Alert>{error}</Alert>;
  if (!job) return <Spinner />;
  const salary = formatSalary(job.salary_min, job.salary_max, job.currency);
  const have = new Set(gap?.have ?? []);

  return (
    <div className="mx-auto max-w-3xl space-y-5">
      <Link to={analysis ? '/' : '/jobs'} className="text-sm text-indigo-700 hover:underline">← Back</Link>
      <Card>
        <h1 className="text-2xl font-bold">{job.title}</h1>
        <p className="text-slate-600">{job.company} · {job.location}{job.remote ? ' · Remote friendly' : ''}</p>
        <p className="mt-1 text-sm text-slate-500">{capitalize(job.level)} · {job.type} · {job.years_min}–{job.years_max} years{salary ? ` · ${salary}` : ''}</p>
        <p className="mt-4 text-slate-700">{job.description}</p>
        <h2 className="mt-5 text-sm font-semibold">Required skills</h2>
        <div className="mt-1 flex flex-wrap gap-1.5">
          {job.required.map((s) => <Chip key={s} tone={gap ? (have.has(s) ? 'green' : 'amber') : 'indigo'}>{gap ? (have.has(s) ? '✓ ' : '+ ') : ''}{s}</Chip>)}
        </div>
        {job.nice.length > 0 && (
          <>
            <h2 className="mt-4 text-sm font-semibold">Nice to have</h2>
            <div className="mt-1 flex flex-wrap gap-1.5">{job.nice.map((s) => <Chip key={s} tone="slate">{s}</Chip>)}</div>
          </>
        )}
      </Card>

      {gap ? (
        <Card>
          <h2 className="text-lg font-semibold">Your skill gap and learning plan</h2>
          <p className="mt-1 text-sm text-slate-600">You have {gap.have.length} of {job.required.length} required skills.</p>
          <div className="mt-3"><Roadmap steps={gap.roadmap} /></div>
        </Card>
      ) : (
        <Alert kind="warning">Want to see how you match? <Link className="underline" to="/">Analyze your resume</Link> first.</Alert>
      )}
    </div>
  );
}

export function AccuracyPage() {
  const [data, setData] = useState(null);
  const [error, setError] = useState('');
  useEffect(() => { api.evaluation().then(setData).catch((e) => setError(e.message)); }, []);
  if (error) return <Alert>{error}</Alert>;
  if (!data) return <Spinner label="Running the evaluation…" />;
  const rows = [['Keyword-overlap baseline', data.baseline], ['CareerPath matcher', data.matcher]];
  const worse = data.per_persona.filter((p) => p.matcher['ndcg@10'] < p.baseline['ndcg@10']);
  return (
    <div className="mx-auto max-w-3xl space-y-5">
      <h1 className="text-3xl font-bold">How good are the matches?</h1>
      <p className="text-slate-700">
        We test the matcher against a simple baseline (ranking jobs by the share of required skills that appear in the resume) on {data.personas} synthetic test resumes and {data.jobs} synthetic jobs. Each test resume has a known target career area, so we can measure whether the right jobs come first.
      </p>
      <Card>
        <table className="w-full text-sm">
          <thead><tr className="text-left text-slate-500"><th className="py-1">Method</th><th>Precision@5</th><th>MRR</th><th>NDCG@10</th></tr></thead>
          <tbody>
            {rows.map(([label, m]) => (
              <tr key={label} className="border-t border-slate-100">
                <td className="py-2 font-medium">{label}</td>
                <td className="tabular-nums">{m['precision@5'].toFixed(3)}</td><td className="tabular-nums">{m.mrr.toFixed(3)}</td><td className="tabular-nums">{m['ndcg@10'].toFixed(3)}</td>
              </tr>
            ))}
          </tbody>
        </table>
        {worse.length > 0 && <p className="mt-3 text-sm text-slate-600">The matcher scores slightly lower than the baseline for: {worse.map((p) => p.persona).join(', ')}.</p>}
      </Card>
      <Alert kind="warning">
        <strong>Read this before trusting the numbers.</strong> The test resumes and jobs are synthetic and were written by the same author, so they share vocabulary: real resumes are messier and these figures will be optimistic. There are only {data.personas} test resumes and no held-out set, and the labels come from each resume's intended career area. This shows the matcher ranks better than naive keyword counting on this benchmark, not how it performs for real people.
      </Alert>
    </div>
  );
}
