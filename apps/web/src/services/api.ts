import axios from 'axios';

const api = axios.create({
  baseURL: '/api',
  timeout: 60000,
});

api.interceptors.response.use(
  (response) => response,
  (error) => {
    console.error('API Error:', error.response?.data || error.message);
    return Promise.reject(error);
  }
);

export default api;

// ── Papers ──────────────────────────────────────────────
export const getPapers = (params?: { page?: number; pageSize?: number; search?: string; source?: string; status?: string }) =>
  api.get('/papers', { params });

export const getPaper = (id: string) => api.get(`/papers/${id}`);

export const createPaper = (data: any) => api.post('/papers', data);

export const deletePaper = (id: string) => api.delete(`/papers/${id}`);

export const analyzePaper = (id: string, data?: { text?: string }) =>
  api.post(`/papers/${id}/analyze`, data || {});

export const translatePaper = (id: string, data?: { sections?: string[] }) =>
  api.post(`/papers/${id}/translate`, data || {});

// ── Chat ────────────────────────────────────────────────
export const chatAboutPaper = (data: { paperId: string; message: string; userId?: string }) =>
  api.post('/chat', data);

export const getChatHistory = (params?: { paperId?: string; userId?: string }) =>
  api.get('/chat/history', { params });

export const clearChatHistory = () => api.delete('/chat/history');

export const setUserDirection = (direction: string) =>
  api.post('/user/direction', { direction });

export const getUserDirection = () => api.get('/user/direction');

// ── Collections ─────────────────────────────────────────
export const getCollections = () => api.get('/collections');
export const getCollection = (id: string) => api.get(`/collections/${id}`);
export const createCollection = (data: any) => api.post('/collections', data);
export const updateCollection = (id: string, data: any) => api.put(`/collections/${id}`, data);
export const deleteCollection = (id: string) => api.delete(`/collections/${id}`);
export const addPaperToCollection = (collectionId: string, paperId: string, notes?: string) =>
  api.post(`/collections/${collectionId}/papers`, { paperId, notes });
export const removePaperFromCollection = (collectionId: string, paperId: string) =>
  api.delete(`/collections/${collectionId}/papers/${paperId}`);

// ── Notes ───────────────────────────────────────────────
export const getNotes = (paperId: string) => api.get('/notes', { params: { paperId } });
export const createNote = (data: any) => api.post('/notes', data);
export const deleteNote = (id: string) => api.delete(`/notes/${id}`);

// ── Highlights ──────────────────────────────────────────
export const getHighlights = (paperId: string) => api.get('/highlights', { params: { paperId } });
export const createHighlight = (data: any) => api.post('/highlights', data);
export const deleteHighlight = (id: string) => api.delete(`/highlights/${id}`);

// ── Reading Progress ────────────────────────────────────
export const getReadingProgress = (paperId: string, userId?: string) =>
  api.get('/reading-progress', { params: { paperId, userId } });

export const saveReadingProgress = (data: { paperId: string; userId?: string; currentPage: number; totalPages: number; percentage: number }) =>
  api.post('/reading-progress', data);

export const listReadingProgress = (userId?: string, limit?: number) =>
  api.get('/reading-progress/list', { params: { userId, limit } });

// ── Crawl / Compare / Recommend / Citation ──────────────
export const crawlPapers = (data: { source?: string; categories?: string[]; query?: string; limit?: number }) =>
  api.post('/crawl', data);

export const comparePapers = (data: { paperIds: string[] }) =>
  api.post('/compare', data);

export const recommendPapers = (data: { paperId?: string; limit?: number }) =>
  api.post('/recommend', data);

export const getCitation = (paperId: string) =>
  api.get(`/papers/${paperId}/citation`);

// ── Tasks ───────────────────────────────────────────────
export const getTasks = (params?: { status?: string; limit?: number; offset?: number }) =>
  api.get('/tasks', { params });

export const getTask = (id: string) => api.get(`/tasks/${id}`);
export const createTask = (data: any) => api.post('/tasks', data);
export const deleteTask = (id: string) => api.delete(`/tasks/${id}`);

// ── Agents ──────────────────────────────────────────────
export const getAgents = () => api.get('/agents');
export const getAgent = (id: string) => api.get(`/agents/${id}`);
export const killAgent = (id: string) => api.delete(`/agents/${id}`);
export const pauseAgent = (id: string) => api.post(`/agents/${id}/pause`);
export const resumeAgent = (id: string) => api.post(`/agents/${id}/resume`);
export const getHarnessStats = () => api.get('/agents/stats');

// ── Memory ──────────────────────────────────────────────
export const getMemoryStats = () => api.get('/memory/stats');
export const compressMemory = () => api.post('/memory/compress');
export const searchRag = (query: string, topK?: number) =>
  api.get('/memory/rag/search', { params: { query, topK } });
export const getLongTermMemories = () => api.get('/memory/long-term');

// ── Scheduler ───────────────────────────────────────────
export const getScheduledTasks = () => api.get('/scheduler/tasks');
export const getScheduledTask = (id: string) => api.get(`/scheduler/tasks/${id}`);
export const createScheduledTask = (data: any) => api.post('/scheduler/tasks', data);
export const deleteScheduledTask = (id: string) => api.delete(`/scheduler/tasks/${id}`);
export const pauseScheduledTask = (id: string) => api.post(`/scheduler/tasks/${id}/pause`);
export const resumeScheduledTask = (id: string) => api.post(`/scheduler/tasks/${id}/resume`);
export const triggerScheduledTask = (id: string) => api.post(`/scheduler/tasks/${id}/trigger`);
export const getSchedulerStats = () => api.get('/scheduler/stats');

// ── Traces ──────────────────────────────────────────────
export const getTraces = () => api.get('/traces');
export const getTrace = (id: string) => api.get(`/traces/${id}`);
