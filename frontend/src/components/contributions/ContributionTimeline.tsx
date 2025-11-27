import React from 'react';
import { Contribution, CONTRIBUTION_TYPE_ICONS } from '../../types/contributions';
import { PRStatusBadge } from './PRStatusBadge';

interface ContributionTimelineProps {
  contributions: Contribution[];
  loading?: boolean;
}

/**
 * 貢献タイムライン
 * - 時系列の貢献履歴
 * - ビジュアルタイムライン表示
 * - マイルストーンハイライト
 */
export const ContributionTimeline: React.FC<ContributionTimelineProps> = React.memo(
  ({ contributions, loading = false }) => {
    if (loading) {
      return (
        <div className="contribution-timeline bg-white rounded-lg shadow-sm border border-gray-200 p-6">
          <div className="animate-pulse">
            <div className="h-4 bg-gray-200 rounded w-1/3 mb-6"></div>
            <div className="space-y-6">
              {[...Array(3)].map((_, i) => (
                <div key={i} className="flex gap-4">
                  <div className="w-12 h-12 bg-gray-200 rounded-full"></div>
                  <div className="flex-1 space-y-2">
                    <div className="h-4 bg-gray-200 rounded w-3/4"></div>
                    <div className="h-3 bg-gray-200 rounded w-1/2"></div>
                  </div>
                </div>
              ))}
            </div>
          </div>
        </div>
      );
    }

    if (contributions.length === 0) {
      return (
        <div className="contribution-timeline bg-white rounded-lg shadow-sm border border-gray-200 p-6">
          <h3 className="text-lg font-semibold text-gray-800 mb-4">📅 貢献タイムライン</h3>
          <p className="text-gray-500 text-center py-8">貢献履歴がありません</p>
        </div>
      );
    }

    const formatDate = (dateString: string): string => {
      const date = new Date(dateString);
      return date.toLocaleString('ja-JP', {
        month: 'short',
        day: 'numeric',
        hour: '2-digit',
        minute: '2-digit',
      });
    };

    // 更新日時でソート（新しい順）
    const sortedContributions = [...contributions].sort(
      (a, b) => new Date(b.updated_at).getTime() - new Date(a.updated_at).getTime()
    );

    return (
      <div className="contribution-timeline bg-white rounded-lg shadow-sm border border-gray-200 p-6" data-testid="contribution-timeline">
        {/* ヘッダー */}
        <div className="mb-6">
          <h3 className="text-lg font-semibold text-gray-800 mb-1">📅 貢献タイムライン</h3>
          <p className="text-sm text-gray-600">{contributions.length}件の貢献</p>
        </div>

        {/* タイムライン */}
        <div className="relative">
          {/* 縦線 */}
          <div className="absolute left-6 top-0 bottom-0 w-0.5 bg-gray-200"></div>

          {/* タイムラインアイテム */}
          <div className="space-y-6">
            {sortedContributions.map((contribution, index) => {
              const typeIcon = CONTRIBUTION_TYPE_ICONS[contribution.type] || '📝';
              const isMilestone = contribution.status === 'merged';

              return (
                <div key={contribution.contribution_id} className="relative pl-16">
                  {/* タイムラインドット */}
                  <div
                    className={`absolute left-0 w-12 h-12 rounded-full border-4 border-white shadow-md flex items-center justify-center text-2xl ${
                      isMilestone
                        ? 'bg-gradient-to-br from-purple-400 to-purple-600'
                        : contribution.status === 'open'
                        ? 'bg-gradient-to-br from-green-400 to-green-600'
                        : 'bg-gradient-to-br from-gray-400 to-gray-600'
                    }`}
                  >
                    {typeIcon}
                  </div>

                  {/* コンテンツ */}
                  <div
                    className={`border rounded-lg p-4 ${
                      isMilestone ? 'border-purple-300 bg-purple-50' : 'border-gray-200 bg-white'
                    } hover:shadow-md transition-shadow duration-200`}
                  >
                    {/* ヘッダー */}
                    <div className="flex items-start justify-between mb-2">
                      <a
                        href={contribution.url}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="text-sm font-semibold text-blue-600 hover:text-blue-800 hover:underline flex-1"
                      >
                        {contribution.title}
                      </a>
                      <PRStatusBadge status={contribution.status} size="sm" />
                    </div>

                    {/* リポジトリ情報 */}
                    <div className="flex items-center gap-2 mb-2 text-xs text-gray-600">
                      <a
                        href={`https://github.com/${contribution.repository}`}
                        target="_blank"
                        rel="noopener noreferrer"
                        className="hover:text-blue-600 hover:underline"
                      >
                        {contribution.repository}
                      </a>
                      <span className="text-gray-400">•</span>
                      <span>#{contribution.number}</span>
                    </div>

                    {/* タイムスタンプ */}
                    <div className="flex items-center gap-3 text-xs text-gray-500">
                      <span>🕐 更新: {formatDate(contribution.updated_at)}</span>
                      {contribution.merged_at && (
                        <>
                          <span className="text-gray-400">•</span>
                          <span className="text-purple-600 font-medium">
                            🎉 マージ: {formatDate(contribution.merged_at)}
                          </span>
                        </>
                      )}
                    </div>

                    {/* ラベル */}
                    {contribution.labels.length > 0 && (
                      <div className="flex flex-wrap gap-1.5 mt-2">
                        {contribution.labels.slice(0, 3).map((label) => (
                          <span
                            key={label}
                            className="px-2 py-0.5 text-xs font-medium rounded bg-gray-100 text-gray-700 border border-gray-200"
                          >
                            {label}
                          </span>
                        ))}
                        {contribution.labels.length > 3 && (
                          <span className="px-2 py-0.5 text-xs text-gray-500">
                            +{contribution.labels.length - 3}
                          </span>
                        )}
                      </div>
                    )}

                    {/* マイルストーンバッジ */}
                    {isMilestone && (
                      <div className="mt-3 pt-3 border-t border-purple-200">
                        <span className="inline-flex items-center gap-1 px-2 py-1 text-xs font-medium text-purple-700 bg-purple-100 rounded">
                          🏆 マイルストーン達成
                        </span>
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

ContributionTimeline.displayName = 'ContributionTimeline';
