import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { getApiBasePath } from '../lib/runtimeConfig';
import { ContributionStatsWidget } from '../components/contributions/ContributionStatsWidget';
import { ContributionsList } from '../components/contributions/ContributionsList';
import { ContributionTimeline } from '../components/contributions/ContributionTimeline';
import type { Contribution, ContributionStats } from '../types/contributions';

const API_BASE_PATH = getApiBasePath();

/**
 * Contributionsページ v2
 * Glassmorphism + シアングラデーション + ホバーアニメーション
 * Phase 18: GitHub貢献管理ページ
 * - Issue/PR一覧
 * - 貢献統計
 * - タイムライン表示
 */
export const Contributions: React.FC = () => {
  const [filterType, setFilterType] = useState<'all' | 'issue' | 'pull_request'>('all');
  const [filterStatus, setFilterStatus] = useState<'all' | 'open' | 'closed' | 'merged'>('all');
  const [viewMode, setViewMode] = useState<'list' | 'timeline'>('list');

  // 貢献統計を取得
  const { data: stats, isLoading: statsLoading, error: statsError } = useQuery<ContributionStats>({
    queryKey: ['contributions', 'stats'],
    queryFn: async () => {
      const response = await fetch(`${API_BASE_PATH}/contributions/stats/summary`);
      if (!response.ok) throw new Error('統計データの取得に失敗しました');
      return response.json();
    },
    staleTime: 5 * 60 * 1000,
    gcTime: 30 * 60 * 1000,
  });

  // 貢献一覧を取得
  const { data: contributions, isLoading: contributionsLoading, error: contributionsError } = useQuery<Contribution[]>({
    queryKey: ['contributions', 'list', filterType, filterStatus],
    queryFn: async () => {
      const params = new URLSearchParams();
      if (filterType !== 'all') params.append('type', filterType);
      if (filterStatus !== 'all') params.append('status', filterStatus);
      params.append('limit', '100');

      const response = await fetch(`${API_BASE_PATH}/contributions/?${params.toString()}`);
      if (!response.ok) throw new Error('貢献データの取得に失敗しました');
      return response.json();
    },
    staleTime: 5 * 60 * 1000,
    gcTime: 30 * 60 * 1000,
  });

  const loading = statsLoading || contributionsLoading;
  const error = statsError || contributionsError;

  // エラー表示 v2
  if (error) {
    return (
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div
          className="flex items-center justify-center rounded-xl p-12"
          style={{
            background: 'linear-gradient(135deg, rgba(239, 68, 68, 0.2) 0%, rgba(220, 38, 38, 0.2) 100%)',
            backdropFilter: 'blur(20px)',
            border: '1px solid rgba(239, 68, 68, 0.4)',
            boxShadow: '0 8px 32px 0 rgba(31, 38, 135, 0.37)',
          }}
        >
          <div className="text-center">
            <svg
              className="h-16 w-16 mx-auto mb-6 text-red-300"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M12 9v2m0 4h.01m-6.938 4h13.856c1.54 0 2.502-1.667 1.732-3L13.732 4c-.77-1.333-2.694-1.333-3.464 0L3.34 16c-.77 1.333.192 3 1.732 3z"
              />
            </svg>
            <h2 className="text-2xl font-bold text-white mb-3">
              エラーが発生しました
            </h2>
            <p className="text-white/90 text-lg mb-4">
              データの読み込み中に問題が発生しました
            </p>
            <p className="text-white/90 text-sm mb-6">
              {error.message || 'ネットワーク接続を確認してください'}
            </p>
            <button
              onClick={() => window.location.reload()}
              className="px-6 py-3 rounded-lg text-white font-semibold transition-all duration-200 hover:scale-105"
              style={{
                background: 'linear-gradient(135deg, rgba(6, 182, 212, 0.4) 0%, rgba(103, 232, 249, 0.4) 100%)',
                backdropFilter: 'blur(10px)',
                border: '1px solid rgba(6, 182, 212, 0.6)',
              }}
            >
              🔄 再読み込み
            </button>
          </div>
        </div>
      </div>
    );
  }

  // ローディング表示 v2
  if (loading) {
    return (
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        <div
          className="flex items-center justify-center h-96 rounded-xl p-12"
          style={{
            background: 'rgba(255, 255, 255, 0.15)',
            backdropFilter: 'blur(20px)',
            border: '1px solid rgba(255, 255, 255, 0.3)',
            boxShadow: '0 8px 32px 0 rgba(31, 38, 135, 0.37)',
          }}
        >
          <div className="text-center">
            <svg
              className="animate-spin h-16 w-16 mx-auto mb-6 text-white"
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
            <p className="text-white text-xl font-medium">貢献データを読み込み中...</p>
            <p className="text-white/90 text-sm mt-2">しばらくお待ちください</p>
          </div>
        </div>
      </div>
    );
  }

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      {/* ページヘッダー v2 - シアングラデーション */}
      <div
        className="mb-8 rounded-xl p-6 transition-all duration-300 hover:shadow-2xl"
        style={{
          background: 'linear-gradient(135deg, rgba(6, 182, 212, 0.15) 0%, rgba(103, 232, 249, 0.15) 100%)',
          backdropFilter: 'blur(20px)',
          border: '1px solid rgba(255, 255, 255, 0.3)',
          boxShadow: '0 8px 32px 0 rgba(31, 38, 135, 0.37)',
        }}
      >
        <div className="flex items-center gap-3 mb-2">
          <span className="text-4xl">🔀</span>
          <h1 className="text-4xl font-bold text-white">GitHub貢献管理</h1>
        </div>
        <p className="text-white/80 text-base ml-14">
          Issue・Pull Requestの作成・管理状況
        </p>
      </div>

      {/* 統計ウィジェット */}
      <div className="mb-8">
        <ContributionStatsWidget stats={stats ?? null} loading={statsLoading} />
      </div>

      {/* コントロールバー v2 - Glassmorphism化 */}
      <div
        className="rounded-xl p-5 mb-8 transition-all duration-300 hover:shadow-xl"
        style={{
          background: 'rgba(255, 255, 255, 0.15)',
          backdropFilter: 'blur(20px)',
          border: '1px solid rgba(255, 255, 255, 0.3)',
          boxShadow: '0 8px 32px 0 rgba(31, 38, 135, 0.37)',
        }}
      >
        <div className="flex flex-wrap items-center gap-4">
          {/* タイプフィルター v2 */}
          <div className="flex items-center gap-2">
            <label htmlFor="type-filter" className="text-sm font-semibold text-white">
              タイプ:
            </label>
            <select
              id="type-filter"
              data-testid="type-filter"
              value={filterType}
              onChange={(e) => setFilterType(e.target.value as any)}
              className="px-4 py-2 rounded-lg text-sm font-medium text-white transition-all duration-200 hover:scale-105 focus:scale-105 focus:outline-none focus:ring-2 focus:ring-cyan-400"
              aria-label="タイプフィルター"
              style={{
                background: 'rgba(255, 255, 255, 0.2)',
                backdropFilter: 'blur(10px)',
                border: '1px solid rgba(255, 255, 255, 0.3)',
              }}
            >
              <option value="all" style={{ background: '#0f172a', color: 'white' }}>すべて</option>
              <option value="issue" style={{ background: '#0f172a', color: 'white' }}>Issue</option>
              <option value="pull_request" style={{ background: '#0f172a', color: 'white' }}>Pull Request</option>
            </select>
          </div>

          {/* ステータスフィルター v2 */}
          <div className="flex items-center gap-2">
            <label htmlFor="status-filter" className="text-sm font-semibold text-white">
              ステータス:
            </label>
            <select
              id="status-filter"
              data-testid="status-filter"
              value={filterStatus}
              onChange={(e) => setFilterStatus(e.target.value as any)}
              className="px-4 py-2 rounded-lg text-sm font-medium text-white transition-all duration-200 hover:scale-105 focus:scale-105 focus:outline-none focus:ring-2 focus:ring-cyan-400"
              aria-label="ステータスフィルター"
              style={{
                background: 'rgba(255, 255, 255, 0.2)',
                backdropFilter: 'blur(10px)',
                border: '1px solid rgba(255, 255, 255, 0.3)',
              }}
            >
              <option value="all" style={{ background: '#0f172a', color: 'white' }}>すべて</option>
              <option value="open" style={{ background: '#0f172a', color: 'white' }}>オープン</option>
              <option value="closed" style={{ background: '#0f172a', color: 'white' }}>クローズ</option>
              <option value="merged" style={{ background: '#0f172a', color: 'white' }}>マージ済み</option>
            </select>
          </div>

          {/* 表示モード切り替え v2 - シアングラデーション */}
          <div className="ml-auto flex items-center gap-3">
            <span className="text-sm font-semibold text-white">表示:</span>
            <div className="flex gap-2" data-testid="view-mode-toggle">
              <button
                data-testid="view-mode-list"
                onClick={() => setViewMode('list')}
                className="px-5 py-2 text-sm font-semibold rounded-lg transition-all duration-200 hover:scale-105 text-white"
                style={{
                  background: viewMode === 'list'
                    ? 'linear-gradient(135deg, rgba(6, 182, 212, 0.4) 0%, rgba(103, 232, 249, 0.4) 100%)'
                    : 'rgba(255, 255, 255, 0.15)',
                  backdropFilter: 'blur(10px)',
                  border: viewMode === 'list'
                    ? '2px solid rgba(6, 182, 212, 0.6)'
                    : '1px solid rgba(255, 255, 255, 0.3)',
                }}
              >
                📋 リスト
              </button>
              <button
                data-testid="view-mode-timeline"
                onClick={() => setViewMode('timeline')}
                className="px-5 py-2 text-sm font-semibold rounded-lg transition-all duration-200 hover:scale-105 text-white"
                style={{
                  background: viewMode === 'timeline'
                    ? 'linear-gradient(135deg, rgba(6, 182, 212, 0.4) 0%, rgba(103, 232, 249, 0.4) 100%)'
                    : 'rgba(255, 255, 255, 0.15)',
                  backdropFilter: 'blur(10px)',
                  border: viewMode === 'timeline'
                    ? '2px solid rgba(6, 182, 212, 0.6)'
                    : '1px solid rgba(255, 255, 255, 0.3)',
                }}
              >
                📅 タイムライン
              </button>
            </div>
          </div>
        </div>
      </div>

      {/* コンテンツ */}
      {viewMode === 'list' ? (
        <ContributionsList
          contributions={contributions || []}
          loading={contributionsLoading}
          filterType={filterType}
          filterStatus={filterStatus}
        />
      ) : (
        <ContributionTimeline
          contributions={contributions || []}
          loading={contributionsLoading}
        />
      )}
    </div>
  );
};
