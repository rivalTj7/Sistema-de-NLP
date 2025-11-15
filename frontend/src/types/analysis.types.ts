// src/types/analysis.types.ts
export interface Scores {
  completeness: number;
  relevance: number;
  depth: number;
  global: number;
}

export interface SectionScore {
  [sectionName: string]: number;
}

export interface Analysis {
  id: number;
  document_id: number;
  job_id: string;
  status: 'queued' | 'processing' | 'completed' | 'failed';
  started_at?: string;
  completed_at?: string;
  processing_time_seconds?: number;
  error_message?: string;
  
  // Scores
  scores?: Scores;
  sections_detected?: any;
  sections_scores?: SectionScore;
  
  // Feedback
  feedback_text?: string;
  recommendations?: string[];
  
  // Metadata
  created_at: string;
  updated_at?: string;
}

export interface AnalysisStatus {
  job_id: string;
  status: 'queued' | 'processing' | 'completed' | 'failed';
  started_at?: string;
  completed_at?: string;
  processing_time_seconds?: number;
  error_message?: string;
  progress_percentage?: number;
  current_step?: string;
}

export interface AnalysisResult extends Analysis {
  document?: {
    id: number;
    filename: string;
    original_filename: string;
  };
}
