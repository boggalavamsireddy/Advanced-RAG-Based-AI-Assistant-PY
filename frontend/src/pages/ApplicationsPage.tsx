import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { useForm } from 'react-hook-form';
import { zodResolver } from '@hookform/resolvers/zod';
import { z } from 'zod';
import { FolderKanban, Plus, Search, Trash2 } from 'lucide-react';
import { api, ApiError } from '../lib/api';
import type { ApplicationStatus } from '../types';
import { AlertBanner, EmptyState, PageHeader, StatCard } from '../components/ui';

const STATUS_OPTIONS: ApplicationStatus[] = [
  'saved',
  'applied',
  'screening',
  'interview',
  'offer',
  'rejected',
  'withdrawn',
];

const appSchema = z.object({
  company: z.string().min(1, 'Company name is required.'),
  position: z.string().min(2, 'Position title is required.'),
  location: z.string().optional(),
  status: z.enum(['saved', 'applied', 'screening', 'interview', 'offer', 'rejected', 'withdrawn']),
  interview_date: z.string().optional(),
  salary_range: z.string().optional(),
  notes: z.string().optional(),
});

type AppForm = z.infer<typeof appSchema>;

export function ApplicationsPage() {
  const qc = useQueryClient();
  const [statusFilter, setStatusFilter] = useState('all');
  const [searchTerm, setSearchTerm] = useState('');
  const [feedback, setFeedback] = useState<{ type: 'success' | 'error'; text: string } | null>(
    null
  );

  const { data: applications = [], isLoading } = useQuery({
    queryKey: ['applications', statusFilter, searchTerm],
    queryFn: () =>
      api.listApplications({
        status: statusFilter,
        search: searchTerm.trim() || undefined,
      }),
  });

  const { data: analytics } = useQuery({
    queryKey: ['application-analytics'],
    queryFn: api.applicationAnalytics,
  });

  const {
    register,
    handleSubmit,
    reset,
    formState: { errors, isSubmitting },
  } = useForm<AppForm>({
    resolver: zodResolver(appSchema),
    defaultValues: { status: 'applied' },
  });

  const onSubmit = async (values: AppForm) => {
    setFeedback(null);
    try {
      await api.createApplication({
        ...values,
        interview_date: values.interview_date ? new Date(values.interview_date).toISOString() : undefined,
      });
      qc.invalidateQueries({ queryKey: ['applications'] });
      qc.invalidateQueries({ queryKey: ['application-analytics'] });
      qc.invalidateQueries({ queryKey: ['dashboard-summary'] });
      reset({ company: '', position: '', location: '', status: 'applied', interview_date: '', salary_range: '', notes: '' });
      setFeedback({ type: 'success', text: 'Application added to Career Application Control.' });
    } catch (err) {
      setFeedback({
        type: 'error',
        text: err instanceof ApiError ? err.message : 'Failed to create application.',
      });
    }
  };

  const statusMutation = useMutation({
    mutationFn: ({ id, status }: { id: string; status: ApplicationStatus }) =>
      api.updateApplication(id, { status }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['applications'] });
      qc.invalidateQueries({ queryKey: ['application-analytics'] });
      qc.invalidateQueries({ queryKey: ['dashboard-summary'] });
    },
  });

  const deleteMutation = useMutation({
    mutationFn: api.deleteApplication,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['applications'] });
      qc.invalidateQueries({ queryKey: ['application-analytics'] });
      qc.invalidateQueries({ queryKey: ['dashboard-summary'] });
    },
  });

  return (
    <div>
      <PageHeader
        title="Career Application Control"
        subtitle="Manage opportunities, interview dates, personal notes, and real pipeline conversion analytics"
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

      {analytics && (
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 mb-6">
          <StatCard
            label="Total Logged"
            value={analytics.total_applications}
            icon={<FolderKanban className="h-5 w-5" />}
          />
          <StatCard
            label="Response Rate"
            value={`${analytics.response_rate_pct}%`}
            hint="Of submitted applications"
            icon={<FolderKanban className="h-5 w-5 text-blue-600" />}
          />
          <StatCard
            label="Interview Rate"
            value={`${analytics.interview_rate_pct}%`}
            hint="Reached interview or offer"
            icon={<FolderKanban className="h-5 w-5 text-emerald-600" />}
          />
          <StatCard
            label="Upcoming Interviews"
            value={analytics.upcoming_interviews.length}
            icon={<FolderKanban className="h-5 w-5" />}
          />
        </div>
      )}

      <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
        <div className="lg:col-span-4 nexus-card p-5 h-fit">
          <h2 className="text-base font-bold text-slate-900 mb-4 flex items-center gap-2">
            <Plus className="h-4 w-4" /> Log New Application
          </h2>
          <form onSubmit={handleSubmit(onSubmit)} className="space-y-3" noValidate>
            <div>
              <label htmlFor="app-company" className="block text-xs font-medium text-slate-700 mb-1">
                Company *
              </label>
              <input id="app-company" className="nexus-input" placeholder="Stripe" {...register('company')} />
              {errors.company && <p className="text-xs text-red-600 mt-1">{errors.company.message}</p>}
            </div>

            <div>
              <label htmlFor="app-position" className="block text-xs font-medium text-slate-700 mb-1">
                Position *
              </label>
              <input
                id="app-position"
                className="nexus-input"
                placeholder="Platform Engineer"
                {...register('position')}
              />
              {errors.position && (
                <p className="text-xs text-red-600 mt-1">{errors.position.message}</p>
              )}
            </div>

            <div className="grid grid-cols-2 gap-3">
              <div>
                <label htmlFor="app-status" className="block text-xs font-medium text-slate-700 mb-1">
                  Status
                </label>
                <select id="app-status" className="nexus-input" {...register('status')}>
                  {STATUS_OPTIONS.map((st) => (
                    <option key={st} value={st}>
                      {st.charAt(0).toUpperCase() + st.slice(1)}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <label htmlFor="app-location" className="block text-xs font-medium text-slate-700 mb-1">
                  Location
                </label>
                <input id="app-location" className="nexus-input" placeholder="Remote" {...register('location')} />
              </div>
            </div>

            <div>
              <label htmlFor="app-interview" className="block text-xs font-medium text-slate-700 mb-1">
                Interview Date (optional)
              </label>
              <input
                id="app-interview"
                type="datetime-local"
                className="nexus-input"
                {...register('interview_date')}
              />
            </div>

            <div>
              <label htmlFor="app-notes" className="block text-xs font-medium text-slate-700 mb-1">
                Personal Notes
              </label>
              <textarea
                id="app-notes"
                rows={3}
                className="nexus-input"
                placeholder="Recruiter contact, referral context, prep items..."
                {...register('notes')}
              />
            </div>

            <button type="submit" disabled={isSubmitting} className="nexus-btn-primary w-full">
              {isSubmitting ? 'Saving...' : 'Add Application'}
            </button>
          </form>
        </div>

        <div className="lg:col-span-8 nexus-card p-5">
          <div className="flex flex-col sm:flex-row sm:items-center justify-between gap-3 mb-4">
            <div className="relative flex-1">
              <Search className="h-4 w-4 text-slate-400 absolute left-3 top-2.5" />
              <input
                type="search"
                className="nexus-input pl-9"
                placeholder="Search company, position, or location..."
                value={searchTerm}
                onChange={(e) => setSearchTerm(e.target.value)}
              />
            </div>
            <select
              className="nexus-input sm:w-44"
              value={statusFilter}
              onChange={(e) => setStatusFilter(e.target.value)}
              aria-label="Filter by status"
            >
              <option value="all">All statuses</option>
              {STATUS_OPTIONS.map((st) => (
                <option key={st} value={st}>
                  {st.charAt(0).toUpperCase() + st.slice(1)}
                </option>
              ))}
            </select>
          </div>

          {isLoading ? (
            <p className="text-sm text-slate-500">Loading applications...</p>
          ) : applications.length === 0 ? (
            <EmptyState
              icon={<FolderKanban className="h-5 w-5" />}
              title="No applications match this filter"
              description="Add your first application on the left or clear your search filter."
            />
          ) : (
            <div className="overflow-x-auto">
              <table className="w-full text-sm text-left border-collapse">
                <thead>
                  <tr className="border-b border-slate-200 text-xs uppercase text-slate-500">
                    <th className="py-2.5 pr-4">Role & Company</th>
                    <th className="py-2.5 pr-4">Status</th>
                    <th className="py-2.5 pr-4">Interview</th>
                    <th className="py-2.5 pr-4">Notes</th>
                    <th className="py-2.5 text-right">Actions</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-slate-100">
                  {applications.map((app) => (
                    <tr key={app.id}>
                      <td className="py-3 pr-4">
                        <p className="font-semibold text-slate-900">{app.position}</p>
                        <p className="text-xs text-slate-500">
                          {app.company} {app.location ? `• ${app.location}` : ''}
                        </p>
                      </td>
                      <td className="py-3 pr-4">
                        <select
                          aria-label={`Status for ${app.position}`}
                          value={app.status}
                          onChange={(e) =>
                            statusMutation.mutate({
                              id: app.id,
                              status: e.target.value as ApplicationStatus,
                            })
                          }
                          className="rounded-md border border-slate-300 bg-white px-2.5 py-1 text-xs font-medium text-slate-800"
                        >
                          {STATUS_OPTIONS.map((st) => (
                            <option key={st} value={st}>
                              {st.charAt(0).toUpperCase() + st.slice(1)}
                            </option>
                          ))}
                        </select>
                      </td>
                      <td className="py-3 pr-4 text-xs text-slate-600">
                        {app.interview_date
                          ? new Date(app.interview_date).toLocaleDateString()
                          : '—'}
                      </td>
                      <td className="py-3 pr-4 text-xs text-slate-600 max-w-xs truncate">
                        {app.notes || '—'}
                      </td>
                      <td className="py-3 text-right">
                        <button
                          type="button"
                          onClick={() => deleteMutation.mutate(app.id)}
                          className="p-1.5 text-slate-400 hover:text-red-600"
                          aria-label={`Delete ${app.position}`}
                        >
                          <Trash2 className="h-4 w-4" />
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          )}
        </div>
      </div>
    </div>
  );
}
