import React from 'react';
import { UpdateStats } from '../../types/updates';

interface UpdateStatsWidgetProps {
  stats: UpdateStats | null;
  loading?: boolean;
}

/**
 * 更新統計ウィジェット v2
 * Glassmorphism + イエローグラデーション + ホバーアニメーション
 * - 総更新数
 * - 重要度別集計
 * - トレンドリポジトリ数
 */
export const UpdateStatsWidget: React.FC<UpdateStatsWidgetProps> = React.memo(
  ({ stats, loading = false }) => {
    if (loading) {
      return (
        <div
          className="update-stats-widget rounded-xl p-6 transition-all duration-300"
          style={{
            background: 'rgba(255, 255, 255, 0.15)',
            backdropFilter: 'blur(20px)',
            border: '1px solid rgba(255, 255, 255, 0.3)',
            boxShadow: '0 8px 32px 0 rgba(31, 38, 135, 0.37)',
          }}
        >
          <div className="animate-pulse">
            <div className="h-4 bg-white/20 rounded w-1/2 mb-4"></div>
            <div className="space-y-3">
              <div className="h-8 bg-white/20 rounded"></div>
              <div className="h-8 bg-white/20 rounded"></div>
            </div>
          </div>
        </div>
      );
    }

    if (!stats) {
      return (
        <div
          className="update-stats-widget rounded-xl p-6"
          style={{
            background: 'rgba(255, 255, 255, 0.15)',
            backdropFilter: 'blur(20px)',
            border: '1px solid rgba(255, 255, 255, 0.3)',
            boxShadow: '0 8px 32px 0 rgba(31, 38, 135, 0.37)',
          }}
        >
          <p className="text-white/90 text-center">統計データがありません</p>
        </div>
      );
    }

    const formatLastUpdate = (dateString?: string | null): string => {
      if (!dateString) return '未更新';
      const date = new Date(dateString);
      return date.toLocaleDateString('ja-JP', {
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit',
      });
    };

    return (
      <div
        className="update-stats-widget rounded-xl p-6 transition-all duration-300 hover:scale-[1.01] hover:shadow-2xl"
        style={{
          background: 'linear-gradient(135deg, rgba(234, 179, 8, 0.15) 0%, rgba(253, 224, 71, 0.15) 100%)',
          backdropFilter: 'blur(20px)',
          border: '1px solid rgba(255, 255, 255, 0.3)',
          boxShadow: '0 8px 32px 0 rgba(31, 38, 135, 0.37)',
        }}
        data-testid="update-stats-widget"
      >
        {/* ヘッダー */}
        <div className="flex items-center justify-between mb-4">
          <h2 className="text-lg font-semibold text-white">📊 更新統計</h2>
          {stats.last_update && (
            <span className="text-xs text-white/90">
              最終更新: {formatLastUpdate(stats.last_update)}
            </span>
          )}
        </div>

        {/* 総更新数 */}
        <div className="mb-6" data-testid="total-updates">
          <div className="text-3xl font-bold text-white">{stats.total_updates}</div>
          <div className="text-sm text-white/80">総更新数</div>
        </div>

        {/* 重要度別集計 - Glassmorphismバッジ */}
        <div className="space-y-3 mb-6">
          <div
            className="flex items-center justify-between p-3 rounded-lg transition-all duration-200 hover:scale-105"
            style={{
              background: 'rgba(239, 68, 68, 0.2)',
              backdropFilter: 'blur(10px)',
              border: '1px solid rgba(239, 68, 68, 0.4)',
            }}
            data-testid="high-severity-count"
          >
            <span className="text-sm font-medium text-white">🔴 高重要度</span>
            <span className="text-lg font-bold text-white">{stats.high_severity}</span>
          </div>
          <div
            className="flex items-center justify-between p-3 rounded-lg transition-all duration-200 hover:scale-105"
            style={{
              background: 'rgba(234, 179, 8, 0.2)',
              backdropFilter: 'blur(10px)',
              border: '1px solid rgba(234, 179, 8, 0.4)',
            }}
            data-testid="medium-severity-count"
          >
            <span className="text-sm font-medium text-white">🟡 中重要度</span>
            <span className="text-lg font-bold text-white">{stats.medium_severity}</span>
          </div>
          <div
            className="flex items-center justify-between p-3 rounded-lg transition-all duration-200 hover:scale-105"
            style={{
              background: 'rgba(255, 255, 255, 0.2)',
              backdropFilter: 'blur(10px)',
              border: '1px solid rgba(255, 255, 255, 0.3)',
            }}
            data-testid="low-severity-count"
          >
            <span className="text-sm font-medium text-white">⚪ 低重要度</span>
            <span className="text-lg font-bold text-white">{stats.low_severity}</span>
          </div>
        </div>

        {/* トレンドリポジトリ */}
        {stats.trending_repos > 0 && (
          <div
            className="pt-4 border-t transition-all duration-200 hover:scale-105"
            style={{ borderColor: 'rgba(255, 255, 255, 0.2)' }}
            data-testid="trending-repos-section"
          >
            <div
              className="flex items-center justify-between p-3 rounded-lg"
              style={{
                background: 'linear-gradient(135deg, rgba(251, 146, 60, 0.2) 0%, rgba(253, 186, 116, 0.2) 100%)',
                backdropFilter: 'blur(10px)',
                border: '1px solid rgba(251, 146, 60, 0.4)',
              }}
            >
              <div>
                <span className="text-sm font-medium text-white">🔥 トレンド</span>
                <p className="text-xs text-white/90 mt-1">スター急増リポジトリ</p>
              </div>
              <span className="text-lg font-bold text-white">{stats.trending_repos}</span>
            </div>
          </div>
        )}
      </div>
    );
  }
);

UpdateStatsWidget.displayName = 'UpdateStatsWidget';
