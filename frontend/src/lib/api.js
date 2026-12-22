// Client for the FastAPI backend. In dev, Vite proxies /api to localhost:8000;
// in production set VITE_API_URL to the backend's origin.
const BASE = import.meta.env?.VITE_API_URL ?? '';

export class ApiError extends Error {
  constructor(message, status) {
    super(message);
    this.status = status;
  }
}

async function request(path, options) {
  let res;
  try {
    res = await fetch(BASE + path, options);
  } catch {
    throw new ApiError('Cannot reach the server. Is the backend running?', 0);
  }
  let data = null;
  try { data = await res.json(); } catch { /* empty or non-JSON body */ }
  if (!res.ok) {
    const detail = data?.detail;
    const message = typeof detail === 'string' ? detail
      : Array.isArray(detail) ? detail.map((d) => d.msg).join('; ') : res.statusText || 'Request failed.';
    throw new ApiError(message, res.status);
  }
  return data;
}

export const DEFAULT_FILTERS = { location: '', remoteOnly: false, types: [], levels: [], salaryMin: '', family: '' };

/** Multipart body for /api/analyze: the resume (file or text) plus any filters that are set. */
export function buildAnalyzeForm({ file, text }, filters = DEFAULT_FILTERS) {
  const form = new FormData();
  if (file) form.append('file', file, file.name);
  else if (text?.trim()) form.append('text', text);
  if (filters.location?.trim()) form.append('location', filters.location.trim());
  if (filters.remoteOnly) form.append('remote_only', 'true');
  if (filters.types?.length) form.append('types', filters.types.join(','));
  if (filters.levels?.length) form.append('levels', filters.levels.join(','));
  if (filters.salaryMin !== '' && filters.salaryMin != null) form.append('salary_min', String(filters.salaryMin));
  if (filters.family) form.append('family', filters.family);
  return form;
}

/** Query string for /api/jobs from browse filters. Empty values are left out. */
export function buildJobsQuery({ q = '', ...filters } = {}, { limit = 20, offset = 0 } = {}) {
  const p = new URLSearchParams();
  if (q.trim()) p.set('q', q.trim());
  if (filters.location?.trim()) p.set('location', filters.location.trim());
  if (filters.remoteOnly) p.set('remote_only', 'true');
  if (filters.types?.length) p.set('types', filters.types.join(','));
  if (filters.levels?.length) p.set('levels', filters.levels.join(','));
  if (filters.salaryMin !== '' && filters.salaryMin != null) p.set('salary_min', String(filters.salaryMin));
  if (filters.family) p.set('family', filters.family);
  p.set('limit', String(limit));
  p.set('offset', String(offset));
  return p.toString();
}

export const api = {
  meta: () => request('/api/meta'),
  analyze: (input, filters) => request('/api/analyze', { method: 'POST', body: buildAnalyzeForm(input, filters) }),
  jobs: (filters, page) => request(`/api/jobs?${buildJobsQuery(filters, page)}`),
  job: (id) => request(`/api/jobs/${id}`),
  gap: (id, skills) => request(`/api/jobs/${id}/gap`, {
    method: 'POST', headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ skills }),
  }),
  evaluation: () => request('/api/evaluation'),
};
