import { render, screen, waitFor } from '@testing-library/react';
import userEvent from '@testing-library/user-event';
import { MemoryRouter } from 'react-router-dom';
import { QueryClient, QueryClientProvider } from '@tanstack/react-query';
import { beforeEach, describe, expect, it, vi } from 'vitest';
import { AuthProvider } from '../context/AuthContext';
import { AppRoutes } from '../App';
import { LandingPage } from '../pages/LandingPage';
import { LoginPage } from '../pages/LoginPage';
import { RegisterPage } from '../pages/RegisterPage';
import { DashboardPage } from '../pages/DashboardPage';
import { ResumesPage } from '../pages/ResumesPage';
import { JobsPage } from '../pages/JobsPage';
import { MatchesPage } from '../pages/MatchesPage';
import { MentorPage } from '../pages/MentorPage';
import { ApplicationsPage } from '../pages/ApplicationsPage';
import { ReportsPage } from '../pages/ReportsPage';
import { SettingsPage } from '../pages/SettingsPage';
import { api } from '../lib/api';

function renderWithProviders(ui: React.ReactElement, initialEntries: string[] = ['/']) {
  const qc = new QueryClient({ defaultOptions: { queries: { retry: false } } });
  return render(
    <QueryClientProvider client={qc}>
      <AuthProvider>
        <MemoryRouter initialEntries={initialEntries}>{ui}</MemoryRouter>
      </AuthProvider>
    </QueryClientProvider>
  );
}

describe('NEXUS AI Frontend Complete Suite', () => {
  beforeEach(() => {
    localStorage.clear();
    vi.restoreAllMocks();
  });

  it('renders LandingPage with tagline and primary actions', () => {
    renderWithProviders(<LandingPage />);
    expect(screen.getByText(/Your Career\. Your Intelligence\. Your Next Move\./i)).toBeInTheDocument();
    expect(screen.getByRole('link', { name: /Launch Your Workspace/i })).toBeInTheDocument();
  });

  it('validates LoginPage inputs and shows feedback on invalid email', async () => {
    const user = userEvent.setup();
    renderWithProviders(<LoginPage />);
    await user.type(screen.getByLabelText(/Email address/i), 'not-an-email');
    await user.click(screen.getByRole('button', { name: /Sign in/i }));
    expect(await screen.findByText(/Enter a valid email address\./i)).toBeInTheDocument();
  });

  it('validates RegisterPage password complexity', async () => {
    const user = userEvent.setup();
    renderWithProviders(<RegisterPage />);
    await user.type(screen.getByLabelText(/Full name/i), 'Alex');
    await user.type(screen.getByLabelText(/Email address/i), 'alex@example.com');
    await user.type(screen.getByLabelText(/Password/i), 'allletters');
    await user.click(screen.getByRole('button', { name: /Create workspace/i }));
    expect(
      await screen.findByText(/Password must include at least one letter and one number\./i)
    ).toBeInTheDocument();
  });

  it('redirects unauthenticated users from protected /dashboard to /login', async () => {
    renderWithProviders(<AppRoutes />, ['/dashboard']);
    expect(await screen.findByText(/Sign in to your workspace/i)).toBeInTheDocument();
  });

  it('renders DashboardPage statistics derived from API', async () => {
    vi.spyOn(api, 'dashboardSummary').mockResolvedValue({
      resume_count: 1,
      primary_resume_ats_score: 84.5,
      total_skills_tracked: 8,
      saved_jobs_count: 2,
      match_analyses_count: 1,
      average_match_score: 78.0,
      applications_count: 1,
      active_interviews_count: 1,
      career_readiness_score: 68.4,
      career_readiness_breakdown: {
        resume_quality: 25.4,
        skill_inventory: 16.0,
        job_alignment: 19.5,
        pipeline_momentum: 7.5,
      },
      skill_coverage_top: [{ category: 'Backend', count: 5 }],
      application_status_counts: { interview: 1 },
      recent_matches: [],
      recent_activities: [],
      action_recommendations: ['Explore AI Career Mentor for interview answer practice.'],
    });

    renderWithProviders(<DashboardPage />);
    await waitFor(() => {
      expect(screen.getByText('68.4%')).toBeInTheDocument();
    });
    expect(screen.getByText(/Primary est\. ATS: 84\.5%/i)).toBeInTheDocument();
    expect(screen.getByText(/Avg compatibility: 78%/i)).toBeInTheDocument();
  });

  it('submits JobsPage form and displays parsed job skills', async () => {
    const user = userEvent.setup();
    vi.spyOn(api, 'listJobs').mockResolvedValue([]);
    vi.spyOn(api, 'listResumes').mockResolvedValue([]);
    vi.spyOn(api, 'createJob').mockResolvedValue({
      id: 'job-1',
      title: 'Backend Engineer',
      company: 'Acme Cloud',
      location: 'Remote',
      employment_type: 'Full-time',
      raw_text: 'Build FastAPI APIs using Python, PostgreSQL, and Docker for 3+ years.',
      responsibilities: ['Build FastAPI APIs'],
      required_skills: ['Python', 'FastAPI', 'PostgreSQL', 'Docker'],
      preferred_skills: [],
      qualifications: [],
      experience_years_min: 3,
      experience_level: 'Mid-Level',
      extraction_method: 'deterministic',
      created_at: new Date().toISOString(),
      updated_at: new Date().toISOString(),
    });

    renderWithProviders(<JobsPage />);
    await user.type(screen.getByLabelText(/Job Title \*/i), 'Backend Engineer');
    await user.type(screen.getByLabelText(/Company \*/i), 'Acme Cloud');
    await user.type(
      screen.getByLabelText(/Job Description Text \*/i),
      'Build FastAPI APIs using Python, PostgreSQL, and Docker for 3+ years.'
    );
    await user.click(screen.getByRole('button', { name: /Analyze & Save Job/i }));

    expect(
      await screen.findByText(/Analyzed and saved 'Backend Engineer'/i)
    ).toBeInTheDocument();
  });

  it('renders ResumesPage, MatchesPage, MentorPage, ApplicationsPage, ReportsPage, and SettingsPage', async () => {
    vi.spyOn(api, 'listResumes').mockResolvedValue([]);
    vi.spyOn(api, 'listJobs').mockResolvedValue([]);
    vi.spyOn(api, 'listMatches').mockResolvedValue([]);
    vi.spyOn(api, 'listRecommendations').mockResolvedValue([]);
    vi.spyOn(api, 'listApplications').mockResolvedValue([]);
    vi.spyOn(api, 'applicationAnalytics').mockResolvedValue({
      total_applications: 0,
      by_status: {},
      response_rate_pct: 0,
      interview_rate_pct: 0,
      upcoming_interviews: [],
    });
    vi.spyOn(api, 'listReports').mockResolvedValue([]);
    vi.spyOn(api, 'getAiConfig').mockResolvedValue({
      active_mode: 'deterministic_fallback',
      server_provider: 'none',
      server_ai_configured: false,
      user_preferred_provider: 'system',
      user_preferred_model: null,
      fallback_note: 'Deterministic fallback active.',
    });

    for (const [Component, heading] of [
      [ResumesPage, /Resume Intelligence & ATS Quality/i],
      [MatchesPage, /Career Match Intelligence/i],
      [MentorPage, /AI Career Mentor/i],
      [ApplicationsPage, /Career Application Control/i],
      [ReportsPage, /Report Intelligence/i],
      [SettingsPage, /Account, AI Configuration & Privacy/i],
    ] as const) {
      const { unmount } = renderWithProviders(<Component />);
      expect(await screen.findByText(heading)).toBeInTheDocument();
      unmount();
    }
  });
});
