import { useState } from 'react';
import { Link } from 'react-router-dom';
import { useQuery } from '@tanstack/react-query';
import {
  Activity,
  ArrowRight,
  Briefcase,
  FileText,
  FolderKanban,
  Search,
  Sparkles,
  Target,
} from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { api } from '../lib/api';
import { useAuth } from '../context/AuthContext';
import { AlertBanner, EmptyState, PageHeader, SkeletonCard, StatCard } from '../components/ui';

export function DashboardPage() {
  const { user } = useAuth();
  const [searchTerm, setSearchTerm] = useState('');

  const { data, isLoading, error } = useQuery({
    queryKey: ['dashboard-summary', searchTerm],
    queryFn: () => api.dashboardSummary(searchTerm.trim() || undefined),
  });

  const appStatusData = data
    ? Object.entries(data.application_status_counts)
        .filter(([, count]) => count > 0)
        .map(([status, count]) => ({
          status: status.charAt(0).toUpperCase() + status.slice(1),
          count,
        }))
    : [];

  return (
    <div>
      <PageHeader
        title={`Command Center${user?.full_name ? ` — ${user.full_name}` : ''}`}
        subtitle={
          user?.target_role
            ? `Targeting: ${user.target_role} • All metrics derived directly from your saved records`
            : 'Real-time overview of your career readiness, skill coverage, and active pipeline'
        }
        actions={
          <div className="relative w-64">
            <Search className="h-4 w-4 text-slate-400 absolute left-3 top-2.5" />
            <input
              type="search"
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              placeholder="Filter matches & activity..."
              className="nexus-input pl-9"
              aria-label="Filter dashboard matches and activity"
            />
          </div>
        }
      />

      {error && (
        <div className="mb-6">
          <AlertBanner type="error" message="Unable to load dashboard summary." />
        </div>
      )}

      {isLoading || !data ? (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
          <SkeletonCard />
          <SkeletonCard />
          <SkeletonCard />
          <SkeletonCard />
        </div>
      ) : (
        <>
          <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
            <StatCard
              label="Career Readiness"
              value={`${data.career_readiness_score}%`}
              hint="Composite of resume, skills, match & pipeline"
              icon={<Sparkles className="h-5 w-5 text-blue-600" />}
            />
            <StatCard
              label="Resumes & ATS"
              value={data.resume_count}
              hint={
                data.primary_resume_ats_score !== null && data.primary_resume_ats_score !== undefined
                  ? `Primary est. ATS: ${data.primary_resume_ats_score}%`
                  : 'Upload a PDF/DOCX resume'
              }
              icon={<FileText className="h-5 w-5" />}
            />
            <StatCard
              label="Job Matches"
              value={data.match_analyses_count}
              hint={
                data.average_match_score !== null && data.average_match_score !== undefined
                  ? `Avg compatibility: ${data.average_match_score}%`
                  : `${data.saved_jobs_count} saved job(s)`
              }
              icon={<Target className="h-5 w-5" />}
            />
            <StatCard
              label="Applications"
              value={data.applications_count}
              hint={`${data.active_interviews_count} active interview(s) • ${data.total_skills_tracked} skills`}
              icon={<FolderKanban className="h-5 w-5" />}
            />
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-3 gap-6 mb-6">
            <div className="nexus-card p-5 lg:col-span-2">
              <div className="flex items-center justify-between mb-4">
                <div>
                  <h2 className="text-base font-bold text-slate-900">Skill Coverage by Category</h2>
                  <p className="text-xs text-slate-500">
                    Derived from your verified resume skill inventory ({data.total_skills_tracked} total)
                  </p>
                </div>
                <Link to="/resumes" className="text-xs font-semibold text-blue-600 hover:text-blue-700">
                  Manage skills →
                </Link>
              </div>
              {data.skill_coverage_top.length === 0 ? (
                <div className="py-10 text-center text-sm text-slate-500">
                  No skills tracked yet. Upload or edit a resume to populate category coverage.
                </div>
              ) : (
                <div className="h-60">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={data.skill_coverage_top}>
                      <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                      <XAxis dataKey="category" tick={{ fontSize: 12, fill: '#475569' }} />
                      <YAxis allowDecimals={false} tick={{ fontSize: 12, fill: '#475569' }} />
                      <Tooltip />
                      <Bar dataKey="count" fill="#2563EB" radius={[6, 6, 0, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              )}
            </div>

            <div className="nexus-card p-5 flex flex-col justify-between">
              <div>
                <h2 className="text-base font-bold text-slate-900">Next Recommended Actions</h2>
                <p className="text-xs text-slate-500 mb-4">Based on current workspace gaps</p>
                <ul className="space-y-3">
                  {data.action_recommendations.map((rec, i) => (
                    <li
                      key={i}
                      className="rounded-lg bg-slate-50 border border-slate-200/80 p-3 text-sm text-slate-700"
                    >
                      {rec}
                    </li>
                  ))}
                </ul>
              </div>
              <div className="mt-5 pt-4 border-t border-slate-100 flex flex-wrap gap-2">
                <Link to="/resumes" className="nexus-btn-secondary text-xs px-3 py-1.5">
                  Upload Resume
                </Link>
                <Link to="/jobs" className="nexus-btn-secondary text-xs px-3 py-1.5">
                  Add Job
                </Link>
                <Link to="/matches" className="nexus-btn-primary text-xs px-3 py-1.5">
                  Run Match <ArrowRight className="h-3.5 w-3.5" />
                </Link>
              </div>
            </div>
          </div>

          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6 mb-6">
            <div className="nexus-card p-5">
              <div className="flex items-center justify-between mb-4">
                <h2 className="text-base font-bold text-slate-900">Recent Career Matches</h2>
                <Link to="/matches" className="text-xs font-semibold text-blue-600 hover:text-blue-700">
                  View all →
                </Link>
              </div>
              {data.recent_matches.length === 0 ? (
                <EmptyState
                  icon={<Target className="h-5 w-5" />}
                  title="No match analyses yet"
                  description="Compare a saved resume against a saved job description to inspect matched and missing skills."
                  action={
                    <Link to="/matches" className="nexus-btn-primary text-xs">
                      Run Match Analysis
                    </Link>
                  }
                />
              ) : (
                <div className="space-y-3">
                  {data.recent_matches.map((m) => (
                    <div
                      key={m.id}
                      className="rounded-lg border border-slate-200 p-3.5 flex items-center justify-between gap-3"
                    >
                      <div className="min-w-0">
                        <p className="text-sm font-semibold text-slate-900 truncate">
                          {m.job_title || 'Job'} {m.job_company ? `• ${m.job_company}` : ''}
                        </p>
                        <p className="text-xs text-slate-500 truncate mt-0.5">
                          Resume: {m.resume_filename || 'Unknown'} • {m.matched_skills.length} matched,{' '}
                          {m.missing_skills.length} missing
                        </p>
                      </div>
                      <span className="shrink-0 rounded-full bg-blue-50 text-blue-700 border border-blue-200 px-3 py-1 text-xs font-bold">
                        {m.overall_score}%
                      </span>
                    </div>
                  ))}
                </div>
              )}
            </div>

            <div className="nexus-card p-5">
              <div className="flex items-center justify-between mb-4">
                <h2 className="text-base font-bold text-slate-900">Application Pipeline Status</h2>
                <Link to="/applications" className="text-xs font-semibold text-blue-600 hover:text-blue-700">
                  Manage pipeline →
                </Link>
              </div>
              {appStatusData.length === 0 ? (
                <EmptyState
                  icon={<Briefcase className="h-5 w-5" />}
                  title="No applications logged"
                  description="Add job applications to track statuses, interviews, and response conversion."
                  action={
                    <Link to="/applications" className="nexus-btn-primary text-xs">
                      Add Application
                    </Link>
                  }
                />
              ) : (
                <div className="h-56">
                  <ResponsiveContainer width="100%" height="100%">
                    <BarChart data={appStatusData} layout="vertical">
                      <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                      <XAxis type="number" allowDecimals={false} tick={{ fontSize: 12 }} />
                      <YAxis dataKey="status" type="category" width={90} tick={{ fontSize: 12 }} />
                      <Tooltip />
                      <Bar dataKey="count" fill="#0F172A" radius={[0, 6, 6, 0]} />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              )}
            </div>
          </div>

          <div className="nexus-card p-5">
            <div className="flex items-center gap-2 mb-4">
              <Activity className="h-4 w-4 text-slate-600" />
              <h2 className="text-base font-bold text-slate-900">Recent Workspace Activity</h2>
            </div>
            {data.recent_activities.length === 0 ? (
              <p className="text-sm text-slate-500">No matching recent activity found.</p>
            ) : (
              <div className="divide-y divide-slate-100">
                {data.recent_activities.map((act) => (
                  <div key={act.id} className="py-2.5 flex items-center justify-between gap-4 text-sm">
                    <span className="text-slate-700">{act.description}</span>
                    <span className="text-xs text-slate-400 shrink-0">
                      {new Date(act.created_at).toLocaleString()}
                    </span>
                  </div>
                ))}
              </div>
            )}
          </div>
        </>
      )}
    </div>
  );
}
