import React from 'react';
import { formatDate, formatBranchName } from '../../utils/formatters';

interface PullRequest {
  article_url: string;
  pr_number: number;
  pr_url: string;
  branch_name: string;
  created_at: string;
  merged_at: string | null;
  status: 'open' | 'closed' | 'merged';
}

interface PRCardProps {
  pr: PullRequest;
  onViewDetails?: (pr: PullRequest) => void;
}

// ステータス設定（コンポーネント外に定義してメモリ節約）
const STATUS_CONFIG = {
  open: {
    label: 'Open',
    gradient: 'linear-gradient(135deg, rgba(16, 185, 129, 0.4) 0%, rgba(52, 211, 153, 0.4) 100%)',
    border: '1px solid rgba(16, 185, 129, 0.6)',
    icon: '🟢',
    textColor: 'text-emerald-300',
  },
  closed: {
    label: 'Closed',
    gradient: 'linear-gradient(135deg, rgba(107, 114, 128, 0.4) 0%, rgba(156, 163, 175, 0.4) 100%)',
    border: '1px solid rgba(107, 114, 128, 0.6)',
    icon: '⚪',
    textColor: 'text-gray-300',
  },
  merged: {
    label: 'Merged',
    gradient: 'linear-gradient(135deg, rgba(139, 92, 246, 0.4) 0%, rgba(196, 181, 253, 0.4) 100%)',
    border: '1px solid rgba(139, 92, 246, 0.6)',
    icon: '🟣',
    textColor: 'text-purple-300',
  },
} as const;

/**
 * PRカードコンポーネント v2
 * Glassmorphism + オレンジグラデーション + ホバーアニメーション
 *
 * Phase 6: パフォーマンス最適化
 * - React.memo適用済み
 * - ヘルパー関数を外部ユーティリティ化
 * - 静的設定をコンポーネント外に定義
 */
export const PRCard: React.FC<PRCardProps> = React.memo(({ pr, onViewDetails }) => {
  const config = STATUS_CONFIG[pr.status];

  return (
    <div
      className="pr-card rounded-xl p-6 transition-all duration-300 hover:scale-[1.02] hover:shadow-2xl group relative overflow-hidden"
      style={{
        background: 'linear-gradient(135deg, rgba(251, 146, 60, 0.15) 0%, rgba(253, 186, 116, 0.15) 100%)',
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

      {/* ヘッダー */}
      <div className="flex items-start justify-between mb-4 relative z-10">
        <div className="flex items-center gap-3">
          <span
            className="px-3 py-1.5 rounded-full text-xs font-semibold text-white transition-all duration-200 hover:scale-105"
            style={{
              background: config.gradient,
              backdropFilter: 'blur(10px)',
              border: config.border,
            }}
          >
            {config.icon} {config.label}
          </span>
          <span
            className="px-2.5 py-1 rounded-lg text-sm font-medium text-white transition-all duration-200"
            style={{
              background: 'rgba(255, 255, 255, 0.15)',
              backdropFilter: 'blur(10px)',
              border: '1px solid rgba(255, 255, 255, 0.3)',
            }}
          >
            PR #{pr.pr_number}
          </span>
        </div>
        <span className="text-xs text-white/85">{formatDate(pr.created_at, { includeTime: true })}</span>
      </div>

      {/* ブランチ情報 */}
      <div className="mb-4 relative z-10">
        <div className="flex items-center space-x-2">
          <svg className="w-4 h-4 text-white/85" fill="currentColor" viewBox="0 0 20 20">
            <path
              fillRule="evenodd"
              d="M7.293 14.707a1 1 0 010-1.414L10.586 10 7.293 6.707a1 1 0 011.414-1.414l4 4a1 1 0 010 1.414l-4 4a1 1 0 01-1.414 0z"
              clipRule="evenodd"
            />
          </svg>
          <code
            className="text-xs px-3 py-1.5 rounded-lg text-white font-mono"
            style={{
              background: 'rgba(255, 255, 255, 0.1)',
              backdropFilter: 'blur(10px)',
              border: '1px solid rgba(255, 255, 255, 0.2)',
            }}
          >
            {formatBranchName(pr.branch_name)}
          </code>
        </div>
      </div>

      {/* 記事URL */}
      <div className="mb-4 relative z-10">
        <p className="text-sm text-white/80 hover:text-white transition-colors duration-200 whitespace-normal break-words">
          {pr.article_url}
        </p>
      </div>

      {/* マージ情報 */}
      {pr.merged_at && (
        <div
          className="mb-4 p-3 rounded-lg text-sm relative z-10"
          style={{
            background: 'linear-gradient(135deg, rgba(139, 92, 246, 0.2) 0%, rgba(196, 181, 253, 0.2) 100%)',
            backdropFilter: 'blur(10px)',
            border: '1px solid rgba(139, 92, 246, 0.4)',
          }}
        >
          <span className="font-semibold text-purple-300">Merged:</span>{' '}
          <span className="text-white/90">{formatDate(pr.merged_at, { includeTime: true })}</span>
        </div>
      )}

      {/* フッター */}
      <div
        className="flex items-center justify-between pt-4 border-t relative z-10"
        style={{
          borderColor: 'rgba(255, 255, 255, 0.2)',
        }}
      >
        <a
          href={pr.pr_url}
          target="_blank"
          rel="noopener noreferrer"
          className="text-sm text-white hover:text-white/80 font-medium flex items-center space-x-2 transition-all duration-200 hover:scale-105 group/link"
        >
          <svg className="w-4 h-4 transition-transform duration-200 group-hover/link:translate-x-0.5 group-hover/link:-translate-y-0.5" fill="currentColor" viewBox="0 0 20 20">
            <path d="M11 3a1 1 0 100 2h2.586l-6.293 6.293a1 1 0 101.414 1.414L15 6.414V9a1 1 0 102 0V4a1 1 0 00-1-1h-5z" />
            <path d="M5 5a2 2 0 00-2 2v8a2 2 0 002 2h8a2 2 0 002-2v-3a1 1 0 10-2 0v3H5V7h3a1 1 0 000-2H5z" />
          </svg>
          <span>GitHubで見る</span>
        </a>

        {onViewDetails && (
          <button
            onClick={() => onViewDetails(pr)}
            className="text-sm text-white/80 hover:text-white font-medium transition-all duration-200 hover:scale-105 flex items-center space-x-1 group/details"
          >
            <span>詳細</span>
            <svg
              className="w-4 h-4 transition-transform duration-200 group-hover/details:translate-x-1"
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
          </button>
        )}
      </div>
    </div>
  );
});

PRCard.displayName = 'PRCard';

export default PRCard;
