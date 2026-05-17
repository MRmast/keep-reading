import type { Paper, PaperAnalysis, Collection } from './paper';

export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  pageSize: number;
  hasMore: boolean;
}

export interface PaperListResponse extends PaginatedResponse<Paper> {}

export interface PaperSearchParams {
  q?: string;
  source?: string;
  category?: string;
  status?: string;
  tag?: string;
  page?: number;
  pageSize?: number;
  sortBy?: 'publishedAt' | 'createdAt' | 'title';
  sortOrder?: 'asc' | 'desc';
}

export interface CrawlRequest {
  source: string;
  categories?: string[];
  query?: string;
  limit?: number;
  dateFrom?: string;
  dateTo?: string;
}

export interface CrawlResponse {
  taskId: string;
  message: string;
}

export interface TaskStatus {
  id: string;
  type: string;
  status: 'pending' | 'running' | 'completed' | 'failed';
  progress?: number;
  result?: unknown;
  errorMessage?: string;
  createdAt: string;
  updatedAt: string;
}

export interface CreateCollectionRequest {
  name: string;
  description?: string;
  color?: string;
}

export interface AddToCollectionRequest {
  paperId: string;
  notes?: string;
}

export interface ApiError {
  code: string;
  message: string;
  details?: Record<string, unknown>;
}