import React, { useState } from 'react';
import { RepositoryUpdate, SEVERITY_LABELS_JA } from '../../types/updates';
import { ChangeDetailCard } from './ChangeDetailCard';

interface RepositoryUpdateListProps {
  updates: RepositoryUpdate[];
  loading?: boolean;
  limit?: number;
}

/**
 * リポジトリ更新履歴一覧 v2
 * Glassmorphism + イエローグラデーション + ホバーアニメーション
 * - 時系列表示
 * - 重要度フィルター
 * - 変化詳細の展開/折りたたみ
 */
export const RepositoryUpdateList: React.FC<RepositoryUpdateListProps> = React.memo(
  ({ updates, loading = false, limit }) => {
    const [expandedIds, setExpandedIds] = useState<Set<string>>(new Set());
    const displayUpdates = limit ? updates.slice(0, limit) : updates;

    const toggleExpand = (updateId: string) => {
      setExpandedIds((prev) => {
        const newSet = new Set(prev);
        if (newSet.has(updateId)) {
          newSet.delete(updateId);
        } else {
          newSet.add(updateId);
        }
        return newSet;
      });
    };

    // 重要度別のGlassmorphismスタイル
    const getSeverityStyle = (severity: string) => {
      switch (severity) {
        case 'high':
          return {
            background: 'linear-gradient(135deg, rgba(239, 68, 68, 0.2) 0%, rgba(220, 38, 38, 0.2) 100%)',
            backdropFilter: 'blur(10px)',
            border: '1px solid rgba(239, 68, 68, 0.4)',
          };
        case 'medium':
          return {
            background: 'linear-gradient(135deg, rgba(234, 179, 8, 0.2) 0%, rgba(253, 224, 71, 0.2) 100%)',
            backdropFilter: 'blur(10px)',
            border: '1px solid rgba(234, 179, 8, 0.4)',
          };
        default: // low
          return {
            background: 'linear-gradient(135deg, rgba(255, 255, 255, 0.15) 0%, rgba(255, 255, 255, 0.1) 100%)',
            backdropFilter: 'blur(10px)',
            border: '1px solid rgba(255, 255, 255, 0.3)',
          };
      }
    };

    if (loading) {
      return (
        <div
          className="repository-update-list rounded-xl p-6 transition-all duration-300"
          style={{
            background: 'rgba(255, 255, 255, 0.15)',
            backdropFilter: 'blur(20px)',
            border: '1px solid rgba(255, 255, 255, 0.3)',
            boxShadow: '0 8px 32px 0 rgba(31, 38, 135, 0.37)',
          }}
        >
          <div className="space-y-4">
            {[...Array(5)].map((_, i) => (
              <div key={i} className="animate-pulse">
                <div className="h-20 bg-white/20 rounded-xl"></div>
              </div>
            ))}
          </div>
        </div>
      );
    }

    if (displayUpdates.length === 0) {
      return (
        <div
          className="repository-update-list rounded-xl p-8"
          style={{
            background: 'rgba(255, 255, 255, 0.15)',
            backdropFilter: 'blur(20px)',
            border: '1px solid rgba(255, 255, 255, 0.3)',
            boxShadow: '0 8px 32px 0 rgba(31, 38, 135, 0.37)',
          }}
        >
          <div className="text-center">
            <svg
              className="h-16 w-16 mx-auto mb-4 text-white/80"
              fill="none"
              stroke="currentColor"
              viewBox="0 0 24 24"
            >
              <path
                strokeLinecap="round"
                strokeLinejoin="round"
                strokeWidth={2}
                d="M20 13V6a2 2 0 00-2-2H6a2 2 0 00-2 2v7m16 0v5a2 2 0 01-2 2H6a2 2 0 01-2-2v-5m16 0h-2.586a1 1 0 00-.707.293l-2.414 2.414a1 1 0 01-.707.293h-3.172a1 1 0 01-.707-.293l-2.414-2.414A1 1 0 006.586 13H4"
              />
            </svg>
            <p className="text-white/80 text-lg font-medium">更新履歴がありません</p>
            <p className="text-white/85 text-sm mt-2">リポジトリの監視を開始すると、ここに更新履歴が表示されます</p>
          </div>
        </div>
      );
    }

    const formatTimestamp = (timestamp: string): string => {
      const date = new Date(timestamp);
      return date.toLocaleString('ja-JP', {
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit',
      });
    };

    return (
      <div className="repository-update-list" data-testid="repository-update-list">
        {/* ヘッダー */}
        <div
          className="flex items-center justify-between mb-4 p-4 rounded-xl transition-all duration-200 hover:scale-[1.01]"
          style={{
            background: 'rgba(255, 255, 255, 0.1)',
            backdropFilter: 'blur(10px)',
            border: '1px solid rgba(255, 255, 255, 0.2)',
          }}
        >
          <span className="text-sm font-medium text-white/90">📋 {displayUpdates.length}件の更新</span>
        </div>

        {/* タイムライン */}
        <div className="space-y-4">
          {displayUpdates.map((update) => {
            const updateId = `${update.repository}-${update.timestamp}`;
            const isExpanded = expandedIds.has(updateId);

            return (
              <div
                key={updateId}
                className="rounded-xl overflow-hidden transition-all duration-300 hover:scale-[1.01] hover:shadow-2xl"
                style={getSeverityStyle(update.total_severity)}
                data-testid="repository-update-card"
              >
                {/* 概要 */}
                <div className="w-full p-4">
                  <div className="flex items-center justify-between">
                    <div className="flex-1">
                      <div className="flex items-center gap-2 mb-2">
                        <a
                          href={`https://github.com/${update.repository}`}
                          target="_blank"
                          rel="noopener noreferrer"
                          className="text-sm font-semibold text-white hover:text-yellow-200 hover:underline transition-colors duration-200"
                          aria-label={`${update.repository}のGitHubリポジトリを開く`}
                        >
                          📦 {update.repository}
                        </a>
                        <span
                          className="px-3 py-1 text-xs font-bold rounded-lg transition-all duration-200 hover:scale-105"
                          style={{
                            background: 'rgba(255, 255, 255, 0.25)',
                            backdropFilter: 'blur(10px)',
                            border: '1px solid rgba(255, 255, 255, 0.4)',
                            color: 'white',
                          }}
                          data-testid={`severity-badge-${update.total_severity}`}
                        >
                          {SEVERITY_LABELS_JA[update.total_severity]}
                        </span>
                      </div>
                      <div className="flex items-center gap-3 text-xs text-white/80">
                        <span>🕐 {formatTimestamp(update.timestamp)}</span>
                        <span>📊 {update.changes.length}件の変化</span>
                      </div>
                    </div>
                    <button
                      onClick={() => toggleExpand(updateId)}
                      className="p-2 rounded-lg transition-all duration-200 hover:scale-110"
                      style={{
                        background: 'rgba(255, 255, 255, 0.15)',
                        backdropFilter: 'blur(10px)',
                        border: '1px solid rgba(255, 255, 255, 0.3)',
                      }}
                      aria-label={isExpanded ? '詳細を閉じる' : '詳細を表示'}
                      aria-expanded={isExpanded}
                    >
                      <svg
                        className={`w-5 h-5 text-white transform transition-transform duration-200 ${
                          isExpanded ? 'rotate-180' : ''
                        }`}
                        fill="none"
                        viewBox="0 0 24 24"
                        stroke="currentColor"
                      >
                        <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 9l-7 7-7-7" />
                      </svg>
                    </button>
                  </div>
                </div>

                {/* 詳細（展開時） */}
                {isExpanded && (
                  <div
                    className="px-4 pb-4 border-t"
                    style={{
                      borderColor: 'rgba(255, 255, 255, 0.2)',
                      background: 'rgba(255, 255, 255, 0.05)',
                    }}
                  >
                    <div className="mt-3 space-y-2">
                      {update.changes.map((change, index) => (
                        <ChangeDetailCard key={index} change={change} compact={true} data-testid="change-detail" />
                      ))}
                    </div>
                  </div>
                )}
              </div>
            );
          })}
        </div>

        {/* もっと見るリンク */}
        {limit && updates.length > limit && (
          <div className="mt-6 text-center">
            <button
              className="px-6 py-3 rounded-lg font-semibold text-white transition-all duration-200 hover:scale-105"
              style={{
                background: 'linear-gradient(135deg, rgba(234, 179, 8, 0.4) 0%, rgba(253, 224, 71, 0.4) 100%)',
                backdropFilter: 'blur(10px)',
                border: '1px solid rgba(234, 179, 8, 0.6)',
              }}
            >
              📥 さらに{updates.length - limit}件を表示
            </button>
          </div>
        )}
      </div>
    );
  }
);

RepositoryUpdateList.displayName = 'RepositoryUpdateList';
