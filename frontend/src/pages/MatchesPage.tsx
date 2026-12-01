import { useEffect, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { AlertCircle, CheckCircle2, Info, Target, Trash2 } from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { api, ApiError } from '../lib/api';
import type { MatchAnalysis } from '../types';
import { AlertBanner, EmptyState, MethodBadge, PageHeader } from '../components/ui';

export function MatchesPage() {
  const qc = useQueryClient();
  const [resumeId, setResumeId] = useState('');
  const [jobId, setJobId] = useState('');
  const [activeMatch, setActiveMatch] = useState<MatchAnalysis | null>(null);
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  const { data: resumes = [] } = useQuery({ queryKey: ['resumes'], queryFn: api.listResumes });
  const { data: jobs = [] } = useQuery({ queryKey: ['jobs'], queryFn: () => api.listJobs() });
  const { data: matches = [] } = useQuery({ queryKey: ['matches'], queryFn: api.listMatches });

  useEffect(() => {
    if (!resumeId && resumes.length > 0) setResumeId(resumes[0].id);
  }, [resumes, resumeId]);

  useEffect(() => {
    if (!jobId && jobs.length > 0) setJobId(jobs[0].id);
  }, [jobs, jobId]);

  useEffect(() => {
    if (!activeMatch && matches.length > 0) setActiveMatch(matches[0]);
  }, [matches, activeMatch]);

  const matchMutation = useMutation({
    mutationFn: () => api.createMatch({ resume_id: resumeId, job_id: jobId }),
    onSuccess: (created) => {
      setErrorMsg(null);
      setActiveMatch(created);
      qc.invalidateQueries({ queryKey: ['matches'] });
      qc.invalidateQueries({ queryKey: ['dashboard-summary'] });
    },
    onError: (err) => {
      setErrorMsg(err instanceof ApiError ? err.message : 'Unable to compute match.');
    },
  });

  const deleteMutation = useMutation({
    mutationFn: api.deleteMatch,
    onSuccess: (_res, id) => {
      if (activeMatch?.id === id) setActiveMatch(null);
      qc.invalidateQueries({ queryKey: ['matches'] });
      qc.invalidateQueries({ queryKey: ['dashboard-summary'] });
    },
  });

  const breakdownChartData = activeMatch
    ? [
        { metric: 'Tech Skills', score: activeMatch.breakdown.technical_skill_coverage },
        { metric: 'Preferred', score: activeMatch.breakdown.preferred_skill_coverage },
        { metric: 'Experience', score: activeMatch.breakdown.relevant_experience },
        { metric: 'Projects', score: activeMatch.breakdown.project_relevance },
        { metric: 'Education', score: activeMatch.breakdown.education_requirements },
        { metric: 'Keywords', score: activeMatch.breakdown.keyword_coverage },
      ]
    : [];

  return (
    <div>
      <PageHeader
        title="Career Match Intelligence"
        subtitle="Explainable compatibility evaluation comparing resume evidence against saved job requirements"
      />

      {errorMsg && (
        <div className="mb-5">
          <AlertBanner type="error" message={errorMsg} onDismiss={() => setErrorMsg(null)} />
        </div>
      )}

      <div className="nexus-card p-5 mb-6">
        <div className="grid grid-cols-1 md:grid-cols-12 gap-4 items-end">
          <div className="md:col-span-5">
            <label htmlFor="match-resume" className="block text-xs font-medium text-slate-700 mb-1">
              Select Resume
            </label>
            <select
              id="match-resume"
              className="nexus-input"
              value={resumeId}
              onChange={(e) => setResumeId(e.target.value)}
            >
              {resumes.length === 0 && <option value="">No resumes uploaded</option>}
              {resumes.map((r) => (
                <option key={r.id} value={r.id}>
                  {r.filename} {r.is_primary ? '(Primary)' : ''}
                </option>
              ))}
            </select>
          </div>

          <div className="md:col-span-5">
            <label htmlFor="match-job" className="block text-xs font-medium text-slate-700 mb-1">
              Select Target Job
            </label>
            <select
              id="match-job"
              className="nexus-input"
              value={jobId}
              onChange={(e) => setJobId(e.target.value)}
            >
              {jobs.length === 0 && <option value="">No jobs saved</option>}
              {jobs.map((j) => (
                <option key={j.id} value={j.id}>
                  {j.title} — {j.company}
                </option>
              ))}
            </select>
          </div>

          <div className="md:col-span-2">
            <button
              type="button"
              disabled={!resumeId || !jobId || matchMutation.isPending}
              onClick={() => matchMutation.mutate()}
              className="nexus-btn-accent w-full"
            >
              <Target className="h-4 w-4" />
              {matchMutation.isPending ? 'Scoring...' : 'Calculate Match'}
            </button>
          </div>
        </div>
      </div>

      {!activeMatch ? (
        <EmptyState
          icon={<Target className="h-6 w-6" />}
          title="No match analysis selected"
          description="Select a resume and a saved job above, then click Calculate Match to inspect skill coverage, evidence, and gap recommendations."
        />
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          <div className="lg:col-span-8 space-y-5">
            <div className="nexus-card p-6">
              <div className="flex flex-wrap items-center justify-between gap-4 pb-4 border-b border-slate-100">
                <div>
                  <div className="flex items-center gap-2">
                    <h2 className="text-lg font-bold text-slate-900">
                      {activeMatch.job_title} • {activeMatch.job_company}
                    </h2>
                    <MethodBadge method={activeMatch.analysis_method} />
                  </div>
                  <p className="text-xs text-slate-500 mt-1">
                    Resume: {activeMatch.resume_filename} • Evaluated{' '}
                    {new Date(activeMatch.created_at).toLocaleString()}
                  </p>
                </div>

                <div className="text-right">
                  <span className="text-xs uppercase tracking-wider text-slate-500 block">
                    Compatibility Estimate
                  </span>
                  <span className="text-3xl font-extrabold text-blue-600 font-display">
                    {activeMatch.overall_score}%
                  </span>
                </div>
              </div>

              <div className="h-60 mt-5">
                <ResponsiveContainer width="100%" height="100%">
                  <BarChart data={breakdownChartData}>
                    <CartesianGrid strokeDasharray="3 3" stroke="#E2E8F0" />
                    <XAxis dataKey="metric" tick={{ fontSize: 12 }} />
                    <YAxis domain={[0, 100]} tick={{ fontSize: 12 }} />
                    <Tooltip />
                    <Bar dataKey="score" fill="#2563EB" radius={[6, 6, 0, 0]} />
                  </BarChart>
                </ResponsiveContainer>
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-4 mt-5">
                <div className="rounded-lg border border-emerald-200 bg-emerald-50/50 p-4">
                  <h3 className="text-xs font-bold uppercase tracking-wider text-emerald-800 flex items-center gap-1.5 mb-2">
                    <CheckCircle2 className="h-3.5 w-3.5" /> Matched Skills ({activeMatch.matched_skills.length})
                  </h3>
                  <div className="flex flex-wrap gap-1.5">
                    {activeMatch.matched_skills.length > 0 ? (
                      activeMatch.matched_skills.map((s) => (
                        <span
                          key={s}
                          className="nexus-badge bg-white border border-emerald-200 text-emerald-800"
                        >
                          {s}
                        </span>
                      ))
                    ) : (
                      <span className="text-xs text-slate-500">None directly matched</span>
                    )}
                  </div>
                </div>

                <div className="rounded-lg border border-rose-200 bg-rose-50/50 p-4">
                  <h3 className="text-xs font-bold uppercase tracking-wider text-rose-800 flex items-center gap-1.5 mb-2">
                    <AlertCircle className="h-3.5 w-3.5" /> Missing Skills ({activeMatch.missing_skills.length})
                  </h3>
                  <div className="flex flex-wrap gap-1.5">
                    {activeMatch.missing_skills.length > 0 ? (
                      activeMatch.missing_skills.map((s) => (
                        <span
                          key={s}
                          className="nexus-badge bg-white border border-rose-200 text-rose-800"
                        >
                          {s}
                        </span>
                      ))
                    ) : (
                      <span className="text-xs text-emerald-700">No missing required skills</span>
                    )}
                  </div>
                </div>
              </div>

              {activeMatch.partial_matches.length > 0 && (
                <div className="mt-4">
                  <h3 className="text-sm font-bold text-slate-900 mb-2">Partial / Transferable Matches</h3>
                  <div className="space-y-2">
                    {activeMatch.partial_matches.map((pm, idx) => (
                      <div
                        key={idx}
                        className="rounded-lg border border-amber-200 bg-amber-50 px-3.5 py-2 text-xs text-amber-900"
                      >
                        <strong>{pm.required_skill}</strong> partially covered via{' '}
                        <strong>{pm.matched_via}</strong> — {pm.reason}
                      </div>
                    ))}
                  </div>
                </div>
              )}

              {activeMatch.supporting_evidence.length > 0 && (
                <div className="mt-5">
                  <h3 className="text-sm font-bold text-slate-900 mb-2">Supporting Resume Evidence</h3>
                  <div className="space-y-2">
                    {activeMatch.supporting_evidence.map((ev, idx) => (
                      <div
                        key={idx}
                        className="rounded-lg border border-slate-200 bg-slate-50 px-3.5 py-2.5 text-xs"
                      >
                        <span className="font-semibold text-slate-800">{ev.criterion}: </span>
                        <span className="text-slate-600">{ev.evidence_snippet}</span>
                      </div>
                    ))}
                  </div>
                </div>
              )}

              <div className="mt-5">
                <h3 className="text-sm font-bold text-slate-900 mb-2">Improvement Recommendations</h3>
                <ul className="list-disc pl-5 space-y-1 text-sm text-slate-700">
                  {activeMatch.recommendations.map((rec, idx) => (
                    <li key={idx}>{rec}</li>
                  ))}
                </ul>
              </div>

              <div className="mt-5 rounded-lg border border-slate-200 bg-slate-50 p-3.5 text-xs text-slate-600 space-y-1">
                <p className="font-semibold text-slate-700 flex items-center gap-1.5">
                  <Info className="h-3.5 w-3.5" /> Scoring Limitations & Disclaimer
                </p>
                <p>{activeMatch.disclaimer}</p>
                <ul className="list-disc pl-5 pt-1 space-y-0.5 text-slate-500">
                  {activeMatch.limitations.map((lim, i) => (
                    <li key={i}>{lim}</li>
                  ))}
                </ul>
              </div>
            </div>
          </div>

          <div className="lg:col-span-4 nexus-card p-5 h-fit">
            <h3 className="text-sm font-bold text-slate-900 mb-3">
              Match History ({matches.length})
            </h3>
            <div className="space-y-2.5">
              {matches.map((m) => (
                <div
                  key={m.id}
                  className={`rounded-lg border p-3 flex items-center justify-between gap-2 ${
                    activeMatch?.id === m.id
                      ? 'border-blue-600 bg-blue-50/50'
                      : 'border-slate-200 hover:bg-slate-50'
                  }`}
                >
                  <button
                    type="button"
                    onClick={() => setActiveMatch(m)}
                    className="text-left min-w-0 flex-1"
                  >
                    <p className="text-sm font-semibold text-slate-900 truncate">
                      {m.job_title || 'Role'} ({m.overall_score}%)
                    </p>
                    <p className="text-xs text-slate-500 truncate">
                      {m.job_company} • {m.resume_filename}
                    </p>
                  </button>
                  <button
                    type="button"
                    onClick={() => deleteMutation.mutate(m.id)}
                    className="p-1 text-slate-400 hover:text-red-600"
                    aria-label="Delete match"
                  >
                    <Trash2 className="h-4 w-4" />
                  </button>
                </div>
              ))}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
