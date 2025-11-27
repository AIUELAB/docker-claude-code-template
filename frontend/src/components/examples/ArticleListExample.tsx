/**
 * React Query使用例 - 記事一覧コンポーネント
 *
 * このファイルは、既存のArticleListコンポーネントをReact Queryに
 * 移行する際の参考例として使用してください
 */

import React, { useState } from 'react';
import { useArticles, type ArticleFilters } from '../../hooks/useArticles';

export const ArticleListExample: React.FC = () => {
  // フィルタ状態管理
  const [filters, setFilters] = useState<ArticleFilters>({
    skip: 0,
    limit: 20,
    site: null,
    sort_by: 'published_at',
    order: 'desc',
  });

  // React Queryフックでデータ取得（キャッシュ付き）
  const { data, isLoading, error, refetch } = useArticles(filters);

  // ローディング状態
  if (isLoading) {
    return (
      <div className="flex justify-center items-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
      </div>
    );
  }

  // エラー状態
  if (error) {
    return (
      <div className="bg-red-50 border border-red-200 rounded-lg p-4 m-4">
        <p className="text-sm text-red-800">
          エラーが発生しました: {error instanceof Error ? error.message : '不明なエラー'}
        </p>
        <button
          onClick={() => refetch()}
          className="mt-2 px-4 py-2 bg-red-600 text-white rounded-md hover:bg-red-700"
        >
          再読み込み
        </button>
      </div>
    );
  }

  // データ表示
  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      {/* フィルタコントロール */}
      <div className="mb-6 flex gap-4">
        <select
          value={filters.site || ''}
          onChange={(e) =>
            setFilters({ ...filters, site: e.target.value || null, skip: 0 })
          }
          className="px-4 py-2 border border-gray-300 rounded-md"
        >
          <option value="">すべてのサイト</option>
          <option value="openai">OpenAI</option>
          <option value="anthropic">Anthropic</option>
          <option value="cursor">Cursor</option>
        </select>

        <button
          onClick={() => refetch()}
          className="px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700"
        >
          🔄 再読み込み
        </button>
      </div>

      {/* 記事一覧 */}
      <div className="space-y-4">
        <p className="text-sm text-gray-600">
          {data?.total || 0}件の記事が見つかりました
        </p>

        {data?.articles.map((article) => {
          const publishedDate = article.published_at
            ? new Date(article.published_at).toLocaleDateString('ja-JP')
            : '未公開'

          return (
            <div
            key={article.canonical_url}
            className="bg-white rounded-lg shadow p-6 hover:shadow-md transition-shadow"
          >
            <div className="flex justify-between items-start">
              <div className="flex-1">
                <h3 className="text-lg font-semibold text-gray-900 mb-2">
                  {article.title}
                </h3>
                <p className="text-sm text-gray-600 mb-3">{article.summary}</p>
                <div className="flex items-center space-x-4 text-xs text-gray-500">
                  <span className="px-2 py-1 bg-blue-100 text-blue-800 rounded">
                    {article.site}
                  </span>
                  <span>{publishedDate}</span>
                </div>
              </div>
              <div className="ml-4 text-right">
                <div className="text-2xl font-bold text-green-600">
                  {article.total_score.toFixed(1)}
                </div>
                <div className="text-xs text-gray-500">総合スコア</div>
              </div>
            </div>
          </div>
          )
        })}
      </div>

      {/* ページネーション */}
      <div className="mt-6 flex justify-center gap-2">
        <button
          onClick={() =>
            setFilters({ ...filters, skip: Math.max(0, (filters.skip || 0) - (filters.limit || 20)) })
          }
          disabled={(filters.skip || 0) === 0}
          className="px-4 py-2 bg-gray-200 rounded-md disabled:opacity-50"
        >
          前へ
        </button>
        <button
          onClick={() =>
            setFilters({ ...filters, skip: (filters.skip || 0) + (filters.limit || 20) })
          }
          disabled={(filters.skip || 0) + (filters.limit || 20) >= (data?.total || 0)}
          className="px-4 py-2 bg-gray-200 rounded-md disabled:opacity-50"
        >
          次へ
        </button>
      </div>
    </div>
  );
};
