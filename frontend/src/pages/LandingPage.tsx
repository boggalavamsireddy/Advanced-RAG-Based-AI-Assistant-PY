import { Link } from 'react-router-dom';
import {
  ArrowRight,
  Briefcase,
  CheckCircle2,
  Compass,
  FileBarChart2,
  FileText,
  FolderKanban,
  ShieldCheck,
  Sparkles,
  Target,
} from 'lucide-react';
import { useAuth } from '../context/AuthContext';

const CAPABILITIES = [
  {
    icon: FileText,
    title: 'Resume Intelligence & ATS Diagnostics',
    desc: 'Upload PDF or DOCX resumes, extract structured career history, correct parsed details, and inspect heuristic ATS readability and weak-verb signals.',
  },
  {
    icon: Briefcase,
    title: 'Job Intelligence & Multi-Role Comparison',
    desc: 'Parse pasted job descriptions into required skills, preferred skills, qualifications, and experience thresholds — then compare opportunities side by side.',
  },
  {
    icon: Target,
    title: 'Explainable Career Match Engine',
    desc: 'Inspect a transparent 6-dimension scoring breakdown backed by real resume evidence, partial skill transfers, missing gaps, and explicit limitations.',
  },
  {
    icon: Sparkles,
    title: 'Truth-Grounded AI Career Mentor',
    desc: 'Strengthen existing bullet points without invented claims, generate phased learning roadmaps, and practice interview answers against STAR rubrics.',
  },
  {
    icon: FolderKanban,
    title: 'Career Application Control',
    desc: 'Track companies, statuses, interview dates, and conversion analytics in one structured pipeline linked directly to your resumes and saved roles.',
  },
  {
    icon: FileBarChart2,
    title: 'Report Intelligence & Privacy',
    desc: 'Export real multi-section PDF reports for resumes, matches, and skill gaps, or download and purge your full account data at any time.',
  },
];

export function LandingPage() {
  const { user } = useAuth();

  return (
    <div className="min-h-screen bg-slate-50 text-slate-900 flex flex-col">
      <header className="bg-white/90 backdrop-blur border-b border-slate-200 sticky top-0 z-20">
        <div className="max-w-6xl mx-auto px-5 py-4 flex items-center justify-between">
          <div className="flex items-center gap-2.5">
            <div className="h-9 w-9 rounded-lg bg-slate-900 text-white flex items-center justify-center">
              <Compass className="h-5 w-5" />
            </div>
            <div>
              <span className="font-display font-bold text-lg tracking-tight text-slate-900 block leading-none">
                NEXUS AI
              </span>
              <span className="text-[11px] text-slate-500">Intelligent Career Operating System</span>
            </div>
          </div>

          <div className="flex items-center gap-3">
            {user ? (
              <Link to="/dashboard" className="nexus-btn-primary">
                Open Command Center <ArrowRight className="h-4 w-4" />
              </Link>
            ) : (
              <>
                <Link to="/login" className="nexus-btn-secondary">
                  Sign in
                </Link>
                <Link to="/register" className="nexus-btn-primary">
                  Create account
                </Link>
              </>
            )}
          </div>
        </div>
      </header>

      <main className="flex-1">
        <section className="max-w-6xl mx-auto px-5 pt-16 pb-14">
          <div className="max-w-3xl">
            <div className="inline-flex items-center gap-2 rounded-full border border-slate-200 bg-white px-3.5 py-1 text-xs font-medium text-slate-700 shadow-xs mb-6">
              <ShieldCheck className="h-3.5 w-3.5 text-blue-600" />
              Explainable Career Intelligence • Deterministic Fallback Included
            </div>
            <h1 className="text-4xl sm:text-5xl font-extrabold tracking-tight text-slate-900 leading-[1.12]">
              Your Career. Your Intelligence. Your Next Move.
            </h1>
            <p className="text-lg text-slate-600 mt-5 leading-relaxed">
              NEXUS AI unifies resume parsing, ATS quality diagnostics, job requirement extraction,
              explainable match scoring, interview preparation, and application pipeline control inside
              one private, verifiable workspace.
            </p>
            <div className="flex flex-wrap items-center gap-3.5 mt-8">
              <Link to={user ? '/dashboard' : '/register'} className="nexus-btn-accent px-6 py-3 text-base">
                {user ? 'Go to Dashboard' : 'Launch Your Workspace'}
                <ArrowRight className="h-4 w-4" />
              </Link>
              <Link to="/login" className="nexus-btn-secondary px-6 py-3 text-base">
                Sign in to Existing Account
              </Link>
            </div>
            <div className="mt-7 flex flex-wrap gap-x-6 gap-y-2 text-xs text-slate-500">
              <span className="inline-flex items-center gap-1.5">
                <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600" /> No fabricated resume claims
              </span>
              <span className="inline-flex items-center gap-1.5">
                <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600" /> Works with or without an external LLM key
              </span>
              <span className="inline-flex items-center gap-1.5">
                <CheckCircle2 className="h-3.5 w-3.5 text-emerald-600" /> Full JSON data export & PDF reports
              </span>
            </div>
          </div>
        </section>

        <section className="max-w-6xl mx-auto px-5 pb-20">
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-5">
            {CAPABILITIES.map(({ icon: Icon, title, desc }) => (
              <div key={title} className="nexus-card p-6 flex flex-col justify-between">
                <div>
                  <div className="h-10 w-10 rounded-lg bg-slate-100 text-slate-800 flex items-center justify-center mb-4">
                    <Icon className="h-5 w-5" />
                  </div>
                  <h2 className="text-base font-bold text-slate-900">{title}</h2>
                  <p className="text-sm text-slate-600 mt-2 leading-relaxed">{desc}</p>
                </div>
              </div>
            ))}
          </div>
        </section>
      </main>

      <footer className="border-t border-slate-200 bg-white py-6">
        <div className="max-w-6xl mx-auto px-5 flex flex-col sm:flex-row items-center justify-between gap-3 text-xs text-slate-500">
          <span>NEXUS AI — The Intelligent Career Operating System</span>
          <span>Analytical career decision-support. Scores never guarantee hiring outcomes.</span>
        </div>
      </footer>
    </div>
  );
}
