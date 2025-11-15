import api from './api';
import { Document, UploadResponse } from '@/types';

class DocumentService {
  async uploadDocument(file: File): Promise<UploadResponse> {
    const formData = new FormData();
    formData.append('file', file);
    const response = await api.post<UploadResponse>('/documents', formData, {
      headers: { 'Content-Type': 'multipart/form-data' },
    });
    return response.data;
  }

  async getDocuments(limit: number = 50): Promise<Document[]> {
    const response = await api.get<{ documents: Document[]; total: number }>(
      `/documents?limit=${limit}`
    );
    return response.data.documents;
  }

  async getDocument(id: number): Promise<Document> {
    const response = await api.get<Document>(`/documents/${id}`);
    return response.data;
  }

  async deleteDocument(id: number): Promise<void> {
    await api.delete(`/documents/${id}`);
  }
}

export default new DocumentService();
