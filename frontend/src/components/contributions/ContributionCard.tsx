import React from 'react';
import { Contribution, CONTRIBUTION_TYPE_ICONS } from '../../types/contributions';
import { PRStatusBadge } from './PRStatusBadge';
import { TranslatedTitle } from '../common/TranslatedTitle';

interface ContributionCardProps {
  contribution: Contribution;
  compact?: boolean;
}

/**
 * 貢献カード
 * - Issue/PRの詳細表示
 * - ステータスバッジ
 * - リポジトリリンク
 */
export const ContributionCard: React.FC<ContributionCardProps> = React.memo(
  ({ contribution, compact = false }) => {
    const formatDate = (dateString: string): string => {
      const date = new Date(dateString);
      return date.toLocaleDateString('ja-JP', {
        year: 'numeric',
        month: 'short',
        day: 'numeric',
      });
    };

    const typeIcon = CONTRIBUTION_TYPE_ICONS[contribution.type] || '📝';

    if (compact) {
      return (
        <div className="contribution-card-compact flex items-center gap-3 py-3 border-b border-gray-100 last:border-b-0 hover:bg-gray-50 transition-colors duration-200" data-testid="contribution-card-compact">
          {/* タイプアイコン */}
          <div className="flex-shrink-0 text-2xl">{typeIcon}</div>

          {/* 情報 */}
          <div className="flex-1 min-w-0">
            <a
              href={contribution.url}
              target="_blank"
              rel="noopener noreferrer"
              className="text-sm font-medium text-blue-600 hover:text-blue-800 hover:underline block whitespace-normal break-words"
            >
              <TranslatedTitle
                originalText={contribution.title}
                className="inline"
              />
            </a>
            <div className="flex items-center gap-2 mt-1 text-xs text-gray-600">
              <span>{contribution.repository}</span>
              <span className="text-gray-400">•</span>
              <span>#{contribution.number}</span>
              <span className="text-gray-400">•</span>
              <span>{formatDate(contribution.updated_at)}</span>
            </div>
          </div>

          {/* ステータス */}
          <div className="flex-shrink-0">
            <PRStatusBadge status={contribution.status} size="sm" />
          </div>
        </div>
      );
    }

    return (
      <div className="contribution-card bg-white rounded-lg shadow-sm border border-gray-200 p-4 hover:shadow-md transition-shadow duration-200" data-testid="contribution-card">
        {/* ヘッダー */}
        <div className="flex items-start justify-between mb-3">
          <div className="flex items-center gap-2">
            <span className="text-2xl">{typeIcon}</span>
            <div>
              <a
                href={contribution.url}
                target="_blank"
                rel="noopener noreferrer"
                className="text-base font-semibold text-blue-600 hover:text-blue-800 hover:underline inline-flex items-center"
              >
                <TranslatedTitle
                  originalText={contribution.title}
                  className="inline"
                />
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
                    d="M10 6H6a2 2 0 00-2 2v10a2 2 0 002 2h10a2 2 0 002-2v-4M14 4h6m0 0v6m0-6L10 14"
                  />
                </svg>
              </a>
            </div>
          </div>
          <PRStatusBadge status={contribution.status} size="md" />
        </div>

        {/* リポジトリ情報 */}
        <div className="flex items-center gap-2 mb-3 text-sm text-gray-600">
          <a
            href={`https://github.com/${contribution.repository}`}
            target="_blank"
            rel="noopener noreferrer"
            className="flex items-center gap-1 hover:text-blue-600 hover:underline"
          >
            <svg className="w-4 h-4" fill="currentColor" viewBox="0 0 16 16">
              <path d="M8 0C3.58 0 0 3.58 0 8c0 3.54 2.29 6.53 5.47 7.59.4.07.55-.17.55-.38 0-.19-.01-.82-.01-1.49-2.01.37-2.53-.49-2.69-.94-.09-.23-.48-.94-.82-1.13-.28-.15-.68-.52-.01-.53.63-.01 1.08.58 1.23.82.72 1.21 1.87.87 2.33.66.07-.52.28-.87.51-1.07-1.78-.2-3.64-.89-3.64-3.95 0-.87.31-1.59.82-2.15-.08-.2-.36-1.02.08-2.12 0 0 .67-.21 2.2.82.64-.18 1.32-.27 2-.27.68 0 1.36.09 2 .27 1.53-1.04 2.2-.82 2.2-.82.44 1.1.16 1.92.08 2.12.51.56.82 1.27.82 2.15 0 3.07-1.87 3.75-3.65 3.95.29.25.54.73.54 1.48 0 1.07-.01 1.93-.01 2.2 0 .21.15.46.55.38A8.013 8.013 0 0016 8c0-4.42-3.58-8-8-8z" />
            </svg>
            <span>{contribution.repository}</span>
          </a>
          <span className="text-gray-400">•</span>
          <span>#{contribution.number}</span>
        </div>

        {/* ラベル */}
        {contribution.labels.length > 0 && (
          <div className="flex flex-wrap gap-1.5 mb-3">
            {contribution.labels.slice(0, 5).map((label) => (
              <span
                key={label}
                className="px-2 py-0.5 text-xs font-medium rounded bg-gray-100 text-gray-700 border border-gray-200"
              >
                {label}
              </span>
            ))}
            {contribution.labels.length > 5 && (
              <span className="px-2 py-0.5 text-xs text-gray-500">+{contribution.labels.length - 5}</span>
            )}
          </div>
        )}

        {/* タイムスタンプ */}
        <div className="flex items-center gap-4 text-xs text-gray-600">
          <span>作成: {formatDate(contribution.created_at)}</span>
          <span>更新: {formatDate(contribution.updated_at)}</span>
          {contribution.merged_at && (
            <span className="text-purple-600 font-medium">
              マージ: {formatDate(contribution.merged_at)}
            </span>
          )}
          {contribution.closed_at && !contribution.merged_at && (
            <span className="text-gray-600">
              クローズ: {formatDate(contribution.closed_at)}
            </span>
          )}
        </div>
      </div>
    );
  }
);

ContributionCard.displayName = 'ContributionCard';
