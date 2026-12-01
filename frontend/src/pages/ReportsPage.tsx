import { useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Download, FileBarChart2, Plus, Trash2 } from 'lucide-react';
import { api, ApiError } from '../lib/api';
import { AlertBanner, EmptyState, PageHeader } from '../components/ui';

const REPORT_TYPES = [
  { id: 'resume_analysis', label: 'Resume Analysis & ATS Report' },
  { id: 'job_match', label: 'Job Matching & Evidence Report' },
  { id: 'skill_gap', label: 'Skill Coverage & Gap Report' },
  { id: 'career_recommendations', label: 'Career Mentor Recommendations Report' },
];

export function ReportsPage() {
  const qc = useQueryClient();
  const [reportType, setReportType] = useState('resume_analysis');
  const [customTitle, setCustomTitle] = useState('');
  const [feedback, setFeedback] = useState<{ type: 'success' | 'error'; text: string } | null>(
    null
  );

  const { data: reports = [], isLoading } = useQuery({
    queryKey: ['reports'],
    queryFn: api.listReports,
  });

  const generateMutation = useMutation({
    mutationFn: () =>
      api.createReport({
        report_type: reportType,
        title: customTitle.trim() || undefined,
      }),
    onSuccess: (created) => {
      setCustomTitle('');
      qc.invalidateQueries({ queryKey: ['reports'] });
      setFeedback({ type: 'success', text: `Generated PDF report '${created.title}'.` });
    },
    onError: (err) => {
      setFeedback({
        type: 'error',
        text: err instanceof ApiError ? err.message : 'Unable to generate report.',
      });
    },
  });

  const deleteMutation = useMutation({
    mutationFn: api.deleteReport,
    onSuccess: () => qc.invalidateQueries({ queryKey: ['reports'] }),
  });

  const handleDownload = async (id: string, title: string) => {
    try {
      const blob = await api.downloadReportBlob(id);
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `${title.replace(/[^a-zA-Z0-9_-]/g, '_').slice(0, 60)}.pdf`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
    } catch (err) {
      setFeedback({
        type: 'error',
        text: err instanceof ApiError ? err.message : 'Failed to download PDF.',
      });
    }
  };

  return (
    <div>
      <PageHeader
        title="Report Intelligence"
        subtitle="Generate and download formatted PDF career dossiers for resumes, matches, skill gaps, and mentor plans"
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

      <div className="nexus-card p-5 mb-6">
        <div className="grid grid-cols-1 md:grid-cols-12 gap-4 items-end">
          <div className="md:col-span-5">
            <label htmlFor="rep-type" className="block text-xs font-medium text-slate-700 mb-1">
              Report Type
            </label>
            <select
              id="rep-type"
              className="nexus-input"
              value={reportType}
              onChange={(e) => setReportType(e.target.value)}
            >
              {REPORT_TYPES.map((rt) => (
                <option key={rt.id} value={rt.id}>
                  {rt.label}
                </option>
              ))}
            </select>
          </div>
          <div className="md:col-span-5">
            <label htmlFor="rep-title" className="block text-xs font-medium text-slate-700 mb-1">
              Custom Report Title (optional)
            </label>
            <input
              id="rep-title"
              className="nexus-input"
              placeholder="Q4 Target Role Dossier"
              value={customTitle}
              onChange={(e) => setCustomTitle(e.target.value)}
            />
          </div>
          <div className="md:col-span-2">
            <button
              type="button"
              onClick={() => generateMutation.mutate()}
              disabled={generateMutation.isPending}
              className="nexus-btn-accent w-full"
            >
              <Plus className="h-4 w-4" />
              {generateMutation.isPending ? 'Building...' : 'Generate PDF'}
            </button>
          </div>
        </div>
      </div>

      {isLoading ? (
        <p className="text-sm text-slate-500">Loading report history...</p>
      ) : reports.length === 0 ? (
        <EmptyState
          icon={<FileBarChart2 className="h-6 w-6" />}
          title="No PDF reports generated yet"
          description="Select a report type above to compile a structured PDF summary from your live workspace data."
        />
      ) : (
        <div className="nexus-card overflow-hidden">
          <table className="w-full text-sm text-left border-collapse">
            <thead>
              <tr className="bg-slate-50 border-b border-slate-200 text-xs uppercase text-slate-500">
                <th className="py-3 px-4">Report Title</th>
                <th className="py-3 px-4">Type</th>
                <th className="py-3 px-4">Size</th>
                <th className="py-3 px-4">Generated</th>
                <th className="py-3 px-4 text-right">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-slate-100">
              {reports.map((rep) => (
                <tr key={rep.id}>
                  <td className="py-3 px-4 font-semibold text-slate-900">{rep.title}</td>
                  <td className="py-3 px-4 text-xs text-slate-600">
                    {rep.report_type.replace(/_/g, ' ')}
                  </td>
                  <td className="py-3 px-4 text-xs text-slate-600">
                    {(rep.file_size_bytes / 1024).toFixed(1)} KB
                  </td>
                  <td className="py-3 px-4 text-xs text-slate-500">
                    {new Date(rep.created_at).toLocaleString()}
                  </td>
                  <td className="py-3 px-4 text-right space-x-2">
                    <button
                      type="button"
                      onClick={() => handleDownload(rep.id, rep.title)}
                      className="nexus-btn-secondary text-xs px-3 py-1.5 inline-flex"
                    >
                      <Download className="h-3.5 w-3.5" /> Download PDF
                    </button>
                    <button
                      type="button"
                      onClick={() => deleteMutation.mutate(rep.id)}
                      className="p-1.5 text-slate-400 hover:text-red-600 align-middle"
                      aria-label="Delete report"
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
  );
}
