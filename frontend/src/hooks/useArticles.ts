/**
 * 記事データ取得用カスタムフック
 *
 * React Queryを使用した効率的なデータフェッチングとキャッシング
 */

import { useQuery } from '@tanstack/react-query';
import axios from 'axios';
import { queryKeys } from '../lib/queryClient';
import { getApiBasePath } from '../lib/runtimeConfig';
import type { Article as ApiArticle } from '../types/api';

const API_BASE_PATH = getApiBasePath();

/**
 * 記事フィルタ型定義
 */
export interface ArticleFilters {
  skip?: number;
  limit?: number;
  site?: string | null;
  min_score?: number | null;
  max_score?: number | null;
  search?: string | null;
  sort_by?: string;
  order?: string;
  start_date?: string | null;
  end_date?: string | null;
  should_adopt?: boolean | null;
  is_adopted?: boolean | null;
}

/**
 * 記事一覧レスポンス型定義
 */
export interface ArticlesResponse {
  articles: ApiArticle[];
  total: number;
}

/**
 * 記事一覧を取得
 *
 * @param filters - フィルタ条件
 * @returns React Query result
 */
export function useArticles(filters: ArticleFilters = {}) {
  return useQuery({
    queryKey: queryKeys.articles.list(filters),
    queryFn: async (): Promise<ArticlesResponse> => {
      const params = new URLSearchParams();

      // フィルタパラメータを追加
      if (filters.skip !== undefined) params.append('skip', filters.skip.toString());
      if (filters.limit !== undefined) params.append('limit', filters.limit.toString());
      if (filters.site) params.append('site', filters.site);
      if (filters.min_score !== null && filters.min_score !== undefined) {
        params.append('min_score', filters.min_score.toString());
      }
      if (filters.max_score !== null && filters.max_score !== undefined) {
        params.append('max_score', filters.max_score.toString());
      }
      if (filters.search) params.append('search', filters.search);
      if (filters.sort_by) params.append('sort_by', filters.sort_by);
      if (filters.order) params.append('order', filters.order);
      if (filters.start_date) params.append('start_date', filters.start_date);
      if (filters.end_date) params.append('end_date', filters.end_date);
      if (filters.should_adopt !== null && filters.should_adopt !== undefined) {
        params.append('should_adopt', filters.should_adopt.toString());
      }
      if (filters.is_adopted !== null && filters.is_adopted !== undefined) {
        params.append('is_adopted', filters.is_adopted.toString());
      }

      const response = await axios.get<ArticlesResponse>(
        `${API_BASE_PATH}/news/articles?${params.toString()}`
      );

      return response.data;
    },
    staleTime: 5 * 60 * 1000, // 5分間キャッシュ
  });
}

/**
 * 記事詳細を取得
 *
 * @param url - 記事URL
 * @returns React Query result
 */
export function useArticleDetail(url: string) {
  return useQuery({
    queryKey: queryKeys.articles.detail(url),
    queryFn: async (): Promise<ApiArticle> => {
      // 記事詳細APIがない場合は、記事一覧から検索
      // 将来的に専用APIがあれば置き換え
      const response = await axios.get<ArticlesResponse>(
        `${API_BASE_PATH}/news/articles?search=${encodeURIComponent(url)}&limit=1`
      );

      if (response.data.articles.length === 0) {
        throw new Error('Article not found');
      }

      return response.data.articles[0];
    },
    staleTime: 10 * 60 * 1000, // 10分間キャッシュ（詳細は変更頻度が低い）
    enabled: !!url, // URLがある場合のみクエリを実行
  });
}
