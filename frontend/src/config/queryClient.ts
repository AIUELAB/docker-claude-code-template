/**
 * React Query設定 - Phase 20A.2
 *
 * パフォーマンス最適化のための包括的なキャッシュ戦略
 */

import { QueryClient, QueryCache, MutationCache } from '@tanstack/react-query';

/**
 * キャッシュ戦略
 *
 * - staleTime: データが古いと見なされるまでの時間
 * - cacheTime: キャッシュがメモリに保持される時間
 * - refetchOnWindowFocus: ウィンドウフォーカス時の再取得
 * - retry: 失敗時のリトライ回数
 */

// デフォルト設定
const DEFAULT_STALE_TIME = 5 * 60 * 1000; // 5分
const DEFAULT_CACHE_TIME = 10 * 60 * 1000; // 10分

// データタイプ別のキャッシュ戦略
export const CACHE_STRATEGIES = {
  // リポジトリデータ - あまり変更されない
  repositories: {
    staleTime: 30 * 60 * 1000, // 30分
    cacheTime: 60 * 60 * 1000, // 1時間
    refetchOnWindowFocus: false,
  },

  // 記事データ - 定期的に更新される
  articles: {
    staleTime: 10 * 60 * 1000, // 10分
    cacheTime: 30 * 60 * 1000, // 30分
    refetchOnWindowFocus: true,
  },

  // 発見データ - リアルタイム性が重要
  discoveries: {
    staleTime: 2 * 60 * 1000, // 2分
    cacheTime: 10 * 60 * 1000, // 10分
    refetchOnWindowFocus: true,
  },

  // 統計データ - リアルタイムではない
  statistics: {
    staleTime: 15 * 60 * 1000, // 15分
    cacheTime: 30 * 60 * 1000, // 30分
    refetchOnWindowFocus: false,
  },

  // 更新データ - 頻繁に変更される
  updates: {
    staleTime: 1 * 60 * 1000, // 1分
    cacheTime: 5 * 60 * 1000, // 5分
    refetchOnWindowFocus: true,
  },

  // 貢献データ - あまり変更されない
  contributions: {
    staleTime: 20 * 60 * 1000, // 20分
    cacheTime: 40 * 60 * 1000, // 40分
    refetchOnWindowFocus: false,
  },
};

/**
 * QueryClient インスタンス作成
 */
export const queryClient = new QueryClient({
  queryCache: new QueryCache({
    onError: (error, query) => {
      console.error(`Query error in ${query.queryKey}:`, error);
    },
    onSuccess: (data, query) => {
      console.debug(`Query success for ${query.queryKey}`);
    },
  }),

  mutationCache: new MutationCache({
    onError: (error, _variables, _context, mutation) => {
      console.error(`Mutation error:`, error);
    },
  }),

  defaultOptions: {
    queries: {
      // デフォルト設定
      staleTime: DEFAULT_STALE_TIME,
      // gcTime: DEFAULT_CACHE_TIME, // v5から名称変更
      refetchOnWindowFocus: false,
      refetchOnReconnect: true,
      refetchOnMount: true,
      retry: 2,
      retryDelay: (attemptIndex) => Math.min(1000 * 2 ** attemptIndex, 30000),

      // エラーハンドリング
      throwOnError: false,

      // ネットワーク最適化
      networkMode: 'online',
    },

    mutations: {
      retry: 1,
      networkMode: 'online',
    },
  },
});

/**
 * Query Keys - 一元管理
 */
export const queryKeys = {
  repositories: {
    all: ['repositories'] as const,
    lists: () => [...queryKeys.repositories.all, 'list'] as const,
    list: (filters: Record<string, any>) =>
      [...queryKeys.repositories.lists(), filters] as const,
    details: () => [...queryKeys.repositories.all, 'detail'] as const,
    detail: (id: string) => [...queryKeys.repositories.details(), id] as const,
    filters: ['repositories', 'filters'] as const,
  },

  articles: {
    all: ['articles'] as const,
    lists: () => [...queryKeys.articles.all, 'list'] as const,
    list: (filters: Record<string, any>) =>
      [...queryKeys.articles.lists(), filters] as const,
  },

  discoveries: {
    all: ['discoveries'] as const,
    lists: () => [...queryKeys.discoveries.all, 'list'] as const,
    list: (filters: Record<string, any>) =>
      [...queryKeys.discoveries.lists(), filters] as const,
  },

  updates: {
    all: ['updates'] as const,
    lists: () => [...queryKeys.updates.all, 'list'] as const,
    list: (filters: Record<string, any>) =>
      [...queryKeys.updates.lists(), filters] as const,
    stats: ['updates', 'stats'] as const,
  },

  contributions: {
    all: ['contributions'] as const,
    lists: () => [...queryKeys.contributions.all, 'list'] as const,
    list: (filters: Record<string, any>) =>
      [...queryKeys.contributions.lists(), filters] as const,
    stats: ['contributions', 'stats'] as const,
  },
};

/**
 * プリフェッチ戦略
 */
export const prefetchStrategies = {
  /**
   * 次のページをプリフェッチ
   */
  async prefetchNextPage(
    page: number,
    queryKeyBase: readonly unknown[],
    fetchFn: (page: number) => Promise<any>
  ) {
    const nextPage = page + 1;
    await queryClient.prefetchQuery({
      queryKey: [...queryKeyBase, nextPage],
      queryFn: () => fetchFn(nextPage),
    });
  },

  /**
   * 関連データをプリフェッチ
   */
  async prefetchRelatedData(
    relatedKeys: Array<{ key: readonly unknown[]; fn: () => Promise<any> }>
  ) {
    await Promise.all(
      relatedKeys.map(({ key, fn }) =>
        queryClient.prefetchQuery({
          queryKey: key,
          queryFn: fn,
        })
      )
    );
  },
};

/**
 * キャッシュ無効化ヘルパー
 */
export const invalidateQueries = {
  /**
   * リポジトリ関連のキャッシュを無効化
   */
  repositories: () => {
    queryClient.invalidateQueries({ queryKey: queryKeys.repositories.all });
  },

  /**
   * 記事関連のキャッシュを無効化
   */
  articles: () => {
    queryClient.invalidateQueries({ queryKey: queryKeys.articles.all });
  },

  /**
   * 発見関連のキャッシュを無効化
   */
  discoveries: () => {
    queryClient.invalidateQueries({ queryKey: queryKeys.discoveries.all });
  },

  /**
   * 更新関連のキャッシュを無効化
   */
  updates: () => {
    queryClient.invalidateQueries({ queryKey: queryKeys.updates.all });
  },

  /**
   * 貢献関連のキャッシュを無効化
   */
  contributions: () => {
    queryClient.invalidateQueries({ queryKey: queryKeys.contributions.all });
  },

  /**
   * すべてのキャッシュを無効化
   */
  all: () => {
    queryClient.invalidateQueries();
  },
};

/**
 * キャッシュ統計取得
 */
export function getCacheStats() {
  const cache = queryClient.getQueryCache();
  const queries = cache.getAll();

  return {
    totalQueries: queries.length,
    activeQueries: queries.filter((q) => q.state.fetchStatus === 'fetching').length,
    cachedQueries: queries.filter((q) => q.state.data !== undefined).length,
    staleQueries: queries.filter((q) => q.isStale()).length,
    cacheSize: new Blob([JSON.stringify(queries.map((q) => q.state.data))]).size,
  };
}

/**
 * キャッシュクリア
 */
export function clearCache() {
  queryClient.clear();
  console.log('Cache cleared successfully');
}
