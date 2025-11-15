import api from './api';
import { Analysis, AnalysisStatus } from '@/types';

class AnalysisService {
  async getAnalysis(jobId: string): Promise<Analysis> {
    const response = await api.get<Analysis>(`/analyses/${jobId}`);
    return response.data;
  }

  async getAnalysisStatus(jobId: string): Promise<AnalysisStatus> {
    const response = await api.get<AnalysisStatus>(`/analyses/${jobId}/status`);
    return response.data;
  }

  async waitForAnalysis(
    jobId: string,
    onProgress?: (status: AnalysisStatus) => void
  ): Promise<Analysis> {
    const poll = async (): Promise<Analysis> => {
      const status = await this.getAnalysisStatus(jobId);
      if (onProgress) onProgress(status);
      if (status.status === 'completed') {
        return await this.getAnalysis(jobId);
      }
      if (status.status === 'failed') {
        throw new Error(status.error_message || 'Analysis failed');
      }
      await new Promise(resolve => setTimeout(resolve, 3000));
      return poll();
    };
    return poll();
  }
}

export default new AnalysisService();
