import React, { useState } from 'react';
import { PRCard } from '../components/common/PRCard';
import { PRDetailModal } from '../components/common/PRDetailModal';
import { ConnectionStatus } from '../components/common/ConnectionStatus';
import { Pagination } from '../components/common/Pagination';
import { useWebSocket } from '../hooks/useWebSocket';
import { useLocalStorage } from '../hooks/useLocalStorage';
import { usePullRequests, usePRStats } from '../hooks/usePullRequests';
import { getWsOrigin } from '../lib/runtimeConfig';

const WS_BASE_ORIGIN = getWsOrigin();

interface PullRequest {
  article_url: string;
  pr_number: number;
  pr_url: string;
  branch_name: string;
  created_at: string;
  merged_at: string | null;
  status: 'open' | 'closed' | 'merged';
}

interface PRStats {
  total_prs: number;
  prs_by_status: {
    open?: number;
    closed?: number;
    merged?: number;
  };
  recent_prs: number;
}

/**
 * PRListページ v2
 * Glassmorphism + オレンジグラデーション + スムーズアニメーション
 */
export const PRList: React.FC = () => {
  // フィルタ・ページネーション状態
  const [currentPage, setCurrentPage] = useState(1);
  const [itemsPerPage] = useState(20);
  const [statusFilter, setStatusFilter] = useLocalStorage<string | null>('prStatusFilter', null);
  const [searchQuery, setSearchQuery] = useLocalStorage('prSearchQuery', '');

  // PR詳細モーダル状態
  const [isDetailModalOpen, setIsDetailModalOpen] = useState(false);
  const [selectedPR, setSelectedPR] = useState<PullRequest | null>(null);

  // React QueryでPR一覧を取得（自動キャッシュ、重複排除、バックグラウンド更新）
  const { data: prsData, isLoading: prsLoading, error: prsError, refetch: refetchPRs } = usePullRequests({
    status: statusFilter as 'open' | 'closed' | 'merged' | null || undefined,
    article_url: searchQuery || undefined,
    limit: itemsPerPage * currentPage,
  });

  // React Queryで統計情報を取得
  const { data: stats, refetch: refetchStats } = usePRStats();

  const prs = prsData || [];
  const loading = prsLoading;
  const error = prsError ? (prsError as Error).message : null;

  // WebSocket接続（React Queryのrefetchを使用）
  const { status: wsStatus, reconnect } = useWebSocket({
    url: `${WS_BASE_ORIGIN}/ws/realtime`,
    onMessage: (message) => {
      // PR作成・マージ時に更新
      if (['pr_created', 'pr_merged'].includes(message.event_type)) {
        refetchPRs();
        refetchStats();
      }
    },
    onConnect: () => {
      refetchPRs();
      refetchStats();
    },
  });

  // フィルタ変更時はページを1に戻す
  const handleStatusFilterChange = (status: string | null) => {
    setStatusFilter(status);
    setCurrentPage(1);
  };

  const handleSearchChange = (query: string) => {
    setSearchQuery(query);
    setCurrentPage(1);
  };

  // PR詳細モーダルを開く
  const handleViewDetails = (pr: PullRequest) => {
    setSelectedPR(pr);
    setIsDetailModalOpen(true);
  };

  // ページネーション用に現在ページのPRを取得
  const startIndex = (currentPage - 1) * itemsPerPage;
  const endIndex = startIndex + itemsPerPage;
  const currentPRs = prs.slice(startIndex, endIndex);

  return (
    <div className="min-h-screen py-8">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        {/* ヘッダー */}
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
            📋 Pull Request 一覧
          </h1>
          <p className="text-white/80">
            Tech Auto-Adopter Dashboardから作成されたPRを管理できます
          </p>
        </div>

        {/* WebSocket接続状態 */}
        <div className="mb-6">
          <ConnectionStatus status={wsStatus} onReconnect={reconnect} />
        </div>

        {/* 統計情報 */}
        {stats && (
          <div className="grid grid-cols-1 md:grid-cols-4 gap-4 mb-6">
            {/* 総PR数 */}
            <div
              className="p-4 rounded-xl transition-all duration-300 hover:scale-105"
              style={{
                background: 'linear-gradient(135deg, rgba(251, 146, 60, 0.15) 0%, rgba(253, 186, 116, 0.15) 100%)',
                backdropFilter: 'blur(20px)',
                border: '1px solid rgba(255, 255, 255, 0.3)',
                boxShadow: '0 8px 32px 0 rgba(31, 38, 135, 0.37)',
              }}
            >
              <div className="text-sm text-white/90 mb-1">総PR数</div>
              <div className="text-3xl font-bold text-white">{stats.total_prs}</div>
            </div>

            {/* Open PR数 */}
            <div
              className="p-4 rounded-xl transition-all duration-300 hover:scale-105"
              style={{
                background: 'linear-gradient(135deg, rgba(16, 185, 129, 0.15) 0%, rgba(52, 211, 153, 0.15) 100%)',
                backdropFilter: 'blur(20px)',
                border: '1px solid rgba(255, 255, 255, 0.3)',
                boxShadow: '0 8px 32px 0 rgba(31, 38, 135, 0.37)',
              }}
            >
              <div className="text-sm text-white/90 mb-1">Open</div>
              <div className="text-3xl font-bold text-emerald-300">
                {stats.prs_by_status.open || 0}
              </div>
            </div>

            {/* Merged PR数 */}
            <div
              className="p-4 rounded-xl transition-all duration-300 hover:scale-105"
              style={{
                background: 'linear-gradient(135deg, rgba(139, 92, 246, 0.15) 0%, rgba(196, 181, 253, 0.15) 100%)',
                backdropFilter: 'blur(20px)',
                border: '1px solid rgba(255, 255, 255, 0.3)',
                boxShadow: '0 8px 32px 0 rgba(31, 38, 135, 0.37)',
              }}
            >
              <div className="text-sm text-white/90 mb-1">Merged</div>
              <div className="text-3xl font-bold text-purple-300">
                {stats.prs_by_status.merged || 0}
              </div>
            </div>

            {/* 最近7日間 */}
            <div
              className="p-4 rounded-xl transition-all duration-300 hover:scale-105"
              style={{
                background: 'linear-gradient(135deg, rgba(59, 130, 246, 0.15) 0%, rgba(147, 197, 253, 0.15) 100%)',
                backdropFilter: 'blur(20px)',
                border: '1px solid rgba(255, 255, 255, 0.3)',
                boxShadow: '0 8px 32px 0 rgba(31, 38, 135, 0.37)',
              }}
            >
              <div className="text-sm text-white/90 mb-1">最近7日間</div>
              <div className="text-3xl font-bold text-blue-300">{stats.recent_prs}</div>
            </div>
          </div>
        )}

        {/* フィルタとサーチ */}
        <div
          className="p-6 rounded-2xl mb-6"
          style={{
            background: 'rgba(255, 255, 255, 0.15)',
            backdropFilter: 'blur(20px)',
            border: '1px solid rgba(255, 255, 255, 0.3)',
            boxShadow: '0 8px 32px 0 rgba(31, 38, 135, 0.37)',
          }}
        >
          <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
            {/* ステータスフィルタ */}
            <div>
              <label className="block text-sm font-medium text-white mb-3">
                ステータスでフィルタ
              </label>
              <div className="flex flex-wrap gap-2">
                <button
                  onClick={() => handleStatusFilterChange(null)}
                  className={`px-4 py-2 rounded-lg text-sm font-medium transition-all duration-200 hover:scale-105 ${
                    statusFilter === null
                      ? 'text-white'
                      : 'text-white/90'
                  }`}
                  style={{
                    background: statusFilter === null
                      ? 'linear-gradient(135deg, rgba(251, 146, 60, 0.4) 0%, rgba(253, 186, 116, 0.4) 100%)'
                      : 'rgba(255, 255, 255, 0.1)',
                    backdropFilter: 'blur(10px)',
                    border: statusFilter === null
                      ? '2px solid rgba(251, 146, 60, 0.6)'
                      : '1px solid rgba(255, 255, 255, 0.2)',
                  }}
                >
                  すべて
                </button>
                <button
                  onClick={() => handleStatusFilterChange('open')}
                  className={`px-4 py-2 rounded-lg text-sm font-medium transition-all duration-200 hover:scale-105 ${
                    statusFilter === 'open'
                      ? 'text-white'
                      : 'text-white/90'
                  }`}
                  style={{
                    background: statusFilter === 'open'
                      ? 'linear-gradient(135deg, rgba(16, 185, 129, 0.4) 0%, rgba(52, 211, 153, 0.4) 100%)'
                      : 'rgba(255, 255, 255, 0.1)',
                    backdropFilter: 'blur(10px)',
                    border: statusFilter === 'open'
                      ? '2px solid rgba(16, 185, 129, 0.6)'
                      : '1px solid rgba(255, 255, 255, 0.2)',
                  }}
                >
                  オープン
                </button>
                <button
                  onClick={() => handleStatusFilterChange('merged')}
                  className={`px-4 py-2 rounded-lg text-sm font-medium transition-all duration-200 hover:scale-105 ${
                    statusFilter === 'merged'
                      ? 'text-white'
                      : 'text-white/90'
                  }`}
                  style={{
                    background: statusFilter === 'merged'
                      ? 'linear-gradient(135deg, rgba(139, 92, 246, 0.4) 0%, rgba(196, 181, 253, 0.4) 100%)'
                      : 'rgba(255, 255, 255, 0.1)',
                    backdropFilter: 'blur(10px)',
                    border: statusFilter === 'merged'
                      ? '2px solid rgba(139, 92, 246, 0.6)'
                      : '1px solid rgba(255, 255, 255, 0.2)',
                  }}
                >
                  マージ済み
                </button>
                <button
                  onClick={() => handleStatusFilterChange('closed')}
                  className={`px-4 py-2 rounded-lg text-sm font-medium transition-all duration-200 hover:scale-105 ${
                    statusFilter === 'closed'
                      ? 'text-white'
                      : 'text-white/90'
                  }`}
                  style={{
                    background: statusFilter === 'closed'
                      ? 'linear-gradient(135deg, rgba(107, 114, 128, 0.4) 0%, rgba(156, 163, 175, 0.4) 100%)'
                      : 'rgba(255, 255, 255, 0.1)',
                    backdropFilter: 'blur(10px)',
                    border: statusFilter === 'closed'
                      ? '2px solid rgba(107, 114, 128, 0.6)'
                      : '1px solid rgba(255, 255, 255, 0.2)',
                  }}
                >
                  クローズ
                </button>
              </div>
            </div>

            {/* 記事URL検索 */}
            <div>
              <label htmlFor="search" className="block text-sm font-medium text-white mb-3">
                記事URLで検索
              </label>
              <input
                id="search"
                type="text"
                value={searchQuery}
                onChange={(e) => handleSearchChange(e.target.value)}
                placeholder="記事URLを入力..."
                className="w-full px-4 py-2.5 rounded-lg text-white placeholder-white/60 transition-all duration-200 focus:outline-none focus:scale-[1.02]"
                style={{
                  background: 'rgba(255, 255, 255, 0.1)',
                  backdropFilter: 'blur(10px)',
                  border: '1px solid rgba(255, 255, 255, 0.3)',
                }}
              />
            </div>
          </div>
        </div>

        {/* エラー表示 v2 */}
        {error && (
          <div
            className="p-6 rounded-2xl mb-6"
            style={{
              background: 'linear-gradient(135deg, rgba(239, 68, 68, 0.2) 0%, rgba(220, 38, 38, 0.2) 100%)',
              backdropFilter: 'blur(20px)',
              border: '1px solid rgba(239, 68, 68, 0.4)',
              boxShadow: '0 8px 32px 0 rgba(220, 38, 38, 0.3)',
            }}
          >
            <div className="flex items-start">
              <div className="flex-shrink-0">
                <svg className="h-6 w-6 text-red-300" fill="currentColor" viewBox="0 0 20 20">
                  <path
                    fillRule="evenodd"
                    d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z"
                    clipRule="evenodd"
                  />
                </svg>
              </div>
              <div className="ml-3">
                <h3 className="text-lg font-semibold text-white">エラーが発生しました</h3>
                <div className="mt-2 text-sm text-white/90">{error}</div>
              </div>
            </div>
          </div>
        )}

        {/* ローディング v2 */}
        {loading && (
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
              />
              <path
                className="opacity-75"
                fill="currentColor"
                d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"
              />
            </svg>
            <p className="text-white text-lg font-medium">Pull Requestを読み込み中...</p>
          </div>
        )}

        {/* PR一覧 */}
        {!loading && !error && (
          <>
            <div
              className="mb-4 px-4 py-2 rounded-lg inline-block"
              style={{
                background: 'rgba(255, 255, 255, 0.1)',
                backdropFilter: 'blur(10px)',
                border: '1px solid rgba(255, 255, 255, 0.2)',
              }}
            >
              <span className="text-white/80 text-sm">
                <span className="font-semibold text-white">{prs.length}</span> 件のPRが見つかりました
              </span>
            </div>

            {currentPRs.length === 0 ? (
              <div
                className="p-12 rounded-2xl text-center"
                style={{
                  background: 'rgba(255, 255, 255, 0.1)',
                  backdropFilter: 'blur(20px)',
                  border: '1px solid rgba(255, 255, 255, 0.2)',
                }}
              >
                <div className="text-6xl mb-4">📋</div>
                <h3 className="text-2xl font-bold text-white mb-2">PRが見つかりません</h3>
                <p className="text-white/90">
                  検索条件を変更するか、記事からPRを作成してください
                </p>
              </div>
            ) : (
              <div className="grid grid-cols-1 gap-6">
                {currentPRs.map((pr) => (
                  <PRCard key={pr.pr_number} pr={pr} onViewDetails={handleViewDetails} />
                ))}
              </div>
            )}

            {/* ページネーション */}
            {prs.length > itemsPerPage && (
              <div className="mt-6">
                <Pagination
                  currentPage={currentPage}
                  totalItems={prs.length}
                  itemsPerPage={itemsPerPage}
                  onPageChange={setCurrentPage}
                />
              </div>
            )}
          </>
        )}

        {/* PR詳細モーダル */}
        {selectedPR && (
          <PRDetailModal
            isOpen={isDetailModalOpen}
            onClose={() => {
              setIsDetailModalOpen(false);
              setSelectedPR(null);
            }}
            pr={selectedPR}
          />
        )}
      </div>
    </div>
  );
};
