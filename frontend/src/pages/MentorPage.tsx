import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { MessageSquareCode, Sparkles, Trash2 } from 'lucide-react';
import { api, ApiError } from '../lib/api';
import { AlertBanner, EmptyState, MethodBadge, PageHeader } from '../components/ui';

const CATEGORIES = [
  { id: 'bullet_improvement', label: 'Resume Bullet Strengthening' },
  { id: 'skill_roadmap', label: 'Skill Acquisition Roadmap' },
  { id: 'interview_prep', label: 'Job-Specific Interview Questions' },
  { id: 'project_idea', label: 'Gap-Closing Project Ideas' },
  { id: 'general_guidance', label: 'Career Strategy Guidance' },
];

export function MentorPage() {
  const qc = useQueryClient();
  const [resumeId, setResumeId] = useState('');
  const [jobId, setJobId] = useState('');
  const [category, setCategory] = useState('skill_roadmap');
  const [focusNotes, setFocusNotes] = useState('');
  const [errorMsg, setErrorMsg] = useState<string | null>(null);

  // Interview Answer Practice state
  const [question, setQuestion] = useState(
    'Tell me about a technically challenging system or feature you designed and how you evaluated trade-offs.'
  );
  const [userAnswer, setUserAnswer] = useState('');
  const [practiceFeedback, setPracticeFeedback] = useState<{
    evaluation: {
      clarity_score: number;
      structure_feedback: string;
      strengths: string[];
      improvements: string[];
      follow_up_tip: string;
    };
    generation_method: string;
  } | null>(null);

  const { data: resumes = [] } = useQuery({ queryKey: ['resumes'], queryFn: api.listResumes });
  const { data: jobs = [] } = useQuery({ queryKey: ['jobs'], queryFn: () => api.listJobs() });
  const { data: recommendations = [] } = useQuery({
    queryKey: ['recommendations'],
    queryFn: api.listRecommendations,
  });

  const generateMutation = useMutation({
    mutationFn: () =>
      api.createRecommendation({
        resume_id: resumeId || undefined,
        job_id: jobId || undefined,
        category,
        focus_notes: focusNotes.trim() || undefined,
      }),
    onSuccess: () => {
      setErrorMsg(null);
      setFocusNotes('');
      qc.invalidateQueries({ queryKey: ['recommendations'] });
      qc.invalidateQueries({ queryKey: ['dashboard-summary'] });
    },
    onError: (err) => {
      setErrorMsg(err instanceof ApiError ? err.message : 'Unable to generate guidance.');
    },
  });

  const practiceMutation = useMutation({
    mutationFn: () =>
      api.practiceAnswer({
        question,
        user_answer: userAnswer,
        job_id: jobId || undefined,
        resume_id: resumeId || undefined,
      }),
    onSuccess: (res) => {
      setErrorMsg(null);
      setPracticeFeedback(res);
    },
    onError: (err) => {
      setErrorMsg(err instanceof ApiError ? err.message : 'Unable to evaluate answer.');
    },
  });

  const deleteMutation = useMutation({
    mutationFn: api.deleteRecommendation,
    onSuccess: () => qc.invalidateQueries({ queryKey: ['recommendations'] }),
  });

  return (
    <div>
      <PageHeader
        title="AI Career Mentor"
        subtitle="Personalized career guidance, truthful bullet improvements, learning roadmaps, and interview practice"
      />

      {errorMsg && (
        <div className="mb-5">
          <AlertBanner type="error" message={errorMsg} onDismiss={() => setErrorMsg(null)} />
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 mb-6">
        <div className="lg:col-span-5 nexus-card p-5 space-y-4">
          <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
            <Sparkles className="h-4 w-4 text-blue-600" /> Generate Career Guidance
          </h2>

          <div>
            <label htmlFor="mentor-category" className="block text-xs font-medium text-slate-700 mb-1">
              Guidance Module
            </label>
            <select
              id="mentor-category"
              className="nexus-input"
              value={category}
              onChange={(e) => setCategory(e.target.value)}
            >
              {CATEGORIES.map((c) => (
                <option key={c.id} value={c.id}>
                  {c.label}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label htmlFor="mentor-resume" className="block text-xs font-medium text-slate-700 mb-1">
              Resume Context (optional)
            </label>
            <select
              id="mentor-resume"
              className="nexus-input"
              value={resumeId}
              onChange={(e) => setResumeId(e.target.value)}
            >
              <option value="">Use general profile</option>
              {resumes.map((r) => (
                <option key={r.id} value={r.id}>
                  {r.filename}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label htmlFor="mentor-job" className="block text-xs font-medium text-slate-700 mb-1">
              Target Job Context (optional)
            </label>
            <select
              id="mentor-job"
              className="nexus-input"
              value={jobId}
              onChange={(e) => setJobId(e.target.value)}
            >
              <option value="">General career readiness</option>
              {jobs.map((j) => (
                <option key={j.id} value={j.id}>
                  {j.title} — {j.company}
                </option>
              ))}
            </select>
          </div>

          <div>
            <label htmlFor="mentor-notes" className="block text-xs font-medium text-slate-700 mb-1">
              Specific Focus Notes (optional)
            </label>
            <textarea
              id="mentor-notes"
              rows={3}
              className="nexus-input"
              placeholder="e.g., Focus on backend system design or transitioning into ML..."
              value={focusNotes}
              onChange={(e) => setFocusNotes(e.target.value)}
            />
          </div>

          <button
            type="button"
            onClick={() => generateMutation.mutate()}
            disabled={generateMutation.isPending}
            className="nexus-btn-primary w-full"
          >
            {generateMutation.isPending ? 'Generating...' : 'Generate Recommendations'}
          </button>
        </div>

        <div className="lg:col-span-7 nexus-card p-5 space-y-4">
          <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
            <MessageSquareCode className="h-4 w-4 text-slate-700" /> Interview Answer Practice Lab
          </h2>
          <div>
            <label htmlFor="practice-q" className="block text-xs font-medium text-slate-700 mb-1">
              Interview Question
            </label>
            <input
              id="practice-q"
              className="nexus-input"
              value={question}
              onChange={(e) => setQuestion(e.target.value)}
            />
          </div>
          <div>
            <label htmlFor="practice-a" className="block text-xs font-medium text-slate-700 mb-1">
              Your Draft Answer (STAR format recommended)
            </label>
            <textarea
              id="practice-a"
              rows={4}
              className="nexus-input"
              placeholder="Write your real Situation, Task, Action, and Result..."
              value={userAnswer}
              onChange={(e) => setUserAnswer(e.target.value)}
            />
          </div>
          <button
            type="button"
            disabled={userAnswer.trim().length < 10 || practiceMutation.isPending}
            onClick={() => practiceMutation.mutate()}
            className="nexus-btn-accent"
          >
            {practiceMutation.isPending ? 'Evaluating...' : 'Evaluate Draft Answer'}
          </button>

          {practiceFeedback && (
            <div className="rounded-xl border border-slate-200 bg-slate-50 p-4 space-y-3 mt-3">
              <div className="flex items-center justify-between">
                <span className="text-sm font-bold text-slate-900">
                  Clarity & Structure Score: {practiceFeedback.evaluation.clarity_score}/100
                </span>
                <MethodBadge method={practiceFeedback.generation_method} />
              </div>
              <p className="text-xs text-slate-700">
                {practiceFeedback.evaluation.structure_feedback}
              </p>
              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3 text-xs">
                <div>
                  <p className="font-semibold text-emerald-800 mb-1">Strengths</p>
                  <ul className="list-disc pl-4 space-y-1 text-slate-700">
                    {practiceFeedback.evaluation.strengths.map((s, i) => (
                      <li key={i}>{s}</li>
                    ))}
                  </ul>
                </div>
                <div>
                  <p className="font-semibold text-amber-800 mb-1">Improvements</p>
                  <ul className="list-disc pl-4 space-y-1 text-slate-700">
                    {practiceFeedback.evaluation.improvements.map((imp, i) => (
                      <li key={i}>{imp}</li>
                    ))}
                  </ul>
                </div>
              </div>
              <p className="text-xs text-slate-600 italic">
                Tip: {practiceFeedback.evaluation.follow_up_tip}
              </p>
            </div>
          )}
        </div>
      </div>

      <h2 className="text-lg font-bold text-slate-900 mb-4">
        Saved Mentor Sessions ({recommendations.length})
      </h2>

      {recommendations.length === 0 ? (
        <EmptyState
          icon={<Sparkles className="h-5 w-5" />}
          title="No mentor recommendations generated yet"
          description="Choose a guidance module above to generate roadmaps, bullet improvements, or interview prep grounded in your saved profile."
        />
      ) : (
        <div className="space-y-4">
          {recommendations.map((rec) => (
            <div key={rec.id} className="nexus-card p-5">
              <div className="flex items-start justify-between gap-4 pb-3 border-b border-slate-100">
                <div>
                  <div className="flex items-center gap-2 flex-wrap">
                    <h3 className="text-base font-bold text-slate-900">{rec.title}</h3>
                    <MethodBadge method={rec.generation_method} />
                  </div>
                  <p className="text-xs text-slate-500 mt-1">
                    {new Date(rec.created_at).toLocaleString()} • {rec.content.summary}
                  </p>
                </div>
                <button
                  type="button"
                  onClick={() => deleteMutation.mutate(rec.id)}
                  className="p-1.5 text-slate-400 hover:text-red-600"
                  aria-label="Delete recommendation"
                >
                  <Trash2 className="h-4 w-4" />
                </button>
              </div>

              <div className="mt-4 grid grid-cols-1 md:grid-cols-2 gap-3">
                {(rec.content.items || []).map((item, idx) => (
                  <div key={idx} className="rounded-lg border border-slate-200 bg-slate-50/70 p-3.5 text-xs space-y-1">
                    {Object.entries(item).map(([key, val]) => (
                      <div key={key}>
                        <span className="font-semibold uppercase tracking-wider text-slate-500">
                          {key.replace(/_/g, ' ')}:{' '}
                        </span>
                        <span className="text-slate-800">
                          {Array.isArray(val) ? val.join(', ') : String(val ?? '')}
                        </span>
                      </div>
                    ))}
                  </div>
                ))}
              </div>
              {rec.content.integrity_note && (
                <p className="text-[11px] text-slate-500 mt-3">{rec.content.integrity_note}</p>
              )}
            </div>
          ))}
        </div>
      )}
    </div>
  );
}
