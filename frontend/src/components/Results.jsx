import { useState } from 'react';
import { Link } from 'react-router-dom';
import {
  COMPONENT_LABELS, MODALITY_ORDER, capitalize, formatSalary, formatYears, groupSkills, readinessBand, scoreBand,
} from '../lib/format.js';
import { Card, Chip, Meter } from './ui.jsx';

export function ProfileCard({ profile }) {
  const groups = groupSkills(profile.skills);
  return (
    <Card>
      <h2 className="text-lg font-semibold">What we found in your resume</h2>
      <dl className="mt-3 grid gap-x-8 gap-y-2 text-sm sm:grid-cols-2">
        <div><dt className="text-slate-500">Experience</dt><dd className="font-medium">{formatYears(profile.years)}</dd></div>
        <div><dt className="text-slate-500">Level</dt><dd className="font-medium">{capitalize(profile.seniority)}</dd></div>
        <div><dt className="text-slate-500">Education</dt><dd className="font-medium">{profile.education ?? 'Not found'}</dd></div>
        <div><dt className="text-slate-500">Titles</dt><dd className="font-medium">{profile.titles.length ? profile.titles.join(', ') : 'Not found'}</dd></div>
      </dl>

      {profile.families.length > 0 && (
        <div className="mt-4">
          <h3 className="text-sm font-medium text-slate-700">Closest career areas</h3>
          <div className="mt-2 space-y-1">
            {profile.families.slice(0, 3).map((f) => <Meter key={f.family} label={f.label} value={f.score} />)}
          </div>
        </div>
      )}

      <div className="mt-4 space-y-3">
        <h3 className="text-sm font-medium text-slate-700">Skills ({profile.skills.length})</h3>
        {groups.map((g) => (
          <div key={g.label}>
            <p className="text-xs uppercase tracking-wide text-slate-500">{g.label}</p>
            <div className="mt-1 flex flex-wrap gap-1.5">{g.items.map((s) => <Chip key={s.name}>{s.name}</Chip>)}</div>
          </div>
        ))}
        {profile.inferred_skills?.length > 0 && (
          <div>
            <p className="text-xs uppercase tracking-wide text-slate-500">Implied by the skills above</p>
            <div className="mt-1 flex flex-wrap gap-1.5">
              {profile.inferred_skills.map((s) => <Chip key={s} tone="slate" title="Not written on your resume, but implied by another skill">{s}</Chip>)}
            </div>
          </div>
        )}
      </div>
      {profile.warnings.map((w) => <p key={w} className="mt-3 text-sm text-amber-800">⚠ {w}</p>)}
    </Card>
  );
}

export function MatchCard({ match }) {
  const [open, setOpen] = useState(false);
  const { job } = match;
  const band = scoreBand(match.score);
  const salary = formatSalary(job.salary_min, job.salary_max, job.currency);
  return (
    <article className="rounded-xl border border-slate-200 bg-white p-5 shadow-sm">
      <div className="flex items-start gap-4">
        <div className={`flex h-16 w-16 shrink-0 flex-col items-center justify-center rounded-full border-4 ${band.ring}`} aria-label={`Match score ${Math.round(match.score)} out of 100`}>
          <span className="text-lg font-bold leading-none">{Math.round(match.score)}</span>
        </div>
        <div className="min-w-0 flex-1">
          <h3 className="text-lg font-semibold">
            <Link to={`/jobs/${job.id}`} className="hover:text-indigo-700">{job.title}</Link>
          </h3>
          <p className="text-sm text-slate-600">{job.company} · {job.location}{job.remote && job.location !== 'Remote' ? ' · Remote OK' : ''}</p>
          <p className="mt-0.5 text-xs text-slate-500">
            <span className={`font-semibold ${band.text}`}>{band.label}</span>
            {' · '}{capitalize(job.level)} · {job.type}{salary ? ` · ${salary}` : ''}
          </p>
        </div>
      </div>

      <div className="mt-3 flex flex-wrap gap-1.5">
        {match.matched_skills.map((s) => <Chip key={s} tone="green" title="You have this">✓ {s}</Chip>)}
        {match.missing_skills.map((s) => <Chip key={s} tone="amber" title="Required, but not on your resume">+ {s}</Chip>)}
      </div>

      <p className="mt-3 text-sm text-slate-700">{match.reasons[0]}</p>
      <button className="mt-2 text-sm text-indigo-700 hover:underline" onClick={() => setOpen(!open)} aria-expanded={open}>
        {open ? 'Hide details' : 'Why this score?'}
      </button>
      {open && (
        <div className="mt-3 space-y-3 border-t border-slate-100 pt-3">
          <div className="space-y-1">
            {MODALITY_ORDER.map((k) => <Meter key={k} label={COMPONENT_LABELS[k]} value={match.components[k]} color={band.bar} />)}
          </div>
          <ul className="list-disc space-y-1 pl-5 text-sm text-slate-700">{match.reasons.map((r) => <li key={r}>{r}</li>)}</ul>
          <Link className="inline-block text-sm font-medium text-indigo-700 hover:underline" to={`/jobs/${job.id}`}>See the skill gap and learning plan →</Link>
        </div>
      )}
    </article>
  );
}

export function Roadmap({ steps }) {
  if (!steps?.length) return <p className="text-sm text-green-700">You already have everything this role requires.</p>;
  return (
    <ol className="space-y-1.5">
      {steps.map((s) => (
        <li key={s.skill} className="flex items-start gap-2 text-sm">
          <span className="mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-indigo-100 text-xs font-semibold text-indigo-700">{s.order}</span>
          <span>
            <span className="font-medium">{s.skill}</span>
            {s.is_prerequisite && <span className="ml-1 text-xs text-slate-500">(needed first)</span>}
            <span className="ml-2 text-xs text-slate-500">{s.category_label}{s.demand ? ` · in ${s.demand} jobs` : ''}</span>
          </span>
        </li>
      ))}
    </ol>
  );
}

function RoleCard({ role }) {
  return (
    <div className="rounded-lg border border-slate-200 p-4">
      <div className="flex flex-wrap items-baseline justify-between gap-2">
        <h4 className="font-semibold">{role.title}</h4>
        <span className="text-xs text-slate-500">{role.family_label} · {role.years[0]}–{role.years[1]} yrs</span>
      </div>
      <p className="text-sm text-slate-600">{role.blurb}</p>
      <div className="mt-2"><Meter label={readinessBand(role.readiness)} value={role.readiness} color={role.readiness >= 0.6 ? 'bg-green-500' : 'bg-amber-500'} /></div>
      {role.missing_core.length > 0 && (
        <details className="mt-3">
          <summary className="cursor-pointer text-sm font-medium text-indigo-700">Learning plan ({role.missing_core.length} core skill{role.missing_core.length === 1 ? '' : 's'} to add)</summary>
          <div className="mt-2"><Roadmap steps={role.roadmap} /></div>
        </details>
      )}
    </div>
  );
}

export function CareerPaths({ careers }) {
  const { fit_now: fit, next_steps: next } = careers;
  return (
    <Card>
      <h2 className="text-lg font-semibold">Career paths</h2>
      <div className="mt-3 grid gap-6 md:grid-cols-2">
        <div>
          <h3 className="mb-2 text-sm font-medium text-slate-700">Roles that fit you now</h3>
          {fit.length ? <div className="space-y-3">{fit.map((r) => <RoleCard key={r.id} role={r} />)}</div>
            : <p className="text-sm text-slate-600">No role is a close fit yet. Add more skills to your resume, or start with the plans on the right.</p>}
        </div>
        <div>
          <h3 className="mb-2 text-sm font-medium text-slate-700">Realistic next steps</h3>
          {next.length ? <div className="space-y-3">{next.map((r) => <RoleCard key={r.id} role={r} />)}</div>
            : <p className="text-sm text-slate-600">No next steps to suggest.</p>}
        </div>
      </div>
    </Card>
  );
}
