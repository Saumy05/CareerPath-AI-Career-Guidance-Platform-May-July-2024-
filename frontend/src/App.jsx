import { Link, NavLink, Route, Routes } from 'react-router-dom';
import AnalyzePage from './pages/AnalyzePage.jsx';
import { AccuracyPage, BrowsePage, JobDetailPage } from './pages/OtherPages.jsx';

const linkClass = ({ isActive }) =>
  `rounded-md px-3 py-1.5 text-sm font-medium ${isActive ? 'bg-indigo-100 text-indigo-800' : 'text-slate-700 hover:bg-slate-100'}`;

export default function App() {
  return (
    <>
      <a href="#main" className="sr-only focus:not-sr-only focus:absolute focus:left-2 focus:top-2 focus:rounded focus:bg-white focus:p-2">Skip to content</a>
      <header className="border-b border-slate-200 bg-white">
        <nav aria-label="Main" className="mx-auto flex max-w-5xl flex-wrap items-center gap-2 px-4 py-3">
          <Link to="/" className="mr-4 text-lg font-bold text-indigo-700">CareerPath AI</Link>
          <NavLink to="/" end className={linkClass}>My resume</NavLink>
          <NavLink to="/jobs" className={linkClass}>Browse jobs</NavLink>
          <NavLink to="/accuracy" className={linkClass}>How accurate is it?</NavLink>
        </nav>
      </header>
      <main id="main" className="mx-auto max-w-5xl px-4 py-8">
        <Routes>
          <Route index element={<AnalyzePage />} />
          <Route path="jobs" element={<BrowsePage />} />
          <Route path="jobs/:id" element={<JobDetailPage />} />
          <Route path="accuracy" element={<AccuracyPage />} />
          <Route path="*" element={<p className="py-20 text-center text-slate-600">Page not found. <Link className="text-indigo-700 underline" to="/">Back to start</Link></p>} />
        </Routes>
      </main>
      <footer className="mx-auto max-w-5xl px-4 pb-8 text-center text-xs text-slate-500">
        Job listings are synthetic demo data. Match scores are estimates, not guarantees.
      </footer>
    </>
  );
}
