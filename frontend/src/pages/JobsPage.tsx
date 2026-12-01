import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { Briefcase, GitCompare, Plus, Save, Trash2 } from 'lucide-react';
import { api, ApiError } from '../lib/api';
import type { JobCompareResponse, JobDescription } from '../types';
import { AlertBanner, EmptyState, MethodBadge, PageHeader } from '../components/ui';

const jobSchema = z.object({
  title: z.string().min(2, 'Job title is required.'),
  company: z.string().min(1, 'Company name is required.'),
  location: z.string().optional(),
  employment_type: z.string().optional(),
  raw_text: z.string().min(30, 'Paste at least 30 characters of the job description.'),
});

type JobForm = z.infer<typeof jobSchema>;

export function JobsPage() {
  const qc = useQueryClient();
  const [selectedJob, setSelectedJob] = useState<JobDescription | null>(null);
  const [compareIds, setCompareIds] = useState<string[]>([]);
  const [compareResult, setCompareResult] = useState<JobCompareResponse | null>(null);
  const [reqSkillsEdit, setReqSkillsEdit] = useState('');
  const [prefSkillsEdit, setPrefSkillsEdit] = useState('');
  const [feedback, setFeedback] = useState<{ type: 'success' | 'error'; text: string } | null>(
    null
  );

  const { data: jobs = [], isLoading } = useQuery({
    queryKey: ['jobs'],
    queryFn: () => api.listJobs(),
  });

  const { data: resumes = [] } = useQuery({
    queryKey: ['resumes'],
    queryFn: api.listResumes,
  });

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<JobForm>({
    resolver: zodResolver(jobSchema),
    defaultValues: { employment_type: 'Full-time' },
  });

  const createJob = async (values: JobForm) => {
    setFeedback(null);
    try {
      const created = await api.createJob(values);
      qc.invalidateQueries({ queryKey: ['jobs'] });
      qc.invalidateQueries({ queryKey: ['dashboard-summary'] });
      setSelectedJob(created);
      setReqSkillsEdit(created.required_skills.join(', '));
      setPrefSkillsEdit(created.preferred_skills.join(', '));
      reset({ title: '', company: '', location: '', employment_type: 'Full-time', raw_text: '' });
      setFeedback({
        type: 'success',
        text: `Analyzed and saved '${created.title}' (${created.required_skills.length} required skills extracted).`,
      });
    } catch (err) {
      setFeedback({
        type: 'error',
        text: err instanceof ApiError ? err.message : 'Failed to parse job description.',
      });
    }
  };

  const updateMutation = useMutation({
    mutationFn: () => {
      if (!selectedJob) throw new Error('No job selected');
      return api.updateJob(selectedJob.id, {
        required_skills: reqSkillsEdit
          .split(',')
          .map((s) => s.trim())
          .filter(Boolean),
        preferred_skills: prefSkillsEdit
          .split(',')
          .map((s) => s.trim())
          .filter(Boolean),
      });
    },
    onSuccess: (updated) => {
      setSelectedJob(updated);
      qc.invalidateQueries({ queryKey: ['jobs'] });
      setFeedback({ type: 'success', text: 'Updated job requirements.' });
    },
  });

  const deleteMutation = useMutation({
    mutationFn: api.deleteJob,
    onSuccess: (_res, deletedId) => {
      if (selectedJob?.id === deletedId) setSelectedJob(null);
      setCompareIds((prev) => prev.filter((id) => id !== deletedId));
      qc.invalidateQueries({ queryKey: ['jobs'] });
      qc.invalidateQueries({ queryKey: ['dashboard-summary'] });
    },
  });

  const compareMutation = useMutation({
    mutationFn: () =>
      api.compareJobs({
        job_ids: compareIds,
        resume_id: resumes.find((r) => r.is_primary)?.id || resumes[0]?.id,
      }),
    onSuccess: (res) => setCompareResult(res),
    onError: (err) =>
      setFeedback({
        type: 'error',
        text: err instanceof ApiError ? err.message : 'Comparison failed.',
      }),
  });

  const toggleCompare = (id: string) => {
    setCompareIds((prev) =>
      prev.includes(id) ? prev.filter((x) => x !== id) : prev.length < 4 ? [...prev, id] : prev
    );
  };

  const selectJob = (job: JobDescription) => {
    setSelectedJob(job);
    setReqSkillsEdit(job.required_skills.join(', '));
    setPrefSkillsEdit(job.preferred_skills.join(', '));
  };

  return (
    <div>
      <PageHeader
        title="Job Intelligence Engine"
        subtitle="Paste job descriptions to extract structured requirements, edit skill targets, and compare roles side by side"
        actions={
          compareIds.length >= 2 ? (
            <button
              type="button"
              onClick={() => compareMutation.mutate()}
              className="nexus-btn-accent"
            >
              <GitCompare className="h-4 w-4" />
              Compare Selected ({compareIds.length})
            </button>
          ) : undefined
        }
      />

      {feedback && (
        <div className="mb-5">
          <AlertBanner
            type={feedback.type}
            message={feedback.text}
            onDismiss={() => setFeedback(null)}
          />
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6 mb-6">
        {/* Add Job Form */}
        <div className="lg:col-span-5 nexus-card p-5">
          <h2 className="text-base font-bold text-slate-900 mb-4 flex items-center gap-2">
            <Plus className="h-4 w-4" /> Analyze & Save Job Description
          </h2>
          <form onSubmit={handleSubmit(createJob)} className="space-y-3.5" noValidate>
            <div>
              <label htmlFor="job-title" className="block text-xs font-medium text-slate-700 mb-1">
                Job Title *
              </label>
              <input
                id="job-title"
                className="nexus-input"
                placeholder="Senior Backend Engineer"
                {...register('title')}
              />
              {errors.title && <p className="text-xs text-red-600 mt-1">{errors.title.message}</p>}
            </div>

            <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
              <div>
                <label htmlFor="job-company" className="block text-xs font-medium text-slate-700 mb-1">
                  Company *
                </label>
                <input
                  id="job-company"
                  className="nexus-input"
                  placeholder="Acme Cloud"
                  {...register('company')}
                />
                {errors.company && (
                  <p className="text-xs text-red-600 mt-1">{errors.company.message}</p>
                )}
              </div>
              <div>
                <label htmlFor="job-location" className="block text-xs font-medium text-slate-700 mb-1">
                  Location
                </label>
                <input
                  id="job-location"
                  className="nexus-input"
                  placeholder="Remote / Hybrid"
                  {...register('location')}
                />
              </div>
            </div>

            <div>
              <label htmlFor="job-raw" className="block text-xs font-medium text-slate-700 mb-1">
                Job Description Text *
              </label>
              <textarea
                id="job-raw"
                rows={7}
                className="nexus-input"
                placeholder="Paste responsibilities, required skills, preferred skills, and qualifications..."
                {...register('raw_text')}
              />
              {errors.raw_text && (
                <p className="text-xs text-red-600 mt-1">{errors.raw_text.message}</p>
              )}
            </div>

            <button type="submit" disabled={isSubmitting} className="nexus-btn-primary w-full">
              {isSubmitting ? 'Parsing requirements...' : 'Analyze & Save Job'}
            </button>
          </form>
        </div>

        {/* Saved Jobs & Inspector */}
        <div className="lg:col-span-7 space-y-5">
          <div className="nexus-card p-5">
            <div className="flex items-center justify-between mb-3">
              <h2 className="text-base font-bold text-slate-900">Saved Jobs ({jobs.length})</h2>
              <span className="text-xs text-slate-500">Select 2–4 checkboxes to compare</span>
            </div>

            {isLoading ? (
              <p className="text-sm text-slate-500">Loading saved jobs...</p>
            ) : jobs.length === 0 ? (
              <EmptyState
                icon={<Briefcase className="h-5 w-5" />}
                title="No saved jobs yet"
                description="Paste a job description on the left to extract responsibilities, skills, and experience criteria."
              />
            ) : (
              <div className="space-y-2.5 max-h-72 overflow-y-auto pr-1">
                {jobs.map((job) => (
                  <div
                    key={job.id}
                    className={`rounded-lg border p-3 flex items-center justify-between gap-3 transition ${
                      selectedJob?.id === job.id
                        ? 'border-blue-600 bg-blue-50/40'
                        : 'border-slate-200 hover:bg-slate-50'
                    }`}
                  >
                    <div className="flex items-center gap-3 min-w-0">
                      <input
                        type="checkbox"
                        checked={compareIds.includes(job.id)}
                        onChange={() => toggleCompare(job.id)}
                        aria-label={`Compare ${job.title}`}
                        className="h-4 w-4 rounded border-slate-300 text-blue-600"
                      />
                      <button
                        type="button"
                        onClick={() => selectJob(job)}
                        className="text-left min-w-0"
                      >
                        <p className="text-sm font-semibold text-slate-900 truncate">{job.title}</p>
                        <p className="text-xs text-slate-500 truncate">
                          {job.company} • {job.required_skills.length} required skills •{' '}
                          {job.experience_level || 'Mid-Level'}
                        </p>
                      </button>
                    </div>
                    <button
                      type="button"
                      onClick={() => deleteMutation.mutate(job.id)}
                      className="p-1.5 text-slate-400 hover:text-red-600 rounded"
                      aria-label={`Delete ${job.title}`}
                    >
                      <Trash2 className="h-4 w-4" />
                    </button>
                  </div>
                ))}
              </div>
            )}
          </div>

          {selectedJob && (
            <div className="nexus-card p-5 space-y-4">
              <div className="flex items-center justify-between flex-wrap gap-2">
                <div>
                  <h3 className="text-base font-bold text-slate-900">
                    {selectedJob.title} — {selectedJob.company}
                  </h3>
                  <p className="text-xs text-slate-500">
                    Level: {selectedJob.experience_level || 'Unspecified'} • Min Years:{' '}
                    {selectedJob.experience_years_min ?? 'Not specified'}
                  </p>
                </div>
                <MethodBadge method={selectedJob.extraction_method} />
              </div>

              <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
                <div>
                  <label className="block text-xs font-medium text-slate-600 mb-1">
                    Required Skills (editable, comma-separated)
                  </label>
                  <input
                    className="nexus-input text-xs"
                    value={reqSkillsEdit}
                    onChange={(e) => setReqSkillsEdit(e.target.value)}
                  />
                </div>
                <div>
                  <label className="block text-xs font-medium text-slate-600 mb-1">
                    Preferred Skills (editable, comma-separated)
                  </label>
                  <input
                    className="nexus-input text-xs"
                    value={prefSkillsEdit}
                    onChange={(e) => setPrefSkillsEdit(e.target.value)}
                  />
                </div>
              </div>

              {selectedJob.responsibilities.length > 0 && (
                <div>
                  <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-500 mb-1.5">
                    Extracted Responsibilities
                  </h4>
                  <ul className="list-disc pl-5 text-sm text-slate-700 space-y-1">
                    {selectedJob.responsibilities.slice(0, 6).map((r, i) => (
                      <li key={i}>{r}</li>
                    ))}
                  </ul>
                </div>
              )}

              {selectedJob.qualifications.length > 0 && (
                <div>
                  <h4 className="text-xs font-semibold uppercase tracking-wider text-slate-500 mb-1.5">
                    Extracted Qualifications
                  </h4>
                  <ul className="list-disc pl-5 text-sm text-slate-700 space-y-1">
                    {selectedJob.qualifications.map((q, i) => (
                      <li key={i}>{q}</li>
                    ))}
                  </ul>
                </div>
              )}

              <div className="flex justify-end">
                <button
                  type="button"
                  onClick={() => updateMutation.mutate()}
                  disabled={updateMutation.isPending}
                  className="nexus-btn-secondary text-xs"
                >
                  <Save className="h-3.5 w-3.5" /> Save Requirement Edits
                </button>
              </div>
            </div>
          )}
        </div>
      </div>

      {compareResult && (
        <div className="nexus-card p-6">
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-base font-bold text-slate-900">Side-by-Side Job Comparison</h2>
            <button
              type="button"
              onClick={() => setCompareResult(null)}
              className="text-xs text-slate-500 hover:text-slate-800"
            >
              Close comparison
            </button>
          </div>
          {compareResult.common_required_skills.length > 0 && (
            <p className="text-xs text-slate-600 mb-4">
              <strong>Common Required Skills Across Selected Roles:</strong>{' '}
              {compareResult.common_required_skills.join(', ')}
            </p>
          )}
          <div className="overflow-x-auto">
            <table className="w-full text-sm text-left border-collapse">
              <thead>
                <tr className="border-b border-slate-200 text-xs uppercase text-slate-500">
                  <th className="py-2 pr-4">Role / Company</th>
                  <th className="py-2 pr-4">Level & Min Years</th>
                  <th className="py-2 pr-4">Est. Skill Fit</th>
                  <th className="py-2 pr-4">Matched Skills</th>
                  <th className="py-2">Missing Skills</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {compareResult.jobs.map((item) => (
                  <tr key={item.job.id}>
                    <td className="py-3 pr-4 font-semibold text-slate-900">
                      {item.job.title}
                      <div className="text-xs font-normal text-slate-500">{item.job.company}</div>
                    </td>
                    <td className="py-3 pr-4 text-slate-700">
                      {item.job.experience_level || 'N/A'} ({item.job.experience_years_min ?? '—'} yrs)
                    </td>
                    <td className="py-3 pr-4 font-bold text-blue-700">
                      {item.estimated_fit_score !== null && item.estimated_fit_score !== undefined
                        ? `${item.estimated_fit_score}%`
                        : 'Upload resume'}
                    </td>
                    <td className="py-3 pr-4 text-xs text-emerald-700">
                      {item.shared_skills_with_resume.join(', ') || '—'}
                    </td>
                    <td className="py-3 text-xs text-rose-700">
                      {item.missing_skills_from_resume.join(', ') || 'None'}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </div>
      )}
    </div>
  );
}
