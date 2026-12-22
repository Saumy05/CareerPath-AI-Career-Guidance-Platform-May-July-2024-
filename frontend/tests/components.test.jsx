import { describe, expect, it } from 'vitest';
import { renderToString } from 'react-dom/server';
import { MemoryRouter } from 'react-router-dom';
import { FilterBar } from '../src/components/Inputs.jsx';
import { CareerPaths, MatchCard, ProfileCard, Roadmap } from '../src/components/Results.jsx';
import { Meter } from '../src/components/ui.jsx';
import { DEFAULT_FILTERS } from '../src/lib/api.js';

// React's server renderer separates adjacent text nodes with <!-- --> markers.
const render = (el) => renderToString(<MemoryRouter>{el}</MemoryRouter>).replaceAll('<!-- -->', '');

const match = {
  job: { id: 'job-007', title: 'Backend Developer', company: 'Orbital Labs', location: 'Berlin, Germany', remote: true, type: 'full-time', level: 'mid', salary_min: 70000, salary_max: 95000, currency: 'USD' },
  score: 86.4,
  components: { skills: 0.9, text: 0.7, title: 1.0, experience: 0.96 },
  matched_skills: ['node.js', 'express'], missing_skills: ['docker'], matched_nice: [],
  reasons: ['You have 2 of 3 required skills.', 'Your 5.6 years fit the range.'],
};

const profile = {
  skills: [
    { name: 'react', category: 'frontend', category_label: 'Frontend', mentions: 2 },
    { name: 'python', category: 'language', category_label: 'Languages', mentions: 1 },
  ],
  inferred_skills: ['javascript', 'html'], years: 4.5, education: "Bachelor's degree", seniority: 'mid',
  titles: ['Frontend Developer'], families: [{ family: 'frontend', label: 'Frontend engineering', score: 0.8 }], word_count: 200,
  warnings: ['No clear Experience section found.'],
};

describe('MatchCard', () => {
  it('shows score, band word, matched and missing skills and the first reason', () => {
    const html = render(<MatchCard match={match} />);
    expect(html).toContain('href="/jobs/job-007"');
    expect(html).toContain('Match score 86 out of 100');
    expect(html).toContain('Strong match');
    expect(html).toContain('✓ node.js');
    expect(html).toContain('+ docker');
    expect(html).toContain('You have 2 of 3 required skills.');
    expect(html).toContain('Mid · full-time · $70k – $95k');
    expect(html).toContain('Remote OK');
  });
  it('keeps the detail panel closed until asked, and offers an accessible toggle', () => {
    const html = render(<MatchCard match={match} />);
    expect(html).toContain('aria-expanded="false"');
    expect(html).not.toContain('Title fit');
  });
  it('escapes hostile text from the API', () => {
    const html = render(<MatchCard match={{ ...match, job: { ...match.job, title: '<img src=x onerror=alert(1)>' } }} />);
    expect(html).not.toContain('<img src=x');
    expect(html).toContain('&lt;img');
  });
});

describe('ProfileCard', () => {
  it('shows facts, grouped skills, implied skills and warnings', () => {
    const html = render(<ProfileCard profile={profile} />);
    expect(html).toContain('4.5 years');
    expect(html).toContain('Bachelor&#x27;s degree'); // the apostrophe is HTML-escaped
    expect(html).toContain('Frontend Developer');
    expect(html).toContain('Frontend');
    expect(html).toContain('Languages');
    expect(html).toContain('Implied by the skills above');
    expect(html).toContain('javascript');
    expect(html).toContain('No clear Experience section found.');
  });
  it('handles a sparse profile without crashing', () => {
    const html = render(<ProfileCard profile={{ ...profile, skills: [], inferred_skills: [], titles: [], education: null, families: [], warnings: [], years: 0 }} />);
    expect(html).toContain('No dated experience found');
    expect(html).toContain('Not found');
    expect(html).not.toContain('Implied by');
  });
});

describe('Roadmap and CareerPaths', () => {
  const steps = [
    { skill: 'javascript', order: 1, is_prerequisite: true, category_label: 'Languages', demand: 40 },
    { skill: 'react', order: 2, is_prerequisite: false, category_label: 'Frontend', demand: 25 },
  ];
  it('numbers the steps and marks prerequisites', () => {
    const html = render(<Roadmap steps={steps} />);
    expect(html.indexOf('javascript')).toBeLessThan(html.indexOf('react'));
    expect(html).toContain('(needed first)');
    expect(html).toContain('in 25 jobs');
  });
  it('congratulates when there is nothing left to learn', () => {
    expect(render(<Roadmap steps={[]} />)).toContain('already have everything');
  });
  it('renders both columns, and friendly empty states', () => {
    const role = { id: 'fe-mid', title: 'Frontend Developer', family_label: 'Frontend engineering', years: [2, 5], blurb: 'Own UI features.', readiness: 0.46, missing_core: ['typescript'], roadmap: steps };
    const html = render(<CareerPaths careers={{ fit_now: [], next_steps: [role] }} />);
    expect(html).toContain('No role is a close fit yet');
    expect(html).toContain('Frontend Developer');
    expect(html).toContain('Within reach');
    expect(html).toContain('Learning plan (1 core skill to add)');
    expect(render(<CareerPaths careers={{ fit_now: [], next_steps: [] }} />)).toContain('No next steps to suggest');
  });
});

describe('ui primitives', () => {
  it('exposes a meter with a numeric value, not just colour', () => {
    const html = render(<Meter label="Skills" value={0.9} />);
    expect(html).toContain('role="meter"');
    expect(html).toContain('aria-valuenow="90"');
    expect(html).toContain('90%');
  });
  it('labels every filter control', () => {
    const html = render(<FilterBar filters={DEFAULT_FILTERS} onChange={() => {}} families={[{ id: 'backend', label: 'Backend engineering' }]} />);
    for (const id of ['f-location', 'f-salary', 'f-family']) expect(html).toContain(`for="${id}"`);
    expect(html).toContain('Backend engineering');
    expect(html).toContain('Remote jobs only');
  });
});
