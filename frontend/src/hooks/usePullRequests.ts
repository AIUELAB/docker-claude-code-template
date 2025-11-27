/**
 * PRデータ取得用カスタムフック
 *
 * React Queryを使用した効率的なPRデータフェッチングとキャッシング
 */

import { useQuery } from '@tanstack/react-query';
import axios from 'axios';
import { queryKeys } from '../lib/queryClient';
import { getApiBasePath } from '../lib/runtimeConfig';

const API_BASE_PATH = getApiBasePath();

/**
 * PRフィルタ型定義
 */
export interface PRFilters {
  article_url?: string | null;
  status?: 'open' | 'closed' | 'merged' | null;
  limit?: number;
}

/**
 * PR型定義
 */
export interface PullRequest {
  article_url: string;
  pr_number: number;
  pr_url: string;
  branch_name: string;
  created_at: string;
  merged_at: string | null;
  status: 'open' | 'closed' | 'merged';
}

/**
 * PR統計情報型定義
 */
export interface PRStats {
  total_prs: number;
  prs_by_status: {
    open?: number;
    closed?: number;
    merged?: number;
  };
  recent_prs: number;
}

/**
 * PRリストを取得
 *
 * @param filters - フィルタ条件
 * @returns React Query result
 */
export function usePullRequests(filters: PRFilters = {}) {
  return useQuery({
    queryKey: queryKeys.prs.list(filters),
    queryFn: async (): Promise<PullRequest[]> => {
      const params = new URLSearchParams();

      if (filters.article_url) params.append('article_url', filters.article_url);
      if (filters.status) params.append('status', filters.status);
      if (filters.limit !== undefined) params.append('limit', filters.limit.toString());

      const response = await axios.get<PullRequest[]>(
        `${API_BASE_PATH}/github/prs?${params.toString()}`
      );

      return response.data;
    },
    staleTime: 3 * 60 * 1000, // 3分間キャッシュ
  });
}

/**
 * PR詳細を取得
 *
 * @param prNumber - PR番号
 * @returns React Query result
 */
export function usePullRequestDetail(prNumber: number) {
  return useQuery({
    queryKey: queryKeys.prs.detail(prNumber),
    queryFn: async () => {
      const response = await axios.get(
        `${API_BASE_PATH}/github/pr-details/${prNumber}`
      );

      return response.data;
    },
    staleTime: 5 * 60 * 1000, // 5分間キャッシュ
    enabled: prNumber > 0, // PR番号が有効な場合のみクエリを実行
  });
}

/**
 * PR統計情報を取得
 *
 * @returns React Query result
 */
export function usePRStats() {
  return useQuery({
    queryKey: queryKeys.prs.stats(),
    queryFn: async (): Promise<PRStats> => {
      const response = await axios.get<PRStats>(`${API_BASE_PATH}/github/stats`);
      return response.data;
    },
    staleTime: 10 * 60 * 1000, // 10分間キャッシュ（統計は変更頻度が低い）
  });
}
