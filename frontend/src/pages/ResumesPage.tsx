import React, { useEffect, useState } from 'react';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import {
  AlertTriangle,
  CheckCircle2,
  FileText,
  Save,
  ShieldAlert,
  Star,
  Trash2,
  UploadCloud,
} from 'lucide-react';
import { api, ApiError } from '../lib/api';
import type { ResumeDetail, ResumeExtraction } from '../types';
import { AlertBanner, EmptyState, MethodBadge, PageHeader } from '../components/ui';

export function ResumesPage() {
  const qc = useQueryClient();
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [activeTab, setActiveTab] = useState<'profile' | 'ats' | 'raw'>('profile');
  const [feedback, setFeedback] = useState<{ type: 'success' | 'error'; text: string } | null>(
    null
  );
  const [draft, setDraft] = useState<ResumeExtraction | null>(null);
  const [skillsInput, setSkillsInput] = useState('');
  const [certsInput, setCertsInput] = useState('');

  const { data: resumes = [], isLoading } = useQuery({
    queryKey: ['resumes'],
    queryFn: api.listResumes,
  });

  useEffect(() => {
    if (!selectedId && resumes.length > 0) {
      setSelectedId(resumes[0].id);
    } else if (selectedId && resumes.length > 0 && !resumes.some((r) => r.id === selectedId)) {
      setSelectedId(resumes[0].id);
    } else if (resumes.length === 0) {
      setSelectedId(null);
    }
  }, [resumes, selectedId]);

  const { data: detail } = useQuery<ResumeDetail>({
    queryKey: ['resume-detail', selectedId],
    queryFn: () => api.getResume(selectedId!),
    enabled: Boolean(selectedId),
  });

  useEffect(() => {
    if (detail?.extraction) {
      setDraft(detail.extraction);
      setSkillsInput(detail.extraction.skills.join(', '));
      setCertsInput(detail.extraction.certifications.join(', '));
    } else {
      setDraft(null);
      setSkillsInput('');
      setCertsInput('');
    }
  }, [detail]);

  const uploadMutation = useMutation({
    mutationFn: api.uploadResume,
    onSuccess: (created) => {
      qc.invalidateQueries({ queryKey: ['resumes'] });
      qc.invalidateQueries({ queryKey: ['dashboard-summary'] });
      setSelectedId(created.id);
      setFeedback({
        type: 'success',
        text:
          created.extraction_status === 'scanned_or_empty'
            ? `Uploaded '${created.filename}' with low selectable text warning. You can review or enter details manually below.`
            : `Successfully parsed '${created.filename}' and extracted ${created.extraction?.skills.length ?? 0} skills.`,
      });
    },
    onError: (err) => {
      setFeedback({
        type: 'error',
        text: err instanceof ApiError ? err.message : 'Resume upload failed.',
      });
    },
  });

  const saveMutation = useMutation({
    mutationFn: async () => {
      if (!selectedId || !draft) return;
      const skills = skillsInput
        .split(',')
        .map((s) => s.trim())
        .filter(Boolean);
      const certifications = certsInput
        .split(',')
        .map((s) => s.trim())
        .filter(Boolean);
      return api.updateResumeExtraction(selectedId, {
        personal_info: draft.personal_info,
        summary: draft.summary || '',
        education: draft.education,
        experience: draft.experience,
        projects: draft.projects,
        skills,
        certifications,
      });
    },
    onSuccess: (updated) => {
      if (updated) {
        qc.setQueryData(['resume-detail', updated.id], updated);
      }
      qc.invalidateQueries({ queryKey: ['resumes'] });
      qc.invalidateQueries({ queryKey: ['dashboard-summary'] });
      setFeedback({ type: 'success', text: 'Saved corrected resume profile and refreshed ATS metrics.' });
    },
    onError: (err) => {
      setFeedback({
        type: 'error',
        text: err instanceof ApiError ? err.message : 'Failed to save changes.',
      });
    },
  });

  const primaryMutation = useMutation({
    mutationFn: api.setPrimaryResume,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['resumes'] });
      qc.invalidateQueries({ queryKey: ['resume-detail', selectedId] });
      qc.invalidateQueries({ queryKey: ['dashboard-summary'] });
      setFeedback({ type: 'success', text: 'Updated primary active resume.' });
    },
  });

  const deleteMutation = useMutation({
    mutationFn: api.deleteResume,
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['resumes'] });
      qc.invalidateQueries({ queryKey: ['dashboard-summary'] });
      setFeedback({ type: 'success', text: 'Resume permanently deleted.' });
    },
  });

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      setFeedback(null);
      uploadMutation.mutate(file);
      e.target.value = '';
    }
  };

  return (
    <div>
      <PageHeader
        title="Resume Intelligence & ATS Quality"
        subtitle="Upload PDF or DOCX resumes, correct extracted records, and review heuristic ATS quality diagnostics"
        actions={
          <label className="nexus-btn-accent cursor-pointer">
            <UploadCloud className="h-4 w-4" />
            <span>{uploadMutation.isPending ? 'Analyzing...' : 'Upload PDF / DOCX'}</span>
            <input
              type="file"
              accept=".pdf,.docx"
              onChange={handleFileChange}
              className="hidden"
              disabled={uploadMutation.isPending}
              data-testid="resume-file-input"
            />
          </label>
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

      {isLoading ? (
        <div className="nexus-card p-8 text-sm text-slate-500">Loading resume library...</div>
      ) : resumes.length === 0 ? (
        <EmptyState
          icon={<FileText className="h-6 w-6" />}
          title="No resumes uploaded yet"
          description="Upload a text-selectable PDF or DOCX resume (max 10 MB) to extract structured experience, education, skills, and ATS quality metrics."
          action={
            <label className="nexus-btn-primary cursor-pointer">
              <UploadCloud className="h-4 w-4" />
              Upload your first resume
              <input
                type="file"
                accept=".pdf,.docx"
                onChange={handleFileChange}
                className="hidden"
              />
            </label>
          }
        />
      ) : (
        <div className="grid grid-cols-1 lg:grid-cols-12 gap-6">
          {/* Left sidebar: Resume history */}
          <div className="lg:col-span-4 space-y-3">
            <div className="nexus-card p-4">
              <h2 className="text-sm font-bold text-slate-900 mb-3">
                Uploaded Resumes ({resumes.length})
              </h2>
              <div className="space-y-2.5">
                {resumes.map((r) => (
                  <button
                    key={r.id}
                    type="button"
                    onClick={() => setSelectedId(r.id)}
                    className={`w-full text-left rounded-lg border p-3 transition ${
                      selectedId === r.id
                        ? 'border-blue-600 bg-blue-50/50'
                        : 'border-slate-200 hover:bg-slate-50'
                    }`}
                  >
                    <div className="flex items-start justify-between gap-2">
                      <p className="text-sm font-semibold text-slate-900 truncate">{r.filename}</p>
                      {r.is_primary && (
                        <span className="nexus-badge bg-emerald-50 text-emerald-700 border border-emerald-200 shrink-0">
                          Primary
                        </span>
                      )}
                    </div>
                    <div className="mt-1.5 flex items-center justify-between text-xs text-slate-500">
                      <span>
                        {r.file_type.toUpperCase()} • {r.skill_count} skills
                      </span>
                      <span>
                        {r.estimated_ats_score !== null && r.estimated_ats_score !== undefined
                          ? `Est. ATS ${r.estimated_ats_score}%`
                          : r.extraction_status}
                      </span>
                    </div>
                  </button>
                ))}
              </div>
            </div>
          </div>

          {/* Right workspace: Extraction editor + ATS + Raw text */}
          <div className="lg:col-span-8">
            {detail && (
              <div className="nexus-card p-6">
                <div className="flex flex-wrap items-center justify-between gap-3 pb-4 border-b border-slate-100">
                  <div>
                    <div className="flex items-center gap-2 flex-wrap">
                      <h2 className="text-lg font-bold text-slate-900">{detail.filename}</h2>
                      {detail.extraction && <MethodBadge method={detail.extraction.extraction_method} />}
                      {detail.extraction?.user_edited && (
                        <span className="nexus-badge bg-amber-50 text-amber-800 border border-amber-200">
                          User Verified
                        </span>
                      )}
                    </div>
                    <p className="text-xs text-slate-500 mt-1">
                      Uploaded {new Date(detail.created_at).toLocaleString()} •{' '}
                      {(detail.file_size_bytes / 1024).toFixed(1)} KB
                    </p>
                  </div>

                  <div className="flex items-center gap-2">
                    {!detail.is_primary && (
                      <button
                        type="button"
                        onClick={() => primaryMutation.mutate(detail.id)}
                        className="nexus-btn-secondary text-xs px-3 py-1.5"
                      >
                        <Star className="h-3.5 w-3.5" /> Set Primary
                      </button>
                    )}
                    <button
                      type="button"
                      onClick={() => deleteMutation.mutate(detail.id)}
                      className="nexus-btn-secondary text-xs px-3 py-1.5 text-red-600 hover:bg-red-50"
                    >
                      <Trash2 className="h-3.5 w-3.5" /> Delete
                    </button>
                  </div>
                </div>

                {detail.extraction_warnings.length > 0 && (
                  <div className="mt-4 space-y-2">
                    {detail.extraction_warnings.map((w, idx) => (
                      <AlertBanner key={idx} type="warning" message={w} />
                    ))}
                  </div>
                )}

                <div className="flex gap-2 mt-4 border-b border-slate-200">
                  {[
                    { id: 'profile', label: 'Extracted Profile & Editor' },
                    { id: 'ats', label: 'ATS & Quality Diagnostics' },
                    { id: 'raw', label: 'Extracted Raw Text' },
                  ].map((tab) => (
                    <button
                      key={tab.id}
                      type="button"
                      onClick={() => setActiveTab(tab.id as 'profile' | 'ats' | 'raw')}
                      className={`px-3.5 py-2 text-sm font-medium border-b-2 -mb-px transition ${
                        activeTab === tab.id
                          ? 'border-slate-900 text-slate-900'
                          : 'border-transparent text-slate-500 hover:text-slate-800'
                      }`}
                    >
                      {tab.label}
                    </button>
                  ))}
                </div>

                {activeTab === 'profile' && draft && (
                  <div className="mt-5 space-y-5">
                    <div className="grid grid-cols-1 sm:grid-cols-2 gap-4">
                      <div>
                        <label className="block text-xs font-medium text-slate-600 mb-1">
                          Candidate Name
                        </label>
                        <input
                          className="nexus-input"
                          value={draft.personal_info.full_name || ''}
                          onChange={(e) =>
                            setDraft({
                              ...draft,
                              personal_info: { ...draft.personal_info, full_name: e.target.value },
                            })
                          }
                        />
                      </div>
                      <div>
                        <label className="block text-xs font-medium text-slate-600 mb-1">
                          Email
                        </label>
                        <input
                          className="nexus-input"
                          value={draft.personal_info.email || ''}
                          onChange={(e) =>
                            setDraft({
                              ...draft,
                              personal_info: { ...draft.personal_info, email: e.target.value },
                            })
                          }
                        />
                      </div>
                      <div>
                        <label className="block text-xs font-medium text-slate-600 mb-1">
                          Phone
                        </label>
                        <input
                          className="nexus-input"
                          value={draft.personal_info.phone || ''}
                          onChange={(e) =>
                            setDraft({
                              ...draft,
                              personal_info: { ...draft.personal_info, phone: e.target.value },
                            })
                          }
                        />
                      </div>
                      <div>
                        <label className="block text-xs font-medium text-slate-600 mb-1">
                          Location
                        </label>
                        <input
                          className="nexus-input"
                          value={draft.personal_info.location || ''}
                          onChange={(e) =>
                            setDraft({
                              ...draft,
                              personal_info: { ...draft.personal_info, location: e.target.value },
                            })
                          }
                        />
                      </div>
                    </div>

                    <div>
                      <label className="block text-xs font-medium text-slate-600 mb-1">
                        Professional Summary
                      </label>
                      <textarea
                        rows={3}
                        className="nexus-input"
                        value={draft.summary || ''}
                        onChange={(e) => setDraft({ ...draft, summary: e.target.value })}
                      />
                    </div>

                    <div>
                      <label className="block text-xs font-medium text-slate-600 mb-1">
                        Extracted Skills (comma-separated)
                      </label>
                      <input
                        className="nexus-input"
                        value={skillsInput}
                        onChange={(e) => setSkillsInput(e.target.value)}
                        placeholder="Python, FastAPI, PostgreSQL, React, Docker"
                      />
                    </div>

                    <div>
                      <label className="block text-xs font-medium text-slate-600 mb-1">
                        Certifications (comma-separated)
                      </label>
                      <input
                        className="nexus-input"
                        value={certsInput}
                        onChange={(e) => setCertsInput(e.target.value)}
                      />
                    </div>

                    <div>
                      <div className="flex items-center justify-between mb-2">
                        <h3 className="text-sm font-semibold text-slate-900">
                          Experience ({draft.experience.length})
                        </h3>
                        <button
                          type="button"
                          onClick={() =>
                            setDraft({
                              ...draft,
                              experience: [
                                ...draft.experience,
                                { role: '', company: '', start_date: '', end_date: '', bullets: [] },
                              ],
                            })
                          }
                          className="text-xs font-semibold text-blue-600 hover:text-blue-700"
                        >
                          + Add experience
                        </button>
                      </div>
                      <div className="space-y-3">
                        {draft.experience.map((exp, idx) => (
                          <div key={idx} className="rounded-lg border border-slate-200 p-3.5 space-y-2.5 bg-slate-50/60">
                            <div className="grid grid-cols-1 sm:grid-cols-2 gap-2.5">
                              <input
                                className="nexus-input"
                                placeholder="Role title"
                                value={exp.role}
                                onChange={(e) => {
                                  const next = [...draft.experience];
                                  next[idx] = { ...exp, role: e.target.value };
                                  setDraft({ ...draft, experience: next });
                                }}
                              />
                              <input
                                className="nexus-input"
                                placeholder="Company"
                                value={exp.company}
                                onChange={(e) => {
                                  const next = [...draft.experience];
                                  next[idx] = { ...exp, company: e.target.value };
                                  setDraft({ ...draft, experience: next });
                                }}
                              />
                            </div>
                            <textarea
                              rows={2}
                              className="nexus-input text-xs"
                              placeholder="One bullet point per line"
                              value={exp.bullets.join('\n')}
                              onChange={(e) => {
                                const next = [...draft.experience];
                                next[idx] = {
                                  ...exp,
                                  bullets: e.target.value.split('\n'),
                                };
                                setDraft({ ...draft, experience: next });
                              }}
                            />
                          </div>
                        ))}
                      </div>
                    </div>

                    <div>
                      <div className="flex items-center justify-between mb-2">
                        <h3 className="text-sm font-semibold text-slate-900">
                          Education ({draft.education.length})
                        </h3>
                        <button
                          type="button"
                          onClick={() =>
                            setDraft({
                              ...draft,
                              education: [
                                ...draft.education,
                                { institution: '', degree: '', end_date: '' },
                              ],
                            })
                          }
                          className="text-xs font-semibold text-blue-600 hover:text-blue-700"
                        >
                          + Add education
                        </button>
                      </div>
                      <div className="space-y-2.5">
                        {draft.education.map((edu, idx) => (
                          <div key={idx} className="grid grid-cols-1 sm:grid-cols-3 gap-2.5">
                            <input
                              className="nexus-input"
                              placeholder="Degree"
                              value={edu.degree}
                              onChange={(e) => {
                                const next = [...draft.education];
                                next[idx] = { ...edu, degree: e.target.value };
                                setDraft({ ...draft, education: next });
                              }}
                            />
                            <input
                              className="nexus-input"
                              placeholder="Institution"
                              value={edu.institution}
                              onChange={(e) => {
                                const next = [...draft.education];
                                next[idx] = { ...edu, institution: e.target.value };
                                setDraft({ ...draft, education: next });
                              }}
                            />
                            <input
                              className="nexus-input"
                              placeholder="Year / End date"
                              value={edu.end_date || ''}
                              onChange={(e) => {
                                const next = [...draft.education];
                                next[idx] = { ...edu, end_date: e.target.value };
                                setDraft({ ...draft, education: next });
                              }}
                            />
                          </div>
                        ))}
                      </div>
                    </div>

                    <div className="flex justify-end pt-2">
                      <button
                        type="button"
                        onClick={() => saveMutation.mutate()}
                        disabled={saveMutation.isPending}
                        className="nexus-btn-primary"
                      >
                        <Save className="h-4 w-4" />
                        {saveMutation.isPending ? 'Saving...' : 'Save Reviewed Profile'}
                      </button>
                    </div>
                  </div>
                )}

                {activeTab === 'ats' && detail.ats_analysis && (
                  <div className="mt-5 space-y-5">
                    <div className="rounded-xl bg-slate-900 text-white p-5 flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
                      <div>
                        <p className="text-xs uppercase tracking-wider text-slate-300">
                          {detail.ats_analysis.label}
                        </p>
                        <p className="text-3xl font-bold font-display mt-1">
                          {detail.ats_analysis.estimated_ats_score}%
                        </p>
                        <p className="text-xs text-slate-300 mt-1">
                          {detail.ats_analysis.word_count} words •{' '}
                          {detail.ats_analysis.avg_sentence_length} words/sentence •{' '}
                          {detail.ats_analysis.readability_band}
                        </p>
                      </div>
                      <div className="grid grid-cols-2 gap-2 text-xs">
                        {Object.entries(detail.ats_analysis.section_completeness).map(
                          ([sec, present]) => (
                            <span
                              key={sec}
                              className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-md ${
                                present ? 'bg-emerald-500/20 text-emerald-200' : 'bg-amber-500/20 text-amber-200'
                              }`}
                            >
                              {present ? (
                                <CheckCircle2 className="h-3.5 w-3.5" />
                              ) : (
                                <AlertTriangle className="h-3.5 w-3.5" />
                              )}
                              {sec.replace(/_/g, ' ')}
                            </span>
                          )
                        )}
                      </div>
                    </div>

                    {detail.ats_analysis.weak_action_verbs.length > 0 && (
                      <div>
                        <h3 className="text-sm font-bold text-slate-900 mb-2">
                          Weak Action Phrases Detected
                        </h3>
                        <div className="space-y-2">
                          {detail.ats_analysis.weak_action_verbs.map((item, idx) => (
                            <div
                              key={idx}
                              className="rounded-lg border border-amber-200 bg-amber-50 px-3.5 py-2 text-xs text-amber-900"
                            >
                              Replace <strong>"{item.phrase}"</strong> → {item.suggestion}
                            </div>
                          ))}
                        </div>
                      </div>
                    )}

                    {detail.ats_analysis.clarity_issues.length > 0 && (
                      <div>
                        <h3 className="text-sm font-bold text-slate-900 mb-2">
                          Sentence Clarity & Impact Signals
                        </h3>
                        <ul className="list-disc pl-5 space-y-1 text-sm text-slate-700">
                          {detail.ats_analysis.clarity_issues.map((issue, idx) => (
                            <li key={idx}>{issue}</li>
                          ))}
                        </ul>
                      </div>
                    )}

                    {detail.ats_analysis.repeated_terms.length > 0 && (
                      <div>
                        <h3 className="text-sm font-bold text-slate-900 mb-2">Repeated Terms</h3>
                        <div className="flex flex-wrap gap-2">
                          {detail.ats_analysis.repeated_terms.map((t) => (
                            <span
                              key={t.term}
                              className="nexus-badge bg-slate-100 text-slate-700 border border-slate-200"
                            >
                              {t.term} ({t.count}×)
                            </span>
                          ))}
                        </div>
                      </div>
                    )}

                    <div>
                      <h3 className="text-sm font-bold text-slate-900 mb-2">
                        ATS Improvement Recommendations
                      </h3>
                      <ul className="space-y-2">
                        {detail.ats_analysis.recommendations.map((rec, idx) => (
                          <li
                            key={idx}
                            className="rounded-lg border border-slate-200 bg-slate-50 px-3.5 py-2.5 text-sm text-slate-700"
                          >
                            {rec}
                          </li>
                        ))}
                      </ul>
                    </div>

                    <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 flex items-start gap-2.5 text-xs text-slate-500">
                      <ShieldAlert className="h-4 w-4 text-slate-400 shrink-0 mt-0.5" />
                      <span>{detail.ats_analysis.disclaimer}</span>
                    </div>
                  </div>
                )}

                {activeTab === 'raw' && (
                  <pre className="mt-5 rounded-lg bg-slate-900 text-slate-100 p-4 text-xs font-mono whitespace-pre-wrap max-h-[480px] overflow-y-auto">
                    {detail.raw_text || '(No selectable text extracted from document.)'}
                  </pre>
                )}
              </div>
            )}
          </div>
        </div>
      )}
    </div>
  );
}
