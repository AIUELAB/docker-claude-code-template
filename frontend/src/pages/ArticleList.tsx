import React, { useState, useEffect } from 'react';
import { SearchBar } from '../components/common/SearchBar';
import { FilterPanel, FilterState } from '../components/common/FilterPanel';
import { Pagination } from '../components/common/Pagination';
import { ArticleCard } from '../components/common/ArticleCard';
import { ArticleGridCard } from '../components/common/ArticleGridCard';
import { ConnectionStatus } from '../components/common/ConnectionStatus';
import { ExportModal } from '../components/common/ExportModal';
import { CreatePRModal } from '../components/common/CreatePRModal';
import { useLiveRegion } from '../components/common/LiveRegion';
import { useWebSocket } from '../hooks/useWebSocket';
import { useLocalStorage } from '../hooks/useLocalStorage';
import { useArticles } from '../hooks/useArticles';
import { getApiBasePath, getWsOrigin } from '../lib/runtimeConfig';
import type { Article as ApiArticle } from '../types/api';

const API_BASE_PATH = getApiBasePath();
const WS_BASE_ORIGIN = getWsOrigin();

type Article = ApiArticle;

/**
 * ニュース記事一覧ページ v2
 * Glassmorphism + グリーングラデーション背景 + スムーズアニメーション
 * Phase 5: LiveRegion統合（アクセシビリティ向上）
 */
export const ArticleList: React.FC = () => {
  const [isExportModalOpen, setIsExportModalOpen] = useState(false);
  const [isCreatePRModalOpen, setIsCreatePRModalOpen] = useState(false);
  const [selectedArticle, setSelectedArticle] = useState<Article | null>(null);

  // Phase 5: ライブリージョン（スクリーンリーダー通知）
  const { announce, LiveRegionComponent } = useLiveRegion();

  // 表示モード切り替え（リスト/グリッド）
  const [viewMode, setViewMode] = useState<'list' | 'grid'>(() => {
    const saved = localStorage.getItem('articleViewMode');
    return (saved as 'list' | 'grid') || 'grid'; // デフォルトはグリッド
  });

  // LocalStorageに表示モードを保存
  useEffect(() => {
    localStorage.setItem('articleViewMode', viewMode);
  }, [viewMode]);

  // フィルタ・検索・ページネーション状態
  const [currentPage, setCurrentPage] = useState(1);
  const [itemsPerPage] = useState(20);
  const [searchQuery, setSearchQuery] = useLocalStorage('articleSearchQuery', '');
  const [filters, setFilters] = useLocalStorage<FilterState>('articleFilters', {
    site: null,
    minScore: null,
    maxScore: null,
    sortBy: 'published_at',
    order: 'desc',
    startDate: null,
    endDate: null,
    shouldAdopt: null,
    isAdopted: null,
  });

  // React Queryで記事を取得（自動キャッシュ、重複排除、バックグラウンド更新）
  const { data, isLoading, error, refetch } = useArticles({
    skip: (currentPage - 1) * itemsPerPage,
    limit: itemsPerPage,
    site: filters.site || undefined,
    min_score: filters.minScore ?? undefined,
    max_score: filters.maxScore ?? undefined,
    search: searchQuery || undefined,
    sort_by: filters.sortBy,
    order: filters.order,
    start_date: filters.startDate || undefined,
    end_date: filters.endDate || undefined,
    should_adopt: filters.shouldAdopt ?? undefined,
    is_adopted: filters.isAdopted ?? undefined,
  });

  const articles = data?.articles || [];
  const total = data?.total || 0;
  const errorMessage = error ? (error as Error).message : null;

  // Phase 5: データ読み込み完了時の通知
  useEffect(() => {
    if (!isLoading && articles.length > 0) {
      announce(
        `記事の読み込みが完了しました。${total.toLocaleString()}件中${articles.length}件を表示しています。`,
        { priority: 'polite', role: 'status' }
      );
    } else if (!isLoading && articles.length === 0 && !errorMessage) {
      announce(
        '検索条件に一致する記事が見つかりませんでした。',
        { priority: 'polite', role: 'status' }
      );
    }
  }, [isLoading, articles.length, total, errorMessage, announce]);

  // Phase 5: エラー発生時の通知
  useEffect(() => {
    if (errorMessage) {
      announce(
        `エラーが発生しました: ${errorMessage}`,
        { priority: 'assertive', role: 'alert' }
      );
    }
  }, [errorMessage, announce]);

  // WebSocket接続（React Queryのrefetchを使用）
  const { status: wsStatus, reconnect } = useWebSocket({
    url: `${WS_BASE_ORIGIN}/ws/realtime`,
    onMessage: (message) => {
      console.log('WebSocket message:', message);

      // 新規発見、PR作成などで記事一覧を更新
      if (['new_discovery', 'pr_created', 'pr_merged', 'stats_updated'].includes(message.event_type)) {
        refetch(); // React Queryのrefetchを使用
      }
    },
    onConnect: () => {
      console.log('WebSocket connected');
      refetch(); // React Queryのrefetchを使用
    },
  });

  // フィルタ変更時はページを1に戻す
  const handleFilterChange = (newFilters: FilterState) => {
    setFilters(newFilters);
    setCurrentPage(1);
  };

  const handleSearchChange = (query: string) => {
    setSearchQuery(query);
    setCurrentPage(1);
  };

  const handlePageChange = (page: number) => {
    setCurrentPage(page);
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  const handleExport = async (format: 'csv' | 'json') => {
    try {
      // フィルタ条件を引き継いでエクスポートURLを構築
      const params = new URLSearchParams({
        format,
        limit: '10000', // 大量データをエクスポート
        sort_by: filters.sortBy,
        order: filters.order,
      });

      if (filters.site) params.append('site', filters.site);
      if (filters.minScore !== null) params.append('min_score', String(filters.minScore));
      if (filters.maxScore !== null) params.append('max_score', String(filters.maxScore));
      if (searchQuery) params.append('search', searchQuery);
      if (filters.startDate) params.append('start_date', filters.startDate);
      if (filters.endDate) params.append('end_date', filters.endDate);
      if (filters.shouldAdopt !== null) params.append('should_adopt', String(filters.shouldAdopt));
      if (filters.isAdopted !== null) params.append('is_adopted', String(filters.isAdopted));

      // ダウンロード処理
      const url = `${API_BASE_PATH}/news/export?${params}`;
      const link = document.createElement('a');
      link.href = url;
      link.download = `tech_articles_${new Date().toISOString().split('T')[0]}.${format}`;
      document.body.appendChild(link);
      link.click();
      document.body.removeChild(link);
    } catch (err) {
      console.error('Export failed:', err);
      alert('エクスポートに失敗しました');
    }
  };

  const handleCreatePR = (articleUrl: string) => {
    const article = articles.find((a) => a.canonical_url === articleUrl);
    if (article) {
      setSelectedArticle(article);
      setIsCreatePRModalOpen(true);
    }
  };

  const handleConfirmCreatePR = async (baseBranch: string) => {
    if (!selectedArticle) return;

    try {
      const response = await fetch(`${API_BASE_PATH}/github/create-pr`, {
        method: 'POST',
        headers: {
          'Content-Type': 'application/json',
        },
        body: JSON.stringify({
          article_url: selectedArticle.canonical_url,
          base_branch: baseBranch,
        }),
      });

      if (!response.ok) {
        throw new Error(`Failed to create PR: ${response.statusText}`);
      }

      const result = await response.json();

      // 成功メッセージを表示（簡易的にalertを使用）
      alert(`PRが正常に作成されました！\n\nPR #${result.pr_number}\n${result.pr_url}`);

      // 記事一覧を更新（React Queryのrefetchを使用）
      await refetch();
    } catch (err) {
      console.error('PR creation failed:', err);
      alert('PR作成に失敗しました');
    }
  };

  return (
    <div className="article-list-page min-h-screen py-8">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        {/* ページヘッダー - v2 Glassmorphism */}
        <div
          className="mb-8 p-6 rounded-2xl"
          style={{
            background: 'rgba(255, 255, 255, 0.15)',
            backdropFilter: 'blur(20px)',
            border: '1px solid rgba(255, 255, 255, 0.3)',
            boxShadow: '0 8px 32px 0 rgba(31, 38, 135, 0.37)',
          }}
        >
          <h1 className="text-4xl font-bold text-white mb-2">📰 ニュース記事一覧</h1>
          <p className="text-white/80">
            技術ニュース記事を評価スコアで管理・検索できます ({total.toLocaleString()}件)
          </p>
        </div>

        {/* WebSocket接続状態 */}
        <div className="mb-6">
          <ConnectionStatus status={wsStatus} onReconnect={reconnect} />
        </div>

        <div className="grid grid-cols-1 lg:grid-cols-4 gap-6">
          {/* サイドバー：フィルタパネル */}
          <div className="lg:col-span-1">
            <FilterPanel filters={filters} onChange={handleFilterChange} />
          </div>

          {/* メインコンテンツ */}
          <div className="lg:col-span-3 space-y-6">
            {/* 検索バー - v2 Glassmorphism */}
            <div
              className="p-4 rounded-xl"
              style={{
                background: 'rgba(255, 255, 255, 0.15)',
                backdropFilter: 'blur(20px)',
                border: '1px solid rgba(255, 255, 255, 0.3)',
              }}
            >
              <SearchBar value={searchQuery} onChange={handleSearchChange} />
            </div>

            {/* 統計表示とエクスポートボタン - v2 */}
            <div
              className="p-4 rounded-xl"
              style={{
                background: 'rgba(255, 255, 255, 0.15)',
                backdropFilter: 'blur(20px)',
                border: '1px solid rgba(255, 255, 255, 0.3)',
              }}
            >
              <div className="flex items-center justify-between flex-wrap gap-4">
                <div className="text-sm text-white/90">
                  <span className="font-semibold text-white">{total.toLocaleString()}</span>{' '}
                  件の記事が見つかりました
                </div>
                <div className="flex items-center space-x-4 flex-wrap gap-2">
                  {/* 表示モード切り替えボタン */}
                  <div className="flex rounded-lg">
                    <button
                      onClick={() => setViewMode('list')}
                      className="px-4 py-2 text-sm font-medium rounded-l-lg transition-all duration-200 hover:scale-105"
                      style={{
                        background: viewMode === 'list'
                          ? 'linear-gradient(135deg, rgba(16, 185, 129, 0.4) 0%, rgba(52, 211, 153, 0.4) 100%)'
                          : 'rgba(255, 255, 255, 0.15)',
                        backdropFilter: 'blur(10px)',
                        border: '1px solid rgba(255, 255, 255, 0.3)',
                        color: 'white',
                      }}
                    >
                      📋 リスト
                    </button>
                    <button
                      onClick={() => setViewMode('grid')}
                      className="px-4 py-2 text-sm font-medium rounded-r-lg transition-all duration-200 hover:scale-105"
                      style={{
                        background: viewMode === 'grid'
                          ? 'linear-gradient(135deg, rgba(16, 185, 129, 0.4) 0%, rgba(52, 211, 153, 0.4) 100%)'
                          : 'rgba(255, 255, 255, 0.15)',
                        backdropFilter: 'blur(10px)',
                        border: '1px solid rgba(255, 255, 255, 0.3)',
                        borderLeft: 'none',
                        color: 'white',
                      }}
                    >
                      🎴 グリッド
                    </button>
                  </div>

                  {/* エクスポートボタン */}
                  <button
                    onClick={() => setIsExportModalOpen(true)}
                    className="inline-flex items-center px-4 py-2 rounded-lg text-sm font-medium text-white transition-all duration-200 hover:scale-105"
                    style={{
                      background: 'rgba(255, 255, 255, 0.2)',
                      backdropFilter: 'blur(10px)',
                      border: '1px solid rgba(255, 255, 255, 0.3)',
                    }}
                  >
                    <svg
                      className="-ml-1 mr-2 h-4 w-4"
                      fill="none"
                      stroke="currentColor"
                      viewBox="0 0 24 24"
                    >
                      <path
                        strokeLinecap="round"
                        strokeLinejoin="round"
                        strokeWidth={2}
                        d="M4 16v1a3 3 0 003 3h10a3 3 0 003-3v-1m-4-4l-4 4m0 0l-4-4m4 4V4"
                      />
                    </svg>
                    エクスポート
                  </button>
                </div>
              </div>
            </div>

            {/* エラー表示 - v2 */}
            {errorMessage && (
              <div
                className="rounded-2xl p-6"
                style={{
                  background: 'linear-gradient(135deg, rgba(239, 68, 68, 0.3) 0%, rgba(248, 113, 113, 0.3) 100%)',
                  backdropFilter: 'blur(20px)',
                  border: '1px solid rgba(255, 255, 255, 0.3)',
                  boxShadow: '0 8px 32px 0 rgba(239, 68, 68, 0.4)',
                }}
              >
                <div className="flex items-center">
                  <svg
                    className="w-8 h-8 text-white mr-3"
                    fill="none"
                    stroke="currentColor"
                    viewBox="0 0 24 24"
                  >
                    <path
                      strokeLinecap="round"
                      strokeLinejoin="round"
                      strokeWidth={2}
                      d="M12 8v4m0 4h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
                    />
                  </svg>
                  <div>
                    <h3 className="text-lg font-semibold text-white mb-1">エラーが発生しました</h3>
                    <p className="text-white/80 text-sm">{errorMessage}</p>
                  </div>
                </div>
              </div>
            )}

            {/* ローディング - v2 */}
            {isLoading && (
              <div
                className="p-12 rounded-2xl text-center"
                style={{
                  background: 'rgba(255, 255, 255, 0.15)',
                  backdropFilter: 'blur(20px)',
                  border: '1px solid rgba(255, 255, 255, 0.3)',
                }}
              >
                <svg
                  className="animate-spin h-12 w-12 mx-auto mb-4 text-white"
                  xmlns="http://www.w3.org/2000/svg"
                  fill="none"
                  viewBox="0 0 24 24"
                >
                  <circle
                    className="opacity-25"
                    cx="12"
                    cy="12"
                    r="10"
                    stroke="currentColor"
                    strokeWidth="4"
                  ></circle>
                  <path
                    className="opacity-75"
                    fill="currentColor"
                    d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
                  ></path>
                </svg>
                <p className="text-white text-lg font-medium">読み込み中...</p>
              </div>
            )}

            {/* 記事一覧 */}
            {!isLoading && !errorMessage && (
              <>
                {articles.length === 0 ? (
                  /* 空状態 - v2 */
                  <div
                    className="p-12 rounded-2xl text-center"
                    style={{
                      background: 'rgba(255, 255, 255, 0.15)',
                      backdropFilter: 'blur(20px)',
                      border: '1px solid rgba(255, 255, 255, 0.3)',
                    }}
                  >
                    <svg
                      className="mx-auto h-16 w-16 text-white/85 mb-4"
                      fill="none"
                      stroke="currentColor"
                      viewBox="0 0 24 24"
                    >
                      <path
                        strokeLinecap="round"
                        strokeLinejoin="round"
                        strokeWidth={2}
                        d="M9.172 16.172a4 4 0 015.656 0M9 10h.01M15 10h.01M21 12a9 9 0 11-18 0 9 9 0 0118 0z"
                      />
                    </svg>
                    <h3 className="text-xl font-semibold text-white mb-2">記事が見つかりません</h3>
                    <p className="text-white/90">
                      検索条件を変更してもう一度お試しください
                    </p>
                  </div>
                ) : viewMode === 'list' ? (
                  // リスト表示（既存のArticleCard - 縦1列）
                  <div className="grid grid-cols-1 gap-6">
                    {articles.map((article) => (
                      <ArticleCard
                        key={article.canonical_url}
                        article={article}
                        onCreatePR={handleCreatePR}
                      />
                    ))}
                  </div>
                ) : (
                  // グリッド表示（新規ArticleGridCard - レスポンシブ2-3列）
                  <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
                    {articles.map((article) => (
                      <ArticleGridCard
                        key={article.canonical_url}
                        article={article}
                        onCreatePR={handleCreatePR}
                      />
                    ))}
                  </div>
                )}

                {/* ページネーション - v2 Glassmorphism */}
                {total > itemsPerPage && (
                  <Pagination
                    currentPage={currentPage}
                    totalItems={total}
                    itemsPerPage={itemsPerPage}
                    onPageChange={handlePageChange}
                  />
                )}
              </>
            )}
          </div>
        </div>

        {/* エクスポートモーダル */}
        <ExportModal
          isOpen={isExportModalOpen}
          onClose={() => setIsExportModalOpen(false)}
          onExport={handleExport}
          totalArticles={total}
        />

        {/* PR作成モーダル */}
        {selectedArticle && (
          <CreatePRModal
            isOpen={isCreatePRModalOpen}
            onClose={() => {
              setIsCreatePRModalOpen(false);
              setSelectedArticle(null);
            }}
            onConfirm={handleConfirmCreatePR}
            articleTitle={selectedArticle.title}
          />
        )}

        {/* Phase 5: スクリーンリーダー用ライブリージョン */}
        {LiveRegionComponent}
      </div>
    </div>
  );
};

export default ArticleList;
