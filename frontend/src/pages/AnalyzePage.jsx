import { useEffect, useState } from 'react';
import { Alert, Card, btn } from '../components/ui.jsx';
import { FilterBar, ResumeInput } from '../components/Inputs.jsx';
import { CareerPaths, MatchCard, ProfileCard } from '../components/Results.jsx';
import { useAnalysis } from '../context/AnalysisContext.jsx';
import { DEFAULT_FILTERS, api } from '../lib/api.js';

export default function AnalyzePage() {
  const { analysis, setAnalysis } = useAnalysis();
  const [input, setInput] = useState({ file: null, text: '' });
  const [filters, setFilters] = useState(DEFAULT_FILTERS);
  const [meta, setMeta] = useState(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState('');

  useEffect(() => { api.meta().then(setMeta).catch(() => {}); }, []);

  const hasInput = Boolean(input.file || input.text.trim());

  async function submit(e) {
    e.preventDefault();
    setLoading(true);
    setError('');
    try {
      setAnalysis(await api.analyze(input, filters));
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="space-y-6">
      <header>
        <h1 className="text-3xl font-bold">Find jobs that fit your resume</h1>
        <p className="mt-1 text-slate-600">Upload or paste your resume to get ranked job matches, the skills you are missing, and a learning plan for your next role. Your resume is analyzed in memory and never stored.</p>
      </header>

      <form onSubmit={submit} className="space-y-5">
        <Card>
          <h2 className="mb-3 text-lg font-semibold">1. Your resume</h2>
          <ResumeInput value={input} onChange={setInput} maxMb={meta?.limits.max_file_mb} maxChars={meta?.limits.max_text_chars} />
        </Card>
        <Card>
          <details>
            <summary className="cursor-pointer text-lg font-semibold">2. Preferences <span className="text-sm font-normal text-slate-500">(optional)</span></summary>
            <div className="mt-4"><FilterBar filters={filters} onChange={setFilters} families={meta?.families} /></div>
          </details>
        </Card>
        {error && <Alert>{error}</Alert>}
        <div className="flex gap-3">
          <button className={btn.primary} disabled={!hasInput || loading}>{loading ? 'Analyzing…' : 'Analyze my resume'}</button>
          {analysis && <button type="button" className={btn.secondary} onClick={() => setAnalysis(null)}>Clear results</button>}
        </div>
      </form>

      {analysis && (
        <div className="space-y-6" aria-live="polite">
          <ProfileCard profile={analysis.profile} />
          <section>
            <h2 className="mb-3 text-xl font-semibold">
              Top job matches
              {Object.values(analysis.filters_applied).some((v) => (Array.isArray(v) ? v.length : v)) && <span className="ml-2 text-sm font-normal text-slate-500">(with your preferences)</span>}
            </h2>
            {analysis.matches.length === 0
              ? <Alert kind="warning">No jobs match those preferences. Try removing a filter.</Alert>
              : <div className="space-y-4">{analysis.matches.map((m) => <MatchCard key={m.job.id} match={m} />)}</div>}
          </section>
          <CareerPaths careers={analysis.careers} />
        </div>
      )}
    </div>
  );
}
