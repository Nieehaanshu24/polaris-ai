import axios from 'axios';

const API = import.meta.env.VITE_API_URL || 'http://localhost:8000';

const api = axios.create({
  baseURL: API,
  timeout: 45000,
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    console.error('API Error:', error.response?.data || error.message);
    if (error.response?.data?.detail) {
      error.message = error.response.data.detail;
    } else if (error.response?.status === 429) {
      error.message = "RATE_LIMIT";
    } else if (error.code === 'ECONNABORTED' || error.message?.includes('timeout')) {
      error.message = "Connection timed out. The server is taking too long to respond. Please try again.";
    } else if (error.message === 'Network Error') {
      error.message = "Server connection lost. Please verify that the Polaris backend is running and reachable.";
    } else {
      error.message = "An unexpected server error occurred. Please try again or contact support@polaris.ai.";
    }
    return Promise.reject(error);
  }
);

export const pingApi = async () => {
  const res = await api.get('/api/health');
  return res.data;
};

export const screenResume = async (file, templateId, jdFile, jdText, signal) => {
  const fd = new FormData();
  fd.append('file', file);
  fd.append('template_id', templateId);
  if (jdFile) {
    fd.append('jd_file', jdFile);
  } else {
    fd.append('jd', jdText);
  }
  
  const res = await api.post('/api/screen', fd, { signal });
  return res.data;
};

export const rankCandidates = async (candidates) => {
  const res = await api.post('/api/rank', { candidates });
  return res.data;
};

export const exportCandidates = async (candidates) => {
  const res = await api.post('/api/export', { candidates });
  return res.data;
};

export const extractText = async (file) => {
  const fd = new FormData();
  fd.append('file', file);
  const res = await api.post('/api/extract', fd);
  return res.data;
};

export const screenBatchResumes = async (files, templateId, jdFile, jdText, signal) => {
  const fd = new FormData();
  files.forEach(file => {
    fd.append('files', file);
  });
  fd.append('template_id', templateId);
  if (jdFile) {
    fd.append('jd_file', jdFile);
  } else {
    fd.append('jd', jdText);
  }
  
  const res = await api.post('/api/screen/batch', fd, { signal });
  return res.data;
};

export const getBatchStatus = async (batchId, signal) => {
  const res = await api.get(`/api/screen/batch/${batchId}/status`, { signal });
  return res.data;
};

export default api;
