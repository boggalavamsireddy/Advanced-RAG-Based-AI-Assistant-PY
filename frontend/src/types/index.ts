export interface UserProfile {
  id: string;
  email: string;
  full_name: string;
  headline?: string | null;
  target_role?: string | null;
  location?: string | null;
  preferred_ai_provider: string;
  preferred_ai_model?: string | null;
  created_at: string;
  updated_at: string;
}

export interface TokenResponse {
  access_token: string;
  token_type: string;
  expires_in_seconds: number;
  user: UserProfile;
}

export interface AIConfigStatus {
  active_mode: 'ai' | 'deterministic_fallback';
  server_provider: string;
  server_ai_configured: boolean;
  user_preferred_provider: string;
  user_preferred_model?: string | null;
  fallback_note: string;
}

export interface PersonalInfo {
  full_name?: string | null;
  email?: string | null;
  phone?: string | null;
  location?: string | null;
  linkedin?: string | null;
  github?: string | null;
  portfolio?: string | null;
}

export interface EducationItem {
  institution: string;
  degree: string;
  field_of_study?: string | null;
  start_date?: string | null;
  end_date?: string | null;
  gpa?: string | null;
}

export interface ExperienceItem {
  company: string;
  role: string;
  start_date?: string | null;
  end_date?: string | null;
  location?: string | null;
  bullets: string[];
}

export interface ProjectItem {
  name: string;
  description?: string | null;
  technologies: string[];
  bullets: string[];
}

export interface ResumeExtraction {
  personal_info: PersonalInfo;
  summary?: string | null;
  education: EducationItem[];
  experience: ExperienceItem[];
  projects: ProjectItem[];
  skills: string[];
  certifications: string[];
  extraction_method: string;
  user_edited: boolean;
  updated_at?: string | null;
}

export interface ATSAnalysis {
  estimated_ats_score: number;
  label: string;
  section_completeness: Record<string, boolean>;
  word_count: number;
  avg_sentence_length: number;
  readability_band: string;
  weak_action_verbs: Array<{ phrase: string; suggestion: string }>;
  repeated_terms: Array<{ term: string; count: number }>;
  clarity_issues: string[];
  formatting_warnings: string[];
  keyword_density_top: Array<{ term: string; count: number }>;
  recommendations: string[];
  disclaimer: string;
}

export interface ResumeListItem {
  id: string;
  filename: string;
  file_type: string;
  file_size_bytes: number;
  extraction_status: string;
  is_primary: boolean;
  skill_count: number;
  estimated_ats_score?: number | null;
  created_at: string;
  updated_at: string;
}

export interface ResumeDetail {
  id: string;
  filename: string;
  file_type: string;
  file_size_bytes: number;
  extraction_status: string;
  extraction_warnings: string[];
  is_primary: boolean;
  raw_text: string;
  extraction: ResumeExtraction | null;
  ats_analysis: ATSAnalysis | null;
  created_at: string;
  updated_at: string;
}

export interface JobDescription {
  id: string;
  title: string;
  company: string;
  location?: string | null;
  employment_type?: string | null;
  source_url?: string | null;
  raw_text: string;
  responsibilities: string[];
  required_skills: string[];
  preferred_skills: string[];
  qualifications: string[];
  experience_years_min?: number | null;
  experience_level?: string | null;
  extraction_method: string;
  created_at: string;
  updated_at: string;
}

export interface JobCompareResponse {
  jobs: Array<{
    job: JobDescription;
    shared_skills_with_resume: string[];
    missing_skills_from_resume: string[];
    estimated_fit_score?: number | null;
  }>;
  common_required_skills: string[];
  unique_skills_by_job: Record<string, string[]>;
}

export interface MatchAnalysis {
  id: string;
  resume_id: string;
  job_id: string;
  resume_filename?: string | null;
  job_title?: string | null;
  job_company?: string | null;
  overall_score: number;
  breakdown: {
    technical_skill_coverage: number;
    preferred_skill_coverage: number;
    relevant_experience: number;
    project_relevance: number;
    education_requirements: number;
    keyword_coverage: number;
  };
  matched_skills: string[];
  missing_skills: string[];
  partial_matches: Array<{ required_skill: string; matched_via: string; reason: string }>;
  missing_qualifications: string[];
  supporting_evidence: Array<{ criterion: string; evidence_snippet: string }>;
  recommendations: string[];
  limitations: string[];
  analysis_method: string;
  disclaimer: string;
  created_at: string;
}

export interface Recommendation {
  id: string;
  resume_id?: string | null;
  job_id?: string | null;
  category: string;
  title: string;
  content: {
    title: string;
    summary: string;
    items: Array<Record<string, unknown>>;
    integrity_note?: string;
  };
  generation_method: string;
  created_at: string;
}

export type ApplicationStatus =
  | 'saved'
  | 'applied'
  | 'screening'
  | 'interview'
  | 'offer'
  | 'rejected'
  | 'withdrawn';

export interface CareerApplication {
  id: string;
  job_id?: string | null;
  resume_id?: string | null;
  company: string;
  position: string;
  location?: string | null;
  status: ApplicationStatus;
  applied_date?: string | null;
  interview_date?: string | null;
  interview_notes?: string | null;
  salary_range?: string | null;
  job_url?: string | null;
  notes?: string | null;
  created_at: string;
  updated_at: string;
}

export interface ApplicationAnalytics {
  total_applications: number;
  by_status: Record<string, number>;
  response_rate_pct: number;
  interview_rate_pct: number;
  upcoming_interviews: CareerApplication[];
}

export interface DashboardSummary {
  resume_count: number;
  primary_resume_ats_score?: number | null;
  total_skills_tracked: number;
  saved_jobs_count: number;
  match_analyses_count: number;
  average_match_score?: number | null;
  applications_count: number;
  active_interviews_count: number;
  career_readiness_score: number;
  career_readiness_breakdown: Record<string, number>;
  skill_coverage_top: Array<{ category: string; count: number }>;
  application_status_counts: Record<string, number>;
  recent_matches: MatchAnalysis[];
  recent_activities: Array<{
    id: string;
    action_type: string;
    description: string;
    entity_type?: string | null;
    entity_id?: string | null;
    created_at: string;
  }>;
  action_recommendations: string[];
}

export interface GeneratedReport {
  id: string;
  report_type: string;
  title: string;
  reference_id?: string | null;
  file_size_bytes: number;
  created_at: string;
}
