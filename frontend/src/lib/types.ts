export type ResolutionOption = "720p" | "1080p" | "1440p" | "2160p";

export interface User {
  id: string;
  email: string;
  full_name: string;
  plan: "free" | "premium";
  credits_balance: number;
  monthly_jobs_used: number;
  created_at: string;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export interface AnimeStyle {
  id: string;
  name: string;
  tagline: string;
  description: string;
  default_prompt: string;
  accent_from: string;
  accent_to: string;
  tags: string[];
  recommended_for: string;
}

export interface ResolutionSpec {
  id: ResolutionOption;
  label: string;
  width: number;
  height: number;
  premium: boolean;
  credit_multiplier: number;
}

export interface ProcessingStageSpec {
  index: number;
  key: string;
  label: string;
}

export interface PlanLimits {
  name: string;
  price_usd_monthly: number;
  max_duration_seconds: number;
  monthly_jobs: number;
  monthly_credits: number;
  allows_4k: boolean;
  allows_1440p: boolean;
  retention_hours: number;
  features: string[];
}

export interface AppCapabilities {
  ai_provider: string;
  is_demo_mode: boolean;
  demo_banner: string | null;
  max_upload_mb: number;
  supported_formats: string[];
  supported_resolutions: ResolutionSpec[];
  processing_stages: ProcessingStageSpec[];
  plans: Record<"free" | "premium", PlanLimits>;
}

export interface VideoAsset {
  id: string;
  original_filename: string;
  content_type: string;
  file_size_bytes: number;
  duration_seconds: number;
  width: number;
  height: number;
  fps: number;
  has_audio: boolean;
  codec: string;
  preview_url: string | null;
  expires_at: string | null;
  created_at: string;
}

export interface JobLogEntry {
  timestamp: string;
  stage: number;
  message: string;
}

export interface ConversionJob {
  id: string;
  video_id: string;
  style_id: string;
  style_name: string;
  prompt: string;
  target_resolution: ResolutionOption;
  preserve_audio: boolean;
  trim_start: number;
  trim_end: number | null;
  provider_used: string;
  is_demo_mode: boolean;
  status: "queued" | "processing" | "completed" | "failed" | "expired";
  stage_index: number;
  stage_label: string;
  progress_percent: number;
  eta_seconds: number | null;
  retry_count: number;
  error_message: string | null;
  logs: JobLogEntry[];
  total_segments: number;
  completed_segments: number;
  upscaled_with_ai: boolean;
  credits_charged: number;
  output_width: number | null;
  output_height: number | null;
  output_fps: number | null;
  output_duration_seconds: number | null;
  output_file_size_bytes: number | null;
  output_muted_size_bytes: number | null;
  output_1080p_size_bytes: number | null;
  original_video_url: string | null;
  anime_video_url: string | null;
  preview_original_url: string | null;
  preview_anime_url: string | null;
  download_urls: Record<string, string>;
  expires_at: string | null;
  started_at: string | null;
  completed_at: string | null;
  created_at: string;
  updated_at: string;
}

export interface CreditEntry {
  id: string;
  job_id: string | null;
  delta: number;
  reason: string;
  created_at: string;
}

export interface DashboardSummary {
  user: User;
  plan_limits: PlanLimits;
  is_demo_mode: boolean;
  ai_provider: string;
  total_jobs: number;
  completed_jobs: number;
  active_jobs: number;
  failed_jobs: number;
  recent_jobs: ConversionJob[];
  recent_transactions: CreditEntry[];
}
