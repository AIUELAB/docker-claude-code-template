import React from 'react';
import { ContributionStats } from '../../types/contributions';

interface ContributionStatsWidgetProps {
  stats: ContributionStats | null;
  loading?: boolean;
}

/**
 * 貢献統計ウィジェット
 * - 総貢献数
 * - Issue/PR内訳
 * - マージ率・成功率
 */
export const ContributionStatsWidget: React.FC<ContributionStatsWidgetProps> = React.memo(
  ({ stats, loading = false }) => {
    if (loading) {
      return (
        <div className="contribution-stats-widget bg-white rounded-lg shadow-sm border border-gray-200 p-6">
          <div className="animate-pulse">
            <div className="h-4 bg-gray-200 rounded w-1/2 mb-4"></div>
            <div className="space-y-3">
              <div className="h-8 bg-gray-200 rounded"></div>
              <div className="h-8 bg-gray-200 rounded"></div>
            </div>
          </div>
        </div>
      );
    }

    if (!stats) {
      return (
        <div className="contribution-stats-widget bg-white rounded-lg shadow-sm border border-gray-200 p-6">
          <p className="text-gray-500 text-center">統計データがありません</p>
        </div>
      );
    }

    const formatPercentage = (rate: number): string => {
      return `${(rate * 100).toFixed(1)}%`;
    };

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
      <div className="contribution-stats-widget bg-white rounded-lg shadow-sm border border-gray-200 p-6" data-testid="contribution-stats-widget">
        {/* ヘッダー */}
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-lg font-semibold text-gray-800">📊 貢献統計</h3>
          {stats.last_updated && (
            <span className="text-xs text-gray-500">
              最終更新: {formatLastUpdate(stats.last_updated)}
            </span>
          )}
        </div>

        {/* 総貢献数 */}
        <div className="mb-6" data-testid="total-contributions">
          <div className="text-3xl font-bold text-purple-600">{stats.total_contributions}</div>
          <div className="text-sm text-gray-600">総貢献数</div>
        </div>

        {/* Issue/PR内訳 */}
        <div className="space-y-3 mb-6 pb-6 border-b border-gray-200">
          <div className="flex items-center justify-between" data-testid="issues-count">
            <span className="text-sm text-gray-700">🐛 Issue</span>
            <span className="text-lg font-semibold text-orange-700">{stats.issues}</span>
          </div>
          <div className="flex items-center justify-between" data-testid="prs-count">
            <span className="text-sm text-gray-700">🔀 Pull Request</span>
            <span className="text-lg font-semibold text-blue-600">{stats.pull_requests}</span>
          </div>
        </div>

        {/* ステータス内訳 */}
        <div className="space-y-3 mb-6 pb-6 border-b border-gray-200">
          <div className="flex items-center justify-between">
            <span className="text-sm text-gray-700">✅ オープン</span>
            <span className="text-base font-semibold text-green-700">{stats.open_count}</span>
          </div>
          <div className="flex items-center justify-between">
            <span className="text-sm text-gray-700">🔒 クローズ</span>
            <span className="text-base font-semibold text-gray-600">{stats.closed_count}</span>
          </div>
          <div className="flex items-center justify-between">
            <span className="text-sm text-gray-700">🎉 マージ済み</span>
            <span className="text-base font-semibold text-purple-600">{stats.merged_count}</span>
          </div>
        </div>

        {/* 成功率指標 */}
        <div className="space-y-3">
          <div data-testid="merge-rate">
            <div className="flex items-center justify-between mb-1">
              <span className="text-sm text-gray-700">マージ率</span>
              <span className="text-base font-bold text-purple-600">
                {formatPercentage(stats.merge_rate)}
              </span>
            </div>
            <div className="w-full bg-gray-200 rounded-full h-2">
              <div
                className="bg-purple-600 h-2 rounded-full transition-all duration-300"
                style={{ width: `${stats.merge_rate * 100}%` }}
              ></div>
            </div>
          </div>

          <div>
            <div className="flex items-center justify-between mb-1">
              <span className="text-sm text-gray-700">成功率</span>
              <span className="text-base font-bold text-green-700">
                {formatPercentage(stats.success_rate)}
              </span>
            </div>
            <div className="w-full bg-gray-200 rounded-full h-2">
              <div
                className="bg-green-600 h-2 rounded-full transition-all duration-300"
                style={{ width: `${stats.success_rate * 100}%` }}
              ></div>
            </div>
          </div>
        </div>

        {/* リポジトリ別統計（上位3件） */}
        {Object.keys(stats.by_repository).length > 0 && (
          <div className="mt-6 pt-6 border-t border-gray-200">
            <div className="text-sm font-medium text-gray-700 mb-3">📦 リポジトリ別</div>
            <div className="space-y-2">
              {Object.entries(stats.by_repository)
                .sort(([, a], [, b]) => b - a)
                .slice(0, 3)
                .map(([repo, count]) => (
                  <div key={repo} className="flex items-center justify-between text-xs">
                    <span className="text-gray-600 flex-1 whitespace-normal break-words">{repo}</span>
                    <span className="font-semibold text-gray-800 ml-2">{count}</span>
                  </div>
                ))}
            </div>
          </div>
        )}
      </div>
    );
  }
);

ContributionStatsWidget.displayName = 'ContributionStatsWidget';
