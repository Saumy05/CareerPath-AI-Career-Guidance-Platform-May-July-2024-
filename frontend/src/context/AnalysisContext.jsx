import { createContext, useContext, useMemo, useState } from 'react';

const KEY = 'careerpath.analysis';
const AnalysisContext = createContext(null);

function load() {
  try {
    const raw = sessionStorage.getItem(KEY);
    return raw ? JSON.parse(raw) : null;
  } catch {
    return null;
  }
}

/**
 * Holds the latest analysis for this browser tab. It lives in sessionStorage only, so it disappears
 * when the tab closes and is never sent anywhere except back to the user's own backend.
 */
export function AnalysisProvider({ children }) {
  const [analysis, setAnalysisState] = useState(load);

  const value = useMemo(() => ({
    analysis,
    setAnalysis: (next) => {
      setAnalysisState(next);
      try {
        if (next) sessionStorage.setItem(KEY, JSON.stringify(next));
        else sessionStorage.removeItem(KEY);
      } catch { /* storage unavailable or full */ }
    },
  }), [analysis]);

  return <AnalysisContext.Provider value={value}>{children}</AnalysisContext.Provider>;
}

export const useAnalysis = () => useContext(AnalysisContext);

/** Every skill the person has: named on the resume plus implied (React implies JavaScript). */
export const allSkills = (analysis) =>
  analysis ? [...analysis.profile.skills.map((s) => s.name), ...(analysis.profile.inferred_skills ?? [])] : [];
