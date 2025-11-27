import React from 'react';
import { TrendingRepository, SEVERITY_COLORS } from '../../types/updates';

interface TrendingReposListProps {
  repos: TrendingRepository[];
  loading?: boolean;
  limit?: number;
}

/**
 * トレンドリポジトリ一覧
 * - スター急増リポジトリ
 * - 増加数ランキング
 * - 現在のスター数
 */
export const TrendingReposList: React.FC<TrendingReposListProps> = React.memo(
  ({ repos, loading = false, limit }) => {
    const displayRepos = limit ? repos.slice(0, limit) : repos;

    if (loading) {
      return (
        <div className="trending-repos-list bg-white rounded-lg shadow-sm border border-gray-200 p-6">
          <h3 className="text-lg font-semibold text-gray-800 mb-4">🔥 トレンドリポジトリ</h3>
          <div className="space-y-3">
            {[...Array(3)].map((_, i) => (
              <div key={i} className="animate-pulse">
                <div className="h-16 bg-gray-200 rounded"></div>
              </div>
            ))}
          </div>
        </div>
      );
    }

    if (displayRepos.length === 0) {
      return (
        <div className="trending-repos-list bg-white rounded-lg shadow-sm border border-gray-200 p-6">
          <h3 className="text-lg font-semibold text-gray-800 mb-4">🔥 トレンドリポジトリ</h3>
          <p className="text-gray-500 text-center py-8">
            トレンドリポジトリがありません
          </p>
        </div>
      );
    }

    const formatNumber = (num: number): string => {
      if (num >= 1000) {
        return `${(num / 1000).toFixed(1)}k`;
      }
      return num.toString();
    };

    return (
      <div className="trending-repos-list bg-white rounded-lg shadow-sm border border-gray-200 p-6">
        {/* ヘッダー */}
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-lg font-semibold text-gray-800">🔥 トレンドリポジトリ</h3>
          <span className="text-sm text-gray-500">{displayRepos.length}件</span>
        </div>

        {/* リスト */}
        <div className="space-y-3">
          {displayRepos.map((repo, index) => {
            const severityColor = SEVERITY_COLORS[repo.severity] || SEVERITY_COLORS.low;

            return (
              <div
                key={repo.repository}
                className={`flex items-center gap-3 p-3 rounded-lg border ${severityColor} hover:shadow-md transition-shadow duration-200`}
              >
                {/* ランキング */}
                <div className="flex-shrink-0 w-8 h-8 flex items-center justify-center rounded-full bg-gradient-to-br from-orange-400 to-red-500 text-white font-bold text-sm">
                  {index + 1}
                </div>

                {/* リポジトリ情報 */}
                <div className="flex-1 min-w-0">
                  <a
                    href={`https://github.com/${repo.repository}`}
                    target="_blank"
                    rel="noopener noreferrer"
                    className="text-sm font-semibold text-blue-600 hover:text-blue-800 hover:underline block whitespace-normal break-words"
                  >
                    {repo.repository}
                  </a>
                  <div className="flex items-center gap-2 mt-1 text-xs text-gray-600">
                    <span className="flex items-center gap-1">
                      ⭐ {formatNumber(repo.current_stars)}
                    </span>
                    <span className="text-gray-400">•</span>
                    <span>{repo.period_days}日間</span>
                  </div>
                </div>

                {/* スター増加数 */}
                <div className="flex-shrink-0 text-right">
                  <div className="text-lg font-bold text-green-600">
                    +{formatNumber(repo.stars_increase)}
                  </div>
                  <div className="text-xs text-gray-500">スター増加</div>
                </div>
              </div>
            );
          })}
        </div>

        {/* もっと見るリンク */}
        {limit && repos.length > limit && (
          <div className="mt-4 text-center">
            <button className="text-sm text-blue-600 hover:text-blue-800 hover:underline">
              さらに{repos.length - limit}件を表示
            </button>
          </div>
        )}
      </div>
    );
  }
);

TrendingReposList.displayName = 'TrendingReposList';
