import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { AdvancedFilter } from '../components/filters/AdvancedFilter';
import { useDiscoveryFilters } from '../hooks/useDiscoveryFilters';
import { Pagination } from '../components/common/Pagination';
import { getApiBasePath } from '../lib/runtimeConfig';

const API_BASE_PATH = getApiBasePath();

interface Repository {
  id: string;
  title: string;
  url: string;
  source: string;
  category: string | null;
  package_name: string | null;
  description: string | null;
  total_score: number;
  popularity_score: number | null;
  quality_score: number | null;
  security_score: number | null;
  compatibility_score: number | null;
  github_stars: number | null;
  github_url: string | null;
  documentation_url: string | null;
  status: string;
  discovered_at: string;
  evaluated_at: string | null;
  // 翻訳キャッシュ（Phase 1-2: コスト削減）
  title_ja: string | null;
  description_ja: string | null;
  translated_at: string | null;
}

interface RepositoriesResponse {
  items: Repository[];
  total: number;
  skip: number;
  limit: number;
}

const fetchRepositories = async (params: Record<string, string | number>): Promise<RepositoriesResponse> => {
  const queryParams = new URLSearchParams();

  Object.entries(params).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== '') {
      queryParams.append(key, String(value));
    }
  });

  const response = await fetch(`${API_BASE_PATH}/repositories?${queryParams}`);

  if (!response.ok) {
    throw new Error('リポジトリの取得に失敗しました');
  }

  return response.json();
};

/**
 * GitHubリポジトリ一覧ページ
 * Glassmorphism + パープルグラデーション背景 + スムーズアニメーション
 */
export const Repositories: React.FC = () => {
  const [currentPage, setCurrentPage] = useState(1);
  const [itemsPerPage] = useState(10000);

  const { filters, setFilters, resetFilters, apiParams, activeFilterCount } = useDiscoveryFilters();

  // データ取得
  const { data, isLoading, error, refetch } = useQuery({
    queryKey: ['repositories', apiParams, currentPage, itemsPerPage],
    queryFn: () => fetchRepositories({
      ...apiParams,
      page: currentPage,
      page_size: itemsPerPage,
    }),
    refetchInterval: 30000, // 30秒ごとに自動更新
  });

  const repositories = data?.items || [];
  const total = data?.total || 0;

  const handlePageChange = (page: number) => {
    setCurrentPage(page);
    window.scrollTo({ top: 0, behavior: 'smooth' });
  };

  // スコアバッジのスタイル（パープルグラデーション）
  const getScoreBadgeClass = (score: number) => {
    if (score >= 80) return 'linear-gradient(135deg, rgba(139, 92, 246, 0.5) 0%, rgba(196, 181, 253, 0.5) 100%)';
    if (score >= 60) return 'linear-gradient(135deg, rgba(139, 92, 246, 0.4) 0%, rgba(196, 181, 253, 0.4) 100%)';
    if (score >= 40) return 'linear-gradient(135deg, rgba(139, 92, 246, 0.3) 0%, rgba(196, 181, 253, 0.3) 100%)';
    return 'linear-gradient(135deg, rgba(139, 92, 246, 0.2) 0%, rgba(196, 181, 253, 0.2) 100%)';
  };

  // ソースバッジのスタイル
  const getSourceIcon = (source: string) => {
    const icons: Record<string, string> = {
      openai_official: '🤖',
      anthropic: '🔮',
      cursor: '✨',
      youtube: '📺',
      github: '⚡',
      qiita: '📘',
      zenn: '⚡',
    };
    return icons[source] || '🔍';
  };

  return (
    <div className="repositories-page min-h-screen py-8">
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
          <h1 className="text-4xl font-bold text-white mb-2 flex items-center gap-3">
            📦 リポジトリデータベース
            {activeFilterCount > 0 && (
              <span
                className="text-sm font-medium px-3 py-1 rounded-full"
                style={{
                  background: 'linear-gradient(135deg, rgba(139, 92, 246, 0.3) 0%, rgba(196, 181, 253, 0.3) 100%)',
                  backdropFilter: 'blur(10px)',
                  border: '1px solid rgba(255, 255, 255, 0.3)',
                }}
              >
                {activeFilterCount}個のフィルター適用中
              </span>
            )}
          </h1>
          <p className="text-white/80">
            {isLoading ? '読み込み中...' : `${total}件のリポジトリを発見`}
          </p>
        </div>

        {/* フィルター */}
        <div className="mb-6">
          <AdvancedFilter
            filters={filters}
            onChange={setFilters}
            onReset={resetFilters}
          />
        </div>

        {/* エラー表示 - v2 */}
        {error && (
          <div
            className="rounded-2xl p-6 mb-6"
            style={{
              background: 'linear-gradient(135deg, rgba(239, 68, 68, 0.3) 0%, rgba(248, 113, 113, 0.3) 100%)',
              backdropFilter: 'blur(20px)',
              border: '1px solid rgba(255, 255, 255, 0.3)',
              boxShadow: '0 8px 32px 0 rgba(239, 68, 68, 0.4)',
            }}
          >
            <div className="flex items-center justify-between">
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
                  <p className="text-white/80 text-sm">{(error as Error).message}</p>
                </div>
              </div>
              <button
                onClick={() => refetch()}
                className="px-4 py-2 rounded-lg text-white text-sm font-medium transition-all duration-200 hover:scale-105"
                style={{
                  background: 'rgba(255, 255, 255, 0.2)',
                  backdropFilter: 'blur(10px)',
                  border: '1px solid rgba(255, 255, 255, 0.3)',
                }}
              >
                再試行
              </button>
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
            <p className="text-white text-lg font-medium">リポジトリを読み込み中...</p>
          </div>
        )}

        {/* リポジトリリスト */}
        {!isLoading && !error && (
          <>
            {repositories.length === 0 ? (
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
                <h3 className="text-xl font-semibold text-white mb-2">
                  リポジトリが見つかりませんでした
                </h3>
                <p className="text-white/90 mb-4">
                  フィルター条件を変更してもう一度お試しください
                </p>
                <button
                  onClick={resetFilters}
                  className="px-6 py-2 rounded-lg text-white font-medium transition-all duration-200 hover:scale-105"
                  style={{
                    background: 'linear-gradient(135deg, rgba(139, 92, 246, 0.4) 0%, rgba(196, 181, 253, 0.4) 100%)',
                    backdropFilter: 'blur(10px)',
                    border: '1px solid rgba(255, 255, 255, 0.3)',
                  }}
                >
                  フィルターをリセット
                </button>
              </div>
            ) : (
              <div className="space-y-4">
                {repositories.map((repo) => (
                  <div
                    key={repo.id}
                    className="repository-card rounded-xl p-6 transition-all duration-300 hover:scale-[1.02] hover:shadow-2xl group relative overflow-hidden"
                    style={{
                      background: 'linear-gradient(135deg, rgba(139, 92, 246, 0.15) 0%, rgba(196, 181, 253, 0.15) 100%)',
                      backdropFilter: 'blur(20px)',
                      border: '1px solid rgba(255, 255, 255, 0.3)',
                      boxShadow: '0 8px 32px 0 rgba(31, 38, 135, 0.37)',
                    }}
                  >
                    {/* ホバー時のグロー効果 */}
                    <div
                      className="absolute inset-0 opacity-0 group-hover:opacity-100 transition-opacity duration-500"
                      style={{
                        background: 'linear-gradient(135deg, rgba(255,255,255,0.1) 0%, rgba(255,255,255,0.05) 100%)',
                      }}
                    />

                    <div className="flex items-start justify-between relative z-10">
                      <div className="flex-1">
                        {/* タイトルとバッジ */}
                        <div className="flex items-center gap-3 mb-3 flex-wrap">
                          <h3 className="text-xl font-bold text-white">
                            {repo.title_ja || repo.title}
                          </h3>
                          {/* 総合スコアバッジ */}
                          <div
                            className="inline-flex items-center px-3 py-1 rounded-full text-sm font-semibold text-white transition-all duration-300 group-hover:scale-110"
                            style={{
                              background: getScoreBadgeClass(repo.total_score),
                              backdropFilter: 'blur(10px)',
                              border: '1px solid rgba(255, 255, 255, 0.3)',
                            }}
                          >
                            <svg
                              className="w-4 h-4 mr-1"
                              fill="currentColor"
                              viewBox="0 0 20 20"
                            >
                              <path d="M9.049 2.927c.3-.921 1.603-.921 1.902 0l1.07 3.292a1 1 0 00.95.69h3.462c.969 0 1.371 1.24.588 1.81l-2.8 2.034a1 1 0 00-.364 1.118l1.07 3.292c.3.921-.755 1.688-1.54 1.118l-2.8-2.034a1 1 0 00-1.175 0l-2.8 2.034c-.784.57-1.838-.197-1.539-1.118l1.07-3.292a1 1 0 00-.364-1.118L2.98 8.72c-.783-.57-.38-1.81.588-1.81h3.461a1 1 0 00.951-.69l1.07-3.292z" />
                            </svg>
                            {repo.total_score.toFixed(1)}
                          </div>

                          {/* GitHubスターバッジ */}
                          {repo.github_stars !== null && (
                            <div
                              className="inline-flex items-center px-3 py-1 rounded-full text-sm font-semibold text-white transition-all duration-200 hover:scale-105"
                              style={{
                                background: 'linear-gradient(135deg, rgba(251, 191, 36, 0.3) 0%, rgba(252, 211, 77, 0.3) 100%)',
                                backdropFilter: 'blur(10px)',
                                border: '1px solid rgba(255, 255, 255, 0.3)',
                              }}
                            >
                              ⭐ {repo.github_stars.toLocaleString()}
                            </div>
                          )}

                          {/* ソースバッジ */}
                          <span
                            className="inline-flex items-center px-2.5 py-1 rounded-full text-xs font-medium text-white transition-all duration-200 hover:scale-105"
                            style={{
                              background: 'linear-gradient(135deg, rgba(139, 92, 246, 0.3) 0%, rgba(196, 181, 253, 0.3) 100%)',
                              backdropFilter: 'blur(10px)',
                              border: '1px solid rgba(255, 255, 255, 0.3)',
                            }}
                          >
                            {getSourceIcon(repo.source)} {repo.source}
                          </span>

                          {/* カテゴリバッジ */}
                          {repo.category && (
                            <span
                              className="inline-flex items-center px-2.5 py-1 rounded-full text-xs font-medium text-white transition-all duration-200 hover:scale-105"
                              style={{
                                background: 'rgba(255, 255, 255, 0.2)',
                                backdropFilter: 'blur(10px)',
                                border: '1px solid rgba(255, 255, 255, 0.3)',
                              }}
                            >
                              {repo.category}
                            </span>
                          )}
                        </div>

                        {/* 説明 */}
                        {(repo.description_ja || repo.description) && (
                          <p className="text-white/80 text-sm mb-4 whitespace-normal break-words">
                            {repo.description_ja || repo.description}
                          </p>
                        )}

                        {/* スコア詳細 */}
                        <div className="grid grid-cols-2 md:grid-cols-4 gap-3 mb-4 text-sm">
                          {repo.popularity_score !== null && (
                            <div className="flex items-center justify-between">
                              <span className="text-white/90">人気度</span>
                              <span className="font-medium text-white">{repo.popularity_score.toFixed(1)}</span>
                            </div>
                          )}
                          {repo.quality_score !== null && (
                            <div className="flex items-center justify-between">
                              <span className="text-white/90">品質</span>
                              <span className="font-medium text-white">{repo.quality_score.toFixed(1)}</span>
                            </div>
                          )}
                          {repo.security_score !== null && (
                            <div className="flex items-center justify-between">
                              <span className="text-white/90">セキュリティ</span>
                              <span className="font-medium text-white">{repo.security_score.toFixed(1)}</span>
                            </div>
                          )}
                          {repo.compatibility_score !== null && (
                            <div className="flex items-center justify-between">
                              <span className="text-white/90">互換性</span>
                              <span className="font-medium text-white">{repo.compatibility_score.toFixed(1)}</span>
                            </div>
                          )}
                        </div>

                        {/* リンク */}
                        <div className="flex gap-3 text-sm flex-wrap">
                          {repo.github_url && (
                            <a
                              href={repo.github_url}
                              target="_blank"
                              rel="noopener noreferrer"
                              className="inline-flex items-center text-white hover:text-white/80 font-medium transition-colors duration-200"
                            >
                              ⚡ GitHubで見る
                              <svg
                                className="w-4 h-4 ml-1"
                                fill="none"
                                stroke="currentColor"
                                viewBox="0 0 24 24"
                              >
                                <path
                                  strokeLinecap="round"
                                  strokeLinejoin="round"
                                  strokeWidth={2}
                                  d="M14 5l7 7m0 0l-7 7m7-7H3"
                                />
                              </svg>
                            </a>
                          )}
                          {repo.documentation_url && (
                            <a
                              href={repo.documentation_url}
                              target="_blank"
                              rel="noopener noreferrer"
                              className="text-white/80 hover:text-white font-medium transition-colors duration-200"
                            >
                              📄 ドキュメント →
                            </a>
                          )}
                          <a
                            href={repo.url}
                            target="_blank"
                            rel="noopener noreferrer"
                            className="text-white/80 hover:text-white font-medium transition-colors duration-200"
                          >
                              🔗 詳細 →
                            </a>
                        </div>
                      </div>

                      {/* 発見日時 */}
                      <div className="text-right text-sm text-white/85 ml-4">
                        <div className="font-medium">
                          {new Date(repo.discovered_at).toLocaleDateString('ja-JP')}
                        </div>
                        <div className="text-xs mt-1">
                          {new Date(repo.discovered_at).toLocaleTimeString('ja-JP')}
                        </div>
                      </div>
                    </div>
                  </div>
                ))}
              </div>
            )}

            {/* ページネーション - v2 パープルグラデーション */}
            {repositories.length > 0 && total > itemsPerPage && (
              <div className="mt-8">
                <Pagination
                  currentPage={currentPage}
                  totalItems={total}
                  itemsPerPage={itemsPerPage}
                  onPageChange={handlePageChange}
                />
              </div>
            )}
          </>
        )}
      </div>
    </div>
  );
};

export default Repositories;
