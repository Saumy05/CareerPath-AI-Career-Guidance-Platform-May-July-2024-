import { useRef, useState } from 'react';
import { btn, inputClass } from './ui.jsx';

const ACCEPT = '.pdf,.docx,.txt,.md';

export function ResumeInput({ value, onChange, maxMb = 2, maxChars = 30000 }) {
  const [mode, setMode] = useState(value.file ? 'upload' : 'paste');
  const [dragging, setDragging] = useState(false);
  const input = useRef(null);

  const setFile = (file) => file && onChange({ file, text: '' });

  return (
    <div>
      <div role="tablist" aria-label="How to provide your resume" className="mb-3 inline-flex rounded-lg border border-slate-300 p-0.5 text-sm">
        {[['paste', 'Paste text'], ['upload', 'Upload file']].map(([id, label]) => (
          <button key={id} role="tab" aria-selected={mode === id} onClick={() => setMode(id)}
            className={`rounded-md px-3 py-1.5 ${mode === id ? 'bg-indigo-600 text-white' : 'text-slate-700'}`}>{label}</button>
        ))}
      </div>

      {mode === 'paste' ? (
        <div>
          <label htmlFor="resume-text" className="sr-only">Resume text</label>
          <textarea id="resume-text" rows={12} maxLength={maxChars} value={value.text} className={inputClass}
            placeholder="Paste your resume here: experience with dates, skills, education…"
            onChange={(e) => onChange({ file: null, text: e.target.value })} />
          <p className="mt-1 text-xs text-slate-500">{value.text.length.toLocaleString()} / {maxChars.toLocaleString()} characters</p>
        </div>
      ) : (
        <div
          onDragOver={(e) => { e.preventDefault(); setDragging(true); }}
          onDragLeave={() => setDragging(false)}
          onDrop={(e) => { e.preventDefault(); setDragging(false); setFile(e.dataTransfer.files[0]); }}
          className={`rounded-xl border-2 border-dashed p-8 text-center ${dragging ? 'border-indigo-500 bg-indigo-50' : 'border-slate-300'}`}
        >
          {value.file ? (
            <p className="font-medium">{value.file.name} <span className="text-slate-500">({Math.max(1, Math.round(value.file.size / 1024))} KB)</span></p>
          ) : (
            <p className="text-slate-600">Drop a PDF, DOCX or TXT file here, or</p>
          )}
          <div className="mt-3 flex justify-center gap-2">
            <button type="button" className={btn.secondary} onClick={() => input.current.click()}>{value.file ? 'Choose another file' : 'Choose a file'}</button>
            {value.file && <button type="button" className={btn.secondary} onClick={() => onChange({ file: null, text: '' })}>Remove</button>}
          </div>
          <input ref={input} type="file" accept={ACCEPT} hidden onChange={(e) => setFile(e.target.files[0])} />
          <p className="mt-3 text-xs text-slate-500">Up to {maxMb} MB. Scanned images are not supported: paste the text instead.</p>
        </div>
      )}
    </div>
  );
}

const TYPE_OPTIONS = ['full-time', 'part-time', 'contract'];
const LEVEL_OPTIONS = ['junior', 'mid', 'senior', 'lead'];

const toggle = (list, v) => (list.includes(v) ? list.filter((x) => x !== v) : [...list, v]);

export function FilterBar({ filters, onChange, families = [] }) {
  const set = (patch) => onChange({ ...filters, ...patch });
  return (
    <fieldset className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
      <legend className="sr-only">Job filters</legend>
      <div>
        <label htmlFor="f-location" className="block text-sm font-medium text-slate-700">Location</label>
        <input id="f-location" className={inputClass} placeholder="e.g. Berlin" value={filters.location} onChange={(e) => set({ location: e.target.value })} />
      </div>
      <div>
        <label htmlFor="f-salary" className="block text-sm font-medium text-slate-700">Minimum salary (per year)</label>
        <input id="f-salary" type="number" min="0" step="1000" className={inputClass} value={filters.salaryMin} onChange={(e) => set({ salaryMin: e.target.value })} />
      </div>
      <div>
        <label htmlFor="f-family" className="block text-sm font-medium text-slate-700">Career area</label>
        <select id="f-family" className={inputClass} value={filters.family} onChange={(e) => set({ family: e.target.value })}>
          <option value="">Any</option>
          {families.map((f) => <option key={f.id} value={f.id}>{f.label}</option>)}
        </select>
      </div>
      <div>
        <p className="text-sm font-medium text-slate-700">Job type</p>
        <div className="mt-1 flex flex-wrap gap-3 text-sm">
          {TYPE_OPTIONS.map((t) => <label key={t} className="flex items-center gap-1"><input type="checkbox" checked={filters.types.includes(t)} onChange={() => set({ types: toggle(filters.types, t) })} /> {t}</label>)}
        </div>
      </div>
      <div>
        <p className="text-sm font-medium text-slate-700">Level</p>
        <div className="mt-1 flex flex-wrap gap-3 text-sm">
          {LEVEL_OPTIONS.map((l) => <label key={l} className="flex items-center gap-1"><input type="checkbox" checked={filters.levels.includes(l)} onChange={() => set({ levels: toggle(filters.levels, l) })} /> {l}</label>)}
        </div>
      </div>
      <label className="flex items-center gap-2 self-end text-sm">
        <input type="checkbox" checked={filters.remoteOnly} onChange={(e) => set({ remoteOnly: e.target.checked })} /> Remote jobs only
      </label>
    </fieldset>
  );
}
