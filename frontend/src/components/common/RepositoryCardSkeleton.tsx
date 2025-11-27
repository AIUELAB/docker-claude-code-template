import React from 'react';

/**
 * リポジトリカードのローディングスケルトン
 * - データ読み込み中に表示
 * - アニメーション付きプレースホルダー
 */
export const RepositoryCardSkeleton: React.FC = () => {
  return (
    <div className="repository-card-skeleton bg-white rounded-lg shadow-sm border border-gray-200 p-6 animate-pulse">
      {/* ヘッダー */}
      <div className="flex items-start justify-between mb-3">
        <div className="flex-1">
          <div className="h-6 bg-gray-200 rounded w-3/4 mb-2"></div>
        </div>
        <div className="ml-4">
          <div className="h-8 w-16 bg-gray-200 rounded-full"></div>
        </div>
      </div>

      {/* 説明 */}
      <div className="mb-4 space-y-2">
        <div className="h-4 bg-gray-200 rounded w-full"></div>
        <div className="h-4 bg-gray-200 rounded w-5/6"></div>
      </div>

      {/* 統計情報 */}
      <div className="flex items-center space-x-4 mb-4">
        <div className="h-4 w-16 bg-gray-200 rounded"></div>
        <div className="h-4 w-16 bg-gray-200 rounded"></div>
        <div className="h-4 w-20 bg-gray-200 rounded"></div>
        <div className="h-4 w-24 bg-gray-200 rounded"></div>
      </div>

      {/* タグ */}
      <div className="mb-3">
        <div className="flex flex-wrap gap-2">
          <div className="h-6 w-24 bg-gray-200 rounded-full"></div>
          <div className="h-6 w-20 bg-gray-200 rounded-full"></div>
          <div className="h-6 w-28 bg-gray-200 rounded-full"></div>
        </div>
      </div>

      <div>
        <div className="flex flex-wrap gap-2">
          <div className="h-6 w-20 bg-gray-200 rounded-full"></div>
          <div className="h-6 w-24 bg-gray-200 rounded-full"></div>
        </div>
      </div>
    </div>
  );
};

/**
 * 複数のスケルトンカードを表示
 */
export const RepositoryListSkeleton: React.FC<{ count?: number }> = ({ count = 5 }) => {
  return (
    <div className="space-y-4">
      {Array.from({ length: count }).map((_, index) => (
        <RepositoryCardSkeleton key={index} />
      ))}
    </div>
  );
};

export default RepositoryCardSkeleton;
