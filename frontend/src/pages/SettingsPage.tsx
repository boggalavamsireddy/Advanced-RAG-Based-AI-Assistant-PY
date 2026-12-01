import { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { useMutation, useQuery, useQueryClient } from '@tanstack/react-query';
import { Cpu, Download, Lock, Save, Trash2, UserCheck } from 'lucide-react';
import { api, ApiError, setStoredToken } from '../lib/api';
import { useAuth } from '../context/AuthContext';
import { AlertBanner, PageHeader } from '../components/ui';

export function SettingsPage() {
  const { user, refreshUser } = useAuth();
  const qc = useQueryClient();
  const navigate = useNavigate();

  const [fullName, setFullName] = useState(user?.full_name || '');
  const [headline, setHeadline] = useState(user?.headline || '');
  const [targetRole, setTargetRole] = useState(user?.target_role || '');
  const [location, setLocation] = useState(user?.location || '');

  const [aiProvider, setAiProvider] = useState(user?.preferred_ai_provider || 'system');
  const [aiModel, setAiModel] = useState(user?.preferred_ai_model || '');

  const [confirmEmail, setConfirmEmail] = useState('');
  const [confirmPassword, setConfirmPassword] = useState('');

  const [feedback, setFeedback] = useState<{ type: 'success' | 'error'; text: string } | null>(
    null
  );

  useEffect(() => {
    if (user) {
      setFullName(user.full_name || '');
      setHeadline(user.headline || '');
      setTargetRole(user.target_role || '');
      setLocation(user.location || '');
      setAiProvider(user.preferred_ai_provider || 'system');
      setAiModel(user.preferred_ai_model || '');
    }
  }, [user]);

  const { data: aiConfig } = useQuery({
    queryKey: ['ai-config'],
    queryFn: api.getAiConfig,
  });

  const profileMutation = useMutation({
    mutationFn: () =>
      api.updateProfile({
        full_name: fullName,
        headline,
        target_role: targetRole,
        location,
      }),
    onSuccess: async () => {
      await refreshUser();
      setFeedback({ type: 'success', text: 'Career profile updated.' });
    },
    onError: (err) => {
      setFeedback({
        type: 'error',
        text: err instanceof ApiError ? err.message : 'Unable to update profile.',
      });
    },
  });

  const aiMutation = useMutation({
    mutationFn: () =>
      api.updateAiConfig({
        preferred_ai_provider: aiProvider,
        preferred_ai_model: aiModel.trim() || null,
      }),
    onSuccess: () => {
      qc.invalidateQueries({ queryKey: ['ai-config'] });
      setFeedback({ type: 'success', text: 'AI engine preferences saved.' });
    },
  });

  const handleExport = async () => {
    try {
      const data = await api.exportData();
      const blob = new Blob([JSON.stringify(data, null, 2)], { type: 'application/json' });
      const url = URL.createObjectURL(blob);
      const a = document.createElement('a');
      a.href = url;
      a.download = `nexus_ai_export_${new Date().toISOString().slice(0, 10)}.json`;
      document.body.appendChild(a);
      a.click();
      a.remove();
      URL.revokeObjectURL(url);
      setFeedback({ type: 'success', text: 'Full account data exported as JSON.' });
    } catch (err) {
      setFeedback({
        type: 'error',
        text: err instanceof ApiError ? err.message : 'Export failed.',
      });
    }
  };

  const deleteAccountMutation = useMutation({
    mutationFn: () =>
      api.deleteAccount({
        confirm_email: confirmEmail,
        password: confirmPassword,
      }),
    onSuccess: async () => {
      setStoredToken(null);
      await refreshUser();
      navigate('/');
    },
    onError: (err) => {
      setFeedback({
        type: 'error',
        text: err instanceof ApiError ? err.message : 'Unable to delete account.',
      });
    },
  });

  return (
    <div>
      <PageHeader
        title="Account, AI Configuration & Privacy"
        subtitle="Manage your profile, LLM fallback preferences, JSON data portability, and account lifecycle"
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

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
        <div className="nexus-card p-6 space-y-4">
          <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
            <UserCheck className="h-4 w-4" /> Profile Information
          </h2>
          <div>
            <label className="block text-xs font-medium text-slate-700 mb-1">Full Name</label>
            <input className="nexus-input" value={fullName} onChange={(e) => setFullName(e.target.value)} />
          </div>
          <div>
            <label className="block text-xs font-medium text-slate-700 mb-1">Headline</label>
            <input
              className="nexus-input"
              placeholder="Staff Backend Engineer • Distributed Systems"
              value={headline}
              onChange={(e) => setHeadline(e.target.value)}
            />
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">Target Role</label>
              <input
                className="nexus-input"
                value={targetRole}
                onChange={(e) => setTargetRole(e.target.value)}
              />
            </div>
            <div>
              <label className="block text-xs font-medium text-slate-700 mb-1">Location</label>
              <input
                className="nexus-input"
                value={location}
                onChange={(e) => setLocation(e.target.value)}
              />
            </div>
          </div>
          <button
            type="button"
            onClick={() => profileMutation.mutate()}
            disabled={profileMutation.isPending}
            className="nexus-btn-primary"
          >
            <Save className="h-4 w-4" /> Save Profile
          </button>
        </div>

        <div className="nexus-card p-6 space-y-4">
          <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
            <Cpu className="h-4 w-4" /> AI Provider Configuration
          </h2>
          {aiConfig && (
            <div className="rounded-lg bg-slate-50 border border-slate-200 p-3.5 text-xs space-y-1">
              <p className="font-semibold text-slate-800">
                Active Runtime Mode:{' '}
                {aiConfig.active_mode === 'ai'
                  ? `Live LLM (${aiConfig.server_provider})`
                  : 'Deterministic Fallback Engine'}
              </p>
              <p className="text-slate-600">{aiConfig.fallback_note}</p>
            </div>
          )}

          <div>
            <label htmlFor="ai-provider" className="block text-xs font-medium text-slate-700 mb-1">
              Preferred Intelligence Mode
            </label>
            <select
              id="ai-provider"
              className="nexus-input"
              value={aiProvider}
              onChange={(e) => setAiProvider(e.target.value)}
            >
              <option value="system">Use Server Environment Configuration</option>
              <option value="deterministic">Force Deterministic Local Engine</option>
              <option value="openai">OpenAI (requires server AI_API_KEY)</option>
              <option value="gemini">Google Gemini (requires server AI_API_KEY)</option>
              <option value="openai_compatible">OpenAI-Compatible Endpoint</option>
            </select>
          </div>

          <div>
            <label htmlFor="ai-model" className="block text-xs font-medium text-slate-700 mb-1">
              Model Override (optional)
            </label>
            <input
              id="ai-model"
              className="nexus-input"
              placeholder="e.g., gpt-4o-mini or gemini-2.0-flash"
              value={aiModel}
              onChange={(e) => setAiModel(e.target.value)}
            />
          </div>

          <button type="button" onClick={() => aiMutation.mutate()} className="nexus-btn-secondary">
            <Save className="h-4 w-4" /> Update AI Preferences
          </button>
        </div>

        <div className="nexus-card p-6 space-y-4">
          <h2 className="text-base font-bold text-slate-900 flex items-center gap-2">
            <Lock className="h-4 w-4" /> Privacy & Data Portability
          </h2>
          <p className="text-sm text-slate-600 leading-relaxed">
            Your uploaded resumes and generated PDF reports are stored privately per user ID outside
            any public web directory. Every API endpoint enforces strict ownership checks, and
            passwords are hashed with bcrypt.
          </p>
          <button type="button" onClick={handleExport} className="nexus-btn-secondary">
            <Download className="h-4 w-4" /> Export All My Data (JSON)
          </button>
        </div>

        <div className="nexus-card p-6 border-red-200 space-y-4">
          <h2 className="text-base font-bold text-red-700 flex items-center gap-2">
            <Trash2 className="h-4 w-4" /> Permanent Account Deletion
          </h2>
          <p className="text-xs text-slate-600">
            This permanently removes your user account, uploaded resumes, job analyses, match
            history, applications, and generated PDF reports.
          </p>
          <div className="grid grid-cols-1 sm:grid-cols-2 gap-3">
            <input
              type="email"
              className="nexus-input"
              placeholder="Confirm your email"
              value={confirmEmail}
              onChange={(e) => setConfirmEmail(e.target.value)}
            />
            <input
              type="password"
              className="nexus-input"
              placeholder="Enter password"
              value={confirmPassword}
              onChange={(e) => setConfirmPassword(e.target.value)}
            />
          </div>
          <button
            type="button"
            disabled={!confirmEmail || !confirmPassword || deleteAccountMutation.isPending}
            onClick={() => deleteAccountMutation.mutate()}
            className="inline-flex items-center gap-2 rounded-lg bg-red-600 px-4 py-2 text-sm font-medium text-white hover:bg-red-700 disabled:opacity-50"
          >
            <Trash2 className="h-4 w-4" /> Permanently Delete Account
          </button>
        </div>
      </div>
    </div>
  );
}
