import { afterEach, describe, expect, it, vi } from 'vitest';
import { allSkills } from '../src/context/AnalysisContext.jsx';
import { ApiError, DEFAULT_FILTERS, api, buildAnalyzeForm, buildJobsQuery } from '../src/lib/api.js';
import { capitalize, formatSalary, formatYears, groupSkills, percent, readinessBand, scoreBand, timeAgo } from '../src/lib/format.js';

describe('format helpers', () => {
  it('formats salaries, including one-sided and unknown currencies', () => {
    expect(formatSalary(80000, 110000)).toBe('$80k – $110k');
    expect(formatSalary(undefined, 70000, 'EUR')).toBe('Up to €70k');
    expect(formatSalary(62500, 62500)).toBe('$62.5k');
    expect(formatSalary(500, 900, 'CHF')).toBe('CHF 500 – CHF 900');
    expect(formatSalary(null, null)).toBe('');
  });
  it('turns a score into a band with a word, not just a colour', () => {
    expect(scoreBand(95).label).toBe('Strong match');
    expect(scoreBand(80).label).toBe('Strong match');
    expect(scoreBand(79.9).label).toBe('Good match');
    expect(scoreBand(45).label).toBe('Partial match');
    expect(scoreBand(5).label).toBe('Weak match');
  });
  it('describes readiness and basic values', () => {
    expect(readinessBand(0.9)).toBe('Ready');
    expect(readinessBand(0.65)).toBe('Almost there');
    expect(readinessBand(0.4)).toBe('Within reach');
    expect(readinessBand(0.1)).toBe('A longer road');
    expect(percent(0.456)).toBe('46%');
    expect(percent(undefined)).toBe('0%');
    expect(capitalize('senior')).toBe('Senior');
    expect(formatYears(0)).toBe('No dated experience found');
    expect(formatYears(1)).toBe('1 year');
    expect(formatYears(8.5)).toBe('8.5 years');
    expect([timeAgo(0), timeAgo(1), timeAgo(9)]).toEqual(['today', 'yesterday', '9 days ago']);
  });
  it('groups skills by category in first-seen order', () => {
    const groups = groupSkills([
      { name: 'react', category_label: 'Frontend' }, { name: 'python', category_label: 'Languages' },
      { name: 'css', category_label: 'Frontend' },
    ]);
    expect(groups.map((g) => g.label)).toEqual(['Frontend', 'Languages']);
    expect(groups[0].items.map((s) => s.name)).toEqual(['react', 'css']);
    expect(groupSkills([])).toEqual([]);
  });
});

describe('analysis helpers', () => {
  it('combines named and implied skills, and tolerates no analysis', () => {
    const analysis = { profile: { skills: [{ name: 'react' }], inferred_skills: ['javascript', 'css'] } };
    expect(allSkills(analysis)).toEqual(['react', 'javascript', 'css']);
    expect(allSkills({ profile: { skills: [{ name: 'go' }] } })).toEqual(['go']);
    expect(allSkills(null)).toEqual([]);
  });
});

describe('request builders', () => {
  it('sends only the resume text when no filters are set', () => {
    const form = buildAnalyzeForm({ file: null, text: 'my resume' });
    expect([...form.keys()]).toEqual(['text']);
  });
  it('prefers an uploaded file over text and includes every set filter', () => {
    const file = new File(['x'], 'cv.pdf');
    const form = buildAnalyzeForm({ file, text: 'ignored' }, {
      location: ' Berlin ', remoteOnly: true, types: ['full-time', 'contract'], levels: ['senior'], salaryMin: 60000, family: 'backend',
    });
    expect(form.get('file').name).toBe('cv.pdf');
    expect(form.get('text')).toBeNull();
    expect(Object.fromEntries([...form].filter(([k]) => k !== 'file'))).toEqual({
      location: 'Berlin', remote_only: 'true', types: 'full-time,contract', levels: 'senior', salary_min: '60000', family: 'backend',
    });
  });
  it('treats a zero salary filter as set but an empty one as unset', () => {
    expect(buildAnalyzeForm({ text: 'x' }, { ...DEFAULT_FILTERS, salaryMin: 0 }).get('salary_min')).toBe('0');
    expect(buildAnalyzeForm({ text: 'x' }, { ...DEFAULT_FILTERS, salaryMin: '' }).get('salary_min')).toBeNull();
  });
  it('builds the browse query, leaving out empty values', () => {
    expect(buildJobsQuery({ q: '  react ', ...DEFAULT_FILTERS })).toBe('q=react&limit=20&offset=0');
    expect(buildJobsQuery({ q: '', ...DEFAULT_FILTERS, remoteOnly: true, types: ['contract'], salaryMin: 50000 }, { limit: 5, offset: 10 }))
      .toBe('remote_only=true&types=contract&salary_min=50000&limit=5&offset=10');
  });
});

describe('api client', () => {
  afterEach(() => vi.unstubAllGlobals());
  const respond = (status, body) => vi.fn().mockResolvedValue({ ok: status < 400, status, statusText: 'Status', json: async () => body });

  it('posts the analyze form and returns the result', async () => {
    const fetchMock = respond(200, { matches: [] });
    vi.stubGlobal('fetch', fetchMock);
    expect(await api.analyze({ text: 'resume text' }, DEFAULT_FILTERS)).toEqual({ matches: [] });
    const [url, options] = fetchMock.mock.calls[0];
    expect(url).toBe('/api/analyze');
    expect(options.method).toBe('POST');
    expect(options.body.get('text')).toBe('resume text');
  });
  it('posts skills as JSON for the gap endpoint', async () => {
    const fetchMock = respond(200, {});
    vi.stubGlobal('fetch', fetchMock);
    await api.gap('job-001', ['python']);
    expect(fetchMock.mock.calls[0][0]).toBe('/api/jobs/job-001/gap');
    expect(JSON.parse(fetchMock.mock.calls[0][1].body)).toEqual({ skills: ['python'] });
  });
  it('shows string and validation-list error details', async () => {
    vi.stubGlobal('fetch', respond(400, { detail: 'No text found in this PDF.' }));
    expect(await api.analyze({ text: 'x' }).catch((e) => e)).toMatchObject({ message: 'No text found in this PDF.', status: 400 });
    vi.stubGlobal('fetch', respond(422, { detail: [{ msg: 'Input should be >= 0' }, { msg: 'Field required' }] }));
    expect((await api.jobs({ q: '' }, {}).catch((e) => e)).message).toBe('Input should be >= 0; Field required');
  });
  it('explains an unreachable backend and tolerates non-JSON errors', async () => {
    vi.stubGlobal('fetch', vi.fn().mockRejectedValue(new TypeError('down')));
    const err = await api.meta().catch((e) => e);
    expect(err).toBeInstanceOf(ApiError);
    expect(err.message).toMatch(/Cannot reach the server/);
    vi.stubGlobal('fetch', vi.fn().mockResolvedValue({ ok: false, status: 502, statusText: 'Bad Gateway', json: async () => { throw new Error('html'); } }));
    expect((await api.meta().catch((e) => e)).message).toBe('Bad Gateway');
  });
});
