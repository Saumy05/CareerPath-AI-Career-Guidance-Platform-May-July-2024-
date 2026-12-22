export const COMPONENT_LABELS = { skills: 'Skills', text: 'Wording', title: 'Title fit', experience: 'Experience' };
export const MODALITY_ORDER = ['skills', 'text', 'title', 'experience'];

export const percent = (p) => `${Math.round((p ?? 0) * 100)}%`;

const SYMBOLS = { USD: '$', EUR: '€', GBP: '£', INR: '₹' };
const compact = (n) => (n >= 1000 ? `${+(n / 1000).toFixed(1)}k` : String(n));

export function formatSalary(min, max, currency = 'USD') {
  const sym = SYMBOLS[currency] ?? `${currency} `;
  if (min == null && max == null) return '';
  if (min == null) return `Up to ${sym}${compact(max)}`;
  if (max == null || min === max) return `${sym}${compact(min)}`;
  return `${sym}${compact(min)} – ${sym}${compact(max)}`;
}

/** A 0-100 match score as a word and colour, so the number is never the only signal. */
export function scoreBand(score) {
  if (score >= 80) return { label: 'Strong match', text: 'text-green-700', bar: 'bg-green-500', ring: 'border-green-500' };
  if (score >= 60) return { label: 'Good match', text: 'text-lime-700', bar: 'bg-lime-500', ring: 'border-lime-500' };
  if (score >= 40) return { label: 'Partial match', text: 'text-amber-700', bar: 'bg-amber-500', ring: 'border-amber-500' };
  return { label: 'Weak match', text: 'text-slate-600', bar: 'bg-slate-400', ring: 'border-slate-400' };
}

export const readinessBand = (r) => (r >= 0.8 ? 'Ready' : r >= 0.6 ? 'Almost there' : r >= 0.35 ? 'Within reach' : 'A longer road');

export const capitalize = (s = '') => (s ? s[0].toUpperCase() + s.slice(1) : s);

/** Group the profile's skills by category label, keeping first-seen order of categories. */
export function groupSkills(skills = []) {
  const groups = new Map();
  for (const s of skills) {
    if (!groups.has(s.category_label)) groups.set(s.category_label, []);
    groups.get(s.category_label).push(s);
  }
  return [...groups.entries()].map(([label, items]) => ({ label, items }));
}

export const formatYears = (y) => (y === 0 ? 'No dated experience found' : `${y} year${y === 1 ? '' : 's'}`);

export const timeAgo = (days) => (days === 0 ? 'today' : days === 1 ? 'yesterday' : `${days} days ago`);
