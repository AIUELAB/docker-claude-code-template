import { useQuery } from '@tanstack/react-query';
import { getApiBasePath } from '../lib/runtimeConfig';

const API_BASE_PATH = getApiBasePath();

interface MCPServer {
  name: string;
  type: string;
  version?: string;
  path?: string;
}

interface MCPClient {
  name: string;
  type: string;
  version?: string;
}

interface ProjectInfo {
  projectPath: string;
  projectName: string;
  stack: string[];
  detectedExtensions: string[];
  mcpServersDetected: MCPServer[];
  mcpClientsUsed: MCPClient[];
  status: string;
  configFiles: string[];
  lastScanAt: string | null;
}

interface ProjectMatrixResponse {
  projects: ProjectInfo[];
  total: number;
}

interface AdoptionHistoryItem {
  timestamp: string | null;
  url: string;
  title: string;
  site: string;
  score: number;
  github_issue: string | null;
  status: string;
}

interface AdoptionHistoryResponse {
  history: AdoptionHistoryItem[];
  total: number;
  page: number;
  per_page: number;
  total_pages: number;
  has_next: boolean;
  has_previous: boolean;
}

interface ProjectMatrixFilters {
  sortBy?: string;
  order?: string;
}

export const useProjectMatrix = (filters?: ProjectMatrixFilters) => {
  return useQuery<ProjectMatrixResponse>({
    queryKey: ['extensions', 'matrix', filters],
    queryFn: async () => {
      const params = new URLSearchParams();
      if (filters?.sortBy) params.append('sort_by', filters.sortBy);
      if (filters?.order) params.append('order', filters.order);

      const url = `${API_BASE_PATH}/extensions/matrix${params.toString() ? `?${params}` : ''}`;
      const response = await fetch(url);
      if (!response.ok) throw new Error('Failed to fetch project matrix');
      return response.json();
    },
    staleTime: 5 * 60 * 1000, // 5分間は fresh
    gcTime: 30 * 60 * 1000, // 30分間キャッシュ保持
  });
};

interface AdoptionHistoryFilters {
  site?: string;
  minScore?: number;
  maxScore?: number;
  sortBy?: string;
  order?: string;
  page?: number;
  perPage?: number;
}

export const useAdoptionHistory = (filters?: AdoptionHistoryFilters) => {
  return useQuery<AdoptionHistoryResponse>({
    queryKey: ['extensions', 'history', filters],
    queryFn: async () => {
      const params = new URLSearchParams();
      if (filters?.site) params.append('site', filters.site);
      if (filters?.minScore !== undefined) params.append('min_score', String(filters.minScore));
      if (filters?.maxScore !== undefined) params.append('max_score', String(filters.maxScore));
      if (filters?.sortBy) params.append('sort_by', filters.sortBy);
      if (filters?.order) params.append('order', filters.order);
      if (filters?.page !== undefined) params.append('page', String(filters.page));
      if (filters?.perPage !== undefined) params.append('per_page', String(filters.perPage));

      const url = `${API_BASE_PATH}/extensions/history${params.toString() ? `?${params}` : ''}`;
      const response = await fetch(url);
      if (!response.ok) throw new Error('Failed to fetch adoption history');
      return response.json();
    },
    staleTime: 5 * 60 * 1000,
    gcTime: 30 * 60 * 1000,
  });
};

interface RescanResponse extends ProjectMatrixResponse {
  scan_completed_at: string;
  scan_duration_seconds: number;
}

export const useRescanMatrix = () => {
  return {
    rescan: async (): Promise<RescanResponse> => {
      const url = `${API_BASE_PATH}/extensions/matrix/rescan`;
      const response = await fetch(url, { method: 'POST' });
      if (!response.ok) throw new Error('Failed to rescan project matrix');
      return response.json();
    },
  };
};
