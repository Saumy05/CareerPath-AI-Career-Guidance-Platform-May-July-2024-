import { percent } from '../lib/format.js';

export const btn = {
  primary: 'inline-flex items-center justify-center rounded-lg bg-indigo-600 px-4 py-2 text-sm font-semibold text-white hover:bg-indigo-700 disabled:cursor-not-allowed disabled:opacity-50 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-indigo-600',
  secondary: 'inline-flex items-center justify-center rounded-lg border border-slate-300 bg-white px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-100 disabled:cursor-not-allowed disabled:opacity-50 focus-visible:outline-2 focus-visible:outline-offset-2 focus-visible:outline-indigo-600',
};

export const inputClass = 'mt-1 block w-full rounded-lg border border-slate-300 px-3 py-2 text-sm shadow-sm focus:outline-2 focus:outline-indigo-600';

export const Card = ({ children, className = '' }) => (
  <section className={`rounded-xl border border-slate-200 bg-white p-5 shadow-sm ${className}`}>{children}</section>
);

export function Alert({ kind = 'error', children }) {
  const styles = kind === 'error' ? 'border-red-200 bg-red-50 text-red-800'
    : kind === 'warning' ? 'border-amber-200 bg-amber-50 text-amber-900' : 'border-green-200 bg-green-50 text-green-800';
  return <div role={kind === 'error' ? 'alert' : 'status'} className={`rounded-lg border px-4 py-3 text-sm ${styles}`}>{children}</div>;
}

export const Spinner = ({ label = 'Loading…' }) => <p role="status" className="py-10 text-center text-slate-500">{label}</p>;

/** A labelled horizontal bar for a 0-1 value. The number is always printed, never colour alone. */
export function Meter({ label, value, color = 'bg-indigo-500' }) {
  return (
    <div className="flex items-center gap-2 text-xs">
      <span className="w-20 shrink-0 text-slate-600">{label}</span>
      <div className="h-2 flex-1 overflow-hidden rounded-full bg-slate-100" role="meter" aria-label={label} aria-valuemin={0} aria-valuemax={100} aria-valuenow={Math.round((value ?? 0) * 100)}>
        <div className={`h-full rounded-full ${color}`} style={{ width: percent(value) }} />
      </div>
      <span className="w-9 text-right tabular-nums text-slate-600">{percent(value)}</span>
    </div>
  );
}

export const Chip = ({ children, tone = 'indigo', title }) => {
  const tones = {
    indigo: 'bg-indigo-50 text-indigo-700', green: 'bg-green-50 text-green-800',
    amber: 'bg-amber-50 text-amber-800', slate: 'bg-slate-100 text-slate-600',
  };
  return <span title={title} className={`rounded-full px-2.5 py-0.5 text-xs font-medium ${tones[tone]}`}>{children}</span>;
};
