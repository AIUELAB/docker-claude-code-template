import React from 'react';
import { RepositoryUpdate } from '../../types/updates';

interface RepositoryChangeTimelineProps {
  updates: RepositoryUpdate[];
  repository: string;
  loading?: boolean;
}

/**
 * リポジトリ変化タイムライン v2
 * Glassmorphism + イエローグラデーション + ホバーアニメーション
 * - 特定リポジトリの時系列変化
 * - ビジュアルタイムライン表示
 * - 主要な変化のハイライト
 */
export const RepositoryChangeTimeline: React.FC<RepositoryChangeTimelineProps> = React.memo(
  ({ updates, repository, loading = false }) => {
    // 重要度別のドットスタイル
    const getSeverityDotStyle = (severity: string) => {
      switch (severity) {
        case 'high':
          return {
            background: 'linear-gradient(135deg, rgba(239, 68, 68, 0.4) 0%, rgba(220, 38, 38, 0.4) 100%)',
            backdropFilter: 'blur(10px)',
            border: '3px solid rgba(239, 68, 68, 0.6)',
            color: 'white',
          };
        case 'medium':
          return {
            background: 'linear-gradient(135deg, rgba(234, 179, 8, 0.4) 0%, rgba(253, 224, 71, 0.4) 100%)',
            backdropFilter: 'blur(10px)',
            border: '3px solid rgba(234, 179, 8, 0.6)',
            color: 'white',
          };
        default: // low
          return {
            background: 'linear-gradient(135deg, rgba(255, 255, 255, 0.3) 0%, rgba(255, 255, 255, 0.2) 100%)',
            backdropFilter: 'blur(10px)',
            border: '3px solid rgba(255, 255, 255, 0.5)',
            color: 'white',
          };
      }
    };

    // 重要度別のカードスタイル
    const getSeverityCardStyle = (severity: string) => {
      switch (severity) {
        case 'high':
          return {
            background: 'linear-gradient(135deg, rgba(239, 68, 68, 0.15) 0%, rgba(220, 38, 38, 0.15) 100%)',
            backdropFilter: 'blur(10px)',
            border: '1px solid rgba(239, 68, 68, 0.4)',
          };
        case 'medium':
          return {
            background: 'linear-gradient(135deg, rgba(234, 179, 8, 0.15) 0%, rgba(253, 224, 71, 0.15) 100%)',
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
          className="repository-change-timeline rounded-xl p-6 transition-all duration-300"
          style={{
            background: 'rgba(255, 255, 255, 0.15)',
            backdropFilter: 'blur(20px)',
            border: '1px solid rgba(255, 255, 255, 0.3)',
            boxShadow: '0 8px 32px 0 rgba(31, 38, 135, 0.37)',
          }}
        >
          <div className="animate-pulse">
            <div className="h-4 bg-white/20 rounded w-1/3 mb-6"></div>
            <div className="space-y-6">
              {[...Array(3)].map((_, i) => (
                <div key={i} className="flex gap-4">
                  <div className="w-12 h-12 bg-white/20 rounded-full"></div>
                  <div className="flex-1 space-y-2">
                    <div className="h-4 bg-white/20 rounded w-3/4"></div>
                    <div className="h-3 bg-white/20 rounded w-1/2"></div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      );
    }

    if (updates.length === 0) {
      return (
        <div
          className="repository-change-timeline rounded-xl p-8"
          style={{
            background: 'rgba(255, 255, 255, 0.15)',
            backdropFilter: 'blur(20px)',
            border: '1px solid rgba(255, 255, 255, 0.3)',
            boxShadow: '0 8px 32px 0 rgba(31, 38, 135, 0.37)',
          }}
        >
          <h3 className="text-lg font-semibold text-white mb-4">
            📈 {repository} の変化履歴
          </h3>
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
                d="M9 19v-6a2 2 0 00-2-2H5a2 2 0 00-2 2v6a2 2 0 002 2h2a2 2 0 002-2zm0 0V9a2 2 0 012-2h2a2 2 0 012 2v10m-6 0a2 2 0 002 2h2a2 2 0 002-2m0 0V5a2 2 0 012-2h2a2 2 0 012 2v14a2 2 0 01-2 2h-2a2 2 0 01-2-2z"
              />
            </svg>
            <p className="text-white/80 text-lg font-medium">変化履歴がありません</p>
            <p className="text-white/85 text-sm mt-2">このリポジトリの監視を開始すると、ここに変化履歴が表示されます</p>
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

    const getMainChanges = (update: RepositoryUpdate) => {
      // 重要度が高い、または差分が大きい変化を抽出
      return update.changes
        .filter((change) => change.severity === 'high' || (change.diff && Math.abs(change.diff) > 10))
        .slice(0, 3);
    };

    return (
      <div
        className="repository-change-timeline rounded-xl p-6 transition-all duration-300 hover:shadow-2xl"
        style={{
          background: 'linear-gradient(135deg, rgba(234, 179, 8, 0.15) 0%, rgba(253, 224, 71, 0.15) 100%)',
          backdropFilter: 'blur(20px)',
          border: '1px solid rgba(255, 255, 255, 0.3)',
          boxShadow: '0 8px 32px 0 rgba(31, 38, 135, 0.37)',
        }}
        data-testid="repository-change-timeline"
      >
        {/* ヘッダー */}
        <div className="mb-6">
          <h3 className="text-lg font-semibold text-white mb-1">
            📈 {repository} の変化履歴
          </h3>
          <p className="text-sm text-white/80">{updates.length}件の更新</p>
        </div>

        {/* タイムライン */}
        <div className="relative">
          {/* 縦線 */}
          <div
            className="absolute left-6 top-0 bottom-0 w-0.5"
            style={{ background: 'rgba(255, 255, 255, 0.3)' }}
          ></div>

          {/* タイムラインアイテム */}
          <div className="space-y-8">
            {updates.map((update, index) => {
              const mainChanges = getMainChanges(update);
              const dotStyle = getSeverityDotStyle(update.total_severity);
              const cardStyle = getSeverityCardStyle(update.total_severity);

              return (
                <div key={`${update.timestamp}-${index}`} className="relative pl-16">
                  {/* タイムラインドット */}
                  <div
                    className="absolute left-0 w-12 h-12 rounded-full shadow-lg flex items-center justify-center text-lg font-bold transition-all duration-200 hover:scale-110"
                    style={dotStyle}
                  >
                    {update.changes.length}
                  </div>

                  {/* コンテンツ */}
                  <div
                    className="rounded-xl p-4 transition-all duration-200 hover:scale-[1.01]"
                    style={cardStyle}
                  >
                    {/* タイムスタンプ */}
                    <div className="text-xs text-white/80 mb-2">
                      🕐 {formatTimestamp(update.timestamp)}
                    </div>

                    {/* 主要な変化 */}
                    {mainChanges.length > 0 ? (
                      <div className="space-y-2">
                        {mainChanges.map((change, changeIndex) => (
                          <div key={changeIndex} className="flex items-center justify-between">
                            <span className="text-sm font-medium text-white/90">{change.field}</span>
                            <div className="flex items-center gap-2 text-sm">
                              <span className="text-white/90">{change.old_value}</span>
                              <svg className="w-4 h-4 text-white/85" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M9 5l7 7-7 7" />
                              </svg>
                              <span className="font-semibold text-white">{change.new_value}</span>
                              {change.diff && (
                                <span
                                  className={`font-bold ${
                                    change.diff > 0 ? 'text-green-300' : 'text-red-300'
                                  }`}
                                >
                                  ({change.diff > 0 ? '+' : ''}{change.diff})
                                </span>
                              )}
                            </div>
                          </div>
                        ))}
                      </div>
                    ) : (
                      <p className="text-sm text-white/80">{update.changes.length}件の変化</p>
                    )}

                    {/* その他の変化 */}
                    {update.changes.length > mainChanges.length && (
                      <div
                        className="mt-2 pt-2 border-t"
                        style={{ borderColor: 'rgba(255, 255, 255, 0.2)' }}
                      >
                        <p className="text-xs text-white/90">
                          他{update.changes.length - mainChanges.length}件の変化
                        </p>
                      </div>
                    )}
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </div>
    );
  }
);

RepositoryChangeTimeline.displayName = 'RepositoryChangeTimeline';
