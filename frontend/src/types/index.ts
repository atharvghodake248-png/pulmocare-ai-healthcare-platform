export type UserRole = "admin" | "doctor" | "patient";

export interface User {
  id: number;
  email: string;
  role: UserRole;
  full_name: string;
  phone?: string | null;
  is_active: boolean;
  created_at: string;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export interface XrayAnalysisItem {
  id: number;
  original_filename: string;
  analysis_status: "pending" | "completed" | "model_unavailable" | "failed";
  model_name: string;
  model_version: string;
  labels?: string[];
  predictions: Record<string, number> | null;
  top_finding: string | null;
  limitations_notice: string;
  error_message?: string | null;
  analyzed_at?: string | null;
  created_at?: string;
}

export interface DoctorDirectoryItem {
  doctor_id: number;
  user_id: number;
  full_name: string;
  qualifications: string;
  university: string;
  graduation_year: number;
  experience_years: number;
  specialization: string;
  conditions_treated?: string | null;
  location?: string | null;
  consultation_fee: number;
  bio?: string | null;
  average_rating: number;
  total_reviews: number;
  availability: { day_of_week: number; start_time: string; end_time: string }[];
}
