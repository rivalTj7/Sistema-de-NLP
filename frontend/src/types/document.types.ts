// src/types/document.types.ts
export interface Document {
  id: number;
  uuid: string;
  user_id: number;
  filename: string;
  original_filename: string;
  file_type: string;
  file_size: number;
  upload_date: string;
  status: 'uploaded' | 'queued' | 'processing' | 'completed' | 'failed';
  word_count?: number;
  page_count?: number;
  created_at: string;
  updated_at?: string;
}

export interface UploadResponse {
  message: string;
  document_id: number;
  job_id: string;
  status: string;
}

export interface DocumentListResponse {
  documents: Document[];
  total: number;
  page: number;
  per_page: number;
}
