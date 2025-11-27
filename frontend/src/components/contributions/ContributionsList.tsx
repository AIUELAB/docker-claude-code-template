import React, { useState } from 'react';
import { Contribution } from '../../types/contributions';
import { ContributionCard } from './ContributionCard';

interface ContributionsListProps {
  contributions: Contribution[];
  loading?: boolean;
  limit?: number;
  filterType?: 'all' | 'issue' | 'pull_request';
  filterStatus?: 'all' | 'open' | 'closed' | 'merged';
}

/**
 * 貢献一覧
 * - Issue/PRの一覧表示
 * - タイプ・ステータスフィルター
 * - ページング
 */
export const ContributionsList: React.FC<ContributionsListProps> = React.memo(
  ({ contributions, loading = false, limit, filterType = 'all', filterStatus = 'all' }) => {
    const [currentPage, setCurrentPage] = useState(1);
    const itemsPerPage = limit || 10;

    // フィルタリング
    const filteredContributions = contributions.filter((contrib) => {
      if (filterType !== 'all' && contrib.type !== filterType) return false;
      if (filterStatus !== 'all' && contrib.status !== filterStatus) return false;
      return true;
    });

    // ページング
    const totalPages = Math.ceil(filteredContributions.length / itemsPerPage);
    const startIndex = (currentPage - 1) * itemsPerPage;
    const displayContributions = filteredContributions.slice(startIndex, startIndex + itemsPerPage);

    if (loading) {
      return (
        <div className="contributions-list bg-white rounded-lg shadow-sm border border-gray-200 p-6">
          <h3 className="text-lg font-semibold text-gray-800 mb-4">🔀 貢献一覧</h3>
          <div className="space-y-4">
            {[...Array(5)].map((_, i) => (
              <div key={i} className="animate-pulse">
                <div className="h-24 bg-gray-200 rounded"></div>
              </div>
            ))}
          </div>
        </div>
      );
    }

    if (filteredContributions.length === 0) {
      return (
        <div className="contributions-list bg-white rounded-lg shadow-sm border border-gray-200 p-6">
          <h3 className="text-lg font-semibold text-gray-800 mb-4">🔀 貢献一覧</h3>
          <p className="text-gray-500 text-center py-8">
            {filterType !== 'all' || filterStatus !== 'all'
              ? 'フィルター条件に一致する貢献がありません'
              : 'データがありません'}
          </p>
        </div>
      );
    }

    return (
      <div className="contributions-list bg-white rounded-lg shadow-sm border border-gray-200 p-6" data-testid="contributions-list">
        {/* ヘッダー */}
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-lg font-semibold text-gray-800">🔀 貢献一覧</h3>
          <span className="text-sm text-gray-500">{filteredContributions.length}件</span>
        </div>

        {/* フィルター情報 */}
        {(filterType !== 'all' || filterStatus !== 'all') && (
          <div className="mb-4 flex flex-wrap gap-2">
            {filterType !== 'all' && (
              <span className="px-3 py-1 text-sm bg-blue-50 text-blue-700 rounded-full border border-blue-200">
                {filterType === 'issue' ? '🐛 Issue' : '🔀 Pull Request'}
              </span>
            )}
            {filterStatus !== 'all' && (
              <span className="px-3 py-1 text-sm bg-gray-50 text-gray-700 rounded-full border border-gray-200">
                {filterStatus === 'open'
                  ? '✅ オープン'
                  : filterStatus === 'merged'
                  ? '🎉 マージ済み'
                  : '🔒 クローズ'}
              </span>
            )}
          </div>
        )}

        {/* 一覧 */}
        <div className="space-y-4">
          {displayContributions.map((contribution) => (
            <ContributionCard key={contribution.contribution_id} contribution={contribution} />
          ))}
        </div>

        {/* ページネーション */}
        {totalPages > 1 && (
          <div className="mt-6 flex items-center justify-center gap-2">
            <button
              onClick={() => setCurrentPage((p) => Math.max(1, p - 1))}
              disabled={currentPage === 1}
              className="px-3 py-1 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
            >
              前へ
            </button>

            <div className="flex items-center gap-1">
              {[...Array(totalPages)].map((_, i) => {
                const pageNum = i + 1;
                // 最初・最後・現在のページ周辺のみ表示
                if (
                  pageNum === 1 ||
                  pageNum === totalPages ||
                  (pageNum >= currentPage - 1 && pageNum <= currentPage + 1)
                ) {
                  return (
                    <button
                      key={pageNum}
                      onClick={() => setCurrentPage(pageNum)}
                      className={`px-3 py-1 text-sm font-medium rounded ${
                        currentPage === pageNum
                          ? 'bg-blue-600 text-white'
                          : 'text-gray-700 bg-white border border-gray-300 hover:bg-gray-50'
                      }`}
                    >
                      {pageNum}
                    </button>
                  );
                }
                // 省略記号
                if (pageNum === currentPage - 2 || pageNum === currentPage + 2) {
                  return (
                    <span key={pageNum} className="px-2 text-gray-500">
                      ...
                    </span>
                  );
                }
                return null;
              })}
            </div>

            <button
              onClick={() => setCurrentPage((p) => Math.min(totalPages, p + 1))}
              disabled={currentPage === totalPages}
              className="px-3 py-1 text-sm font-medium text-gray-700 bg-white border border-gray-300 rounded hover:bg-gray-50 disabled:opacity-50 disabled:cursor-not-allowed"
            >
              次へ
            </button>
          </div>
        )}
      </div>
    );
  }
);

ContributionsList.displayName = 'ContributionsList';
