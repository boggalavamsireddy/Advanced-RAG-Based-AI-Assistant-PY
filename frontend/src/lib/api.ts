import type {
  AIConfigStatus,
  ApplicationAnalytics,
  CareerApplication,
  DashboardSummary,
  GeneratedReport,
  JobCompareResponse,
  JobDescription,
  MatchAnalysis,
  Recommendation,
  ResumeDetail,
  ResumeExtraction,
  ResumeListItem,
  TokenResponse,
  UserProfile,
} from '../types';

const API_BASE = import.meta.env.VITE_API_BASE_URL || '/api/v1';
const TOKEN_KEY = 'nexus_ai_token';

export function getStoredToken(): string | null {
  return localStorage.getItem(TOKEN_KEY);
}

export function setStoredToken(token: string | null): void {
  if (token) {
    localStorage.setItem(TOKEN_KEY, token);
  } else {
    localStorage.removeItem(TOKEN_KEY);
  }
}

export class ApiError extends Error {
  status: number;
  errors?: Array<{ field: string; message: string }>;

  constructor(message: string, status: number, errors?: Array<{ field: string; message: string }>) {
    super(message);
    this.status = status;
    this.errors = errors;
  }
}

async function request<T>(path: string, options: RequestInit = {}): Promise<T> {
  const token = getStoredToken();
  const headers = new Headers(options.headers || {});
  if (token) {
    headers.set('Authorization', `Bearer ${token}`);
  }
  if (!(options.body instanceof FormData) && !headers.has('Content-Type')) {
    headers.set('Content-Type', 'application/json');
  }

  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (!response.ok) {
    let message = `Request failed (${response.status})`;
    let fieldErrors: Array<{ field: string; message: string }> | undefined;
    try {
      const data = await response.json();
      if (typeof data.detail === 'string') {
        message = data.detail;
      }
      if (Array.isArray(data.errors)) {
        fieldErrors = data.errors;
      }
    } catch {
      // ignore non-json error bodies
    }
    if (response.status === 401) {
      setStoredToken(null);
    }
    throw new ApiError(message, response.status, fieldErrors);
  }

  if (response.status === 204) {
    return undefined as T;
  }
  return response.json() as Promise<T>;
}

export const api = {
  // Auth
  register: (body: {
    email: string;
    password: string;
    full_name: string;
    headline?: string;
    target_role?: string;
    location?: string;
  }) => request<TokenResponse>('/auth/register', { method: 'POST', body: JSON.stringify(body) }),

  login: (body: { email: string; password: string }) =>
    request<TokenResponse>('/auth/login', { method: 'POST', body: JSON.stringify(body) }),

  logout: () => request<{ message: string }>('/auth/logout', { method: 'POST' }),

  me: () => request<UserProfile>('/auth/me'),

  // Dashboard
  dashboardSummary: (search?: string) =>
    request<DashboardSummary>(
      `/dashboard/summary${search ? `?search=${encodeURIComponent(search)}` : ''}`
    ),

  // Resumes
  listResumes: () => request<ResumeListItem[]>('/resumes'),

  getResume: (id: string) => request<ResumeDetail>(`/resumes/${id}`),

  uploadResume: (file: File) => {
    const formData = new FormData();
    formData.append('file', file);
    return request<ResumeDetail>('/resumes/upload', { method: 'POST', body: formData });
  },

  updateResumeExtraction: (id: string, body: Omit<ResumeExtraction, 'extraction_method' | 'user_edited' | 'updated_at'>) =>
    request<ResumeDetail>(`/resumes/${id}/extraction`, {
      method: 'PUT',
      body: JSON.stringify(body),
    }),

  setPrimaryResume: (id: string) =>
    request<ResumeDetail>(`/resumes/${id}/primary`, { method: 'POST' }),

  deleteResume: (id: string) =>
    request<{ message: string }>(`/resumes/${id}`, { method: 'DELETE' }),

  // Jobs
  listJobs: (search?: string) =>
    request<JobDescription[]>(`/jobs${search ? `?search=${encodeURIComponent(search)}` : ''}`),

  createJob: (body: {
    title: string;
    company: string;
    location?: string;
    employment_type?: string;
    source_url?: string;
    raw_text: string;
  }) => request<JobDescription>('/jobs', { method: 'POST', body: JSON.stringify(body) }),

  updateJob: (id: string, body: Partial<JobDescription>) =>
    request<JobDescription>(`/jobs/${id}`, { method: 'PATCH', body: JSON.stringify(body) }),

  deleteJob: (id: string) =>
    request<{ message: string }>(`/jobs/${id}`, { method: 'DELETE' }),

  compareJobs: (body: { job_ids: string[]; resume_id?: string }) =>
    request<JobCompareResponse>('/jobs/compare', { method: 'POST', body: JSON.stringify(body) }),

  // Matches
  listMatches: () => request<MatchAnalysis[]>('/matches'),

  createMatch: (body: { resume_id: string; job_id: string }) =>
    request<MatchAnalysis>('/matches', { method: 'POST', body: JSON.stringify(body) }),

  deleteMatch: (id: string) =>
    request<{ message: string }>(`/matches/${id}`, { method: 'DELETE' }),

  // Mentor
  listRecommendations: () => request<Recommendation[]>('/mentor/recommendations'),

  createRecommendation: (body: {
    resume_id?: string;
    job_id?: string;
    category: string;
    focus_notes?: string;
  }) => request<Recommendation>('/mentor/recommendations', { method: 'POST', body: JSON.stringify(body) }),

  practiceAnswer: (body: {
    question: string;
    user_answer: string;
    job_id?: string;
    resume_id?: string;
  }) =>
    request<{
      evaluation: {
        clarity_score: number;
        structure_feedback: string;
        strengths: string[];
        improvements: string[];
        follow_up_tip: string;
      };
      generation_method: string;
    }>('/mentor/practice-answer', { method: 'POST', body: JSON.stringify(body) }),

  deleteRecommendation: (id: string) =>
    request<{ message: string }>(`/mentor/recommendations/${id}`, { method: 'DELETE' }),

  // Applications
  listApplications: (params?: { status?: string; search?: string }) => {
    const qs = new URLSearchParams();
    if (params?.status && params.status !== 'all') qs.set('status', params.status);
    if (params?.search) qs.set('search', params.search);
    const suffix = qs.toString() ? `?${qs.toString()}` : '';
    return request<CareerApplication[]>(`/applications${suffix}`);
  },

  applicationAnalytics: () => request<ApplicationAnalytics>('/applications/analytics'),

  createApplication: (body: Partial<CareerApplication> & { company: string; position: string }) =>
    request<CareerApplication>('/applications', { method: 'POST', body: JSON.stringify(body) }),

  updateApplication: (id: string, body: Partial<CareerApplication>) =>
    request<CareerApplication>(`/applications/${id}`, { method: 'PATCH', body: JSON.stringify(body) }),

  deleteApplication: (id: string) =>
    request<{ message: string }>(`/applications/${id}`, { method: 'DELETE' }),

  // Reports
  listReports: () => request<GeneratedReport[]>('/reports'),

  createReport: (body: { report_type: string; reference_id?: string; title?: string }) =>
    request<GeneratedReport>('/reports', { method: 'POST', body: JSON.stringify(body) }),

  downloadReportBlob: async (id: string): Promise<Blob> => {
    const token = getStoredToken();
    const res = await fetch(`${API_BASE}/reports/${id}/download`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    if (!res.ok) {
      throw new ApiError('Failed to download report PDF.', res.status);
    }
    return res.blob();
  },

  deleteReport: (id: string) =>
    request<{ message: string }>(`/reports/${id}`, { method: 'DELETE' }),

  // Account & Privacy
  getAiConfig: () => request<AIConfigStatus>('/account/ai-config'),

  updateAiConfig: (body: { preferred_ai_provider: string; preferred_ai_model?: string | null }) =>
    request<AIConfigStatus>('/account/ai-config', { method: 'PATCH', body: JSON.stringify(body) }),

  updateProfile: (body: {
    full_name?: string;
    headline?: string;
    target_role?: string;
    location?: string;
  }) => request<UserProfile>('/account/profile', { method: 'PATCH', body: JSON.stringify(body) }),

  exportData: () => request<Record<string, unknown>>('/account/export'),

  deleteAccount: (body: { confirm_email: string; password: string }) =>
    request<{ message: string }>('/account', { method: 'DELETE', body: JSON.stringify(body) }),
};
