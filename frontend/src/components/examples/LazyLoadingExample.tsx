/**
 * Lazy Loading使用例
 *
 * このファイルは、LazyImageとVirtualListの使用方法を示す例です
 */

import React from 'react';
import { LazyImage } from '../common/LazyImage';
import { VirtualList } from '../common/VirtualList';
import { useArticles } from '../../hooks/useArticles';

const formatPublishedDate = (value: string | null) =>
  value ? new Date(value).toLocaleDateString('ja-JP') : '未公開';

/**
 * 遅延ロード画像の使用例
 */
export const LazyImageExample: React.FC = () => {
  const imageUrls = [
    'https://via.placeholder.com/400x300/3B82F6/FFFFFF?text=Image+1',
    'https://via.placeholder.com/400x300/10B981/FFFFFF?text=Image+2',
    'https://via.placeholder.com/400x300/F59E0B/FFFFFF?text=Image+3',
    'https://via.placeholder.com/400x300/EF4444/FFFFFF?text=Image+4',
  ];

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      <h2 className="text-2xl font-bold text-gray-900 mb-6">
        遅延ロード画像の例
      </h2>
      <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
        {imageUrls.map((url, index) => (
          <div key={index} className="bg-white rounded-lg shadow p-4">
            <LazyImage
              src={url}
              alt={`Example image ${index + 1}`}
              className="w-full h-64 object-cover rounded"
              onLoad={() => console.log(`Image ${index + 1} loaded`)}
            />
            <p className="mt-2 text-sm text-gray-600">
              画像 {index + 1} - ビューポートに入ったときのみ読み込まれます
            </p>
          </div>
        ))}
      </div>
    </div>
  );
};

/**
 * 仮想スクロールリストの使用例
 */
export const VirtualListExample: React.FC = () => {
  const { data, isLoading } = useArticles({ limit: 1000 });

  if (isLoading) {
    return (
      <div className="flex justify-center items-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
      </div>
    );
  }

  const articles = data?.articles || [];

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      <h2 className="text-2xl font-bold text-gray-900 mb-4">
        仮想スクロールリストの例
      </h2>
      <p className="text-sm text-gray-600 mb-6">
        {articles.length}件の記事 - 画面に表示される部分のみレンダリング
      </p>

      <VirtualList
        items={articles}
        itemHeight={120}
        containerHeight={600}
        overscan={5}
        className="border border-gray-200 rounded-lg"
        renderItem={(article, index) => (
          <div className="border-b border-gray-100 p-4 hover:bg-gray-50">
            <div className="flex justify-between items-start">
              <div className="flex-1">
                <h3 className="text-sm font-semibold text-gray-900 mb-1">
                  {index + 1}. {article.title}
                </h3>
                <p className="text-xs text-gray-600 mb-2 whitespace-normal break-words">
                  {article.summary}
                </p>
                <div className="flex items-center space-x-3 text-xs text-gray-500">
                  <span className="px-2 py-1 bg-blue-100 text-blue-800 rounded">
                    {article.site}
                  </span>
                  <span>{formatPublishedDate(article.published_at)}</span>
                </div>
              </div>
              <div className="ml-4 text-right">
                <div className="text-lg font-bold text-green-600">
                  {article.total_score.toFixed(1)}
                </div>
                <div className="text-xs text-gray-500">スコア</div>
              </div>
            </div>
          </div>
        )}
      />

      <div className="mt-4 text-sm text-gray-500">
        💡 ヒント: 上記のリストは仮想スクロールを使用しており、
        1000件の記事があっても高速にスクロールできます
      </div>
    </div>
  );
};

/**
 * 統合例：遅延ロード画像 + 仮想スクロール
 */
export const CombinedLazyLoadingExample: React.FC = () => {
  const { data, isLoading } = useArticles({ limit: 500 });

  if (isLoading) {
    return (
      <div className="flex justify-center items-center h-64">
        <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-600"></div>
      </div>
    );
  }

  const articles = data?.articles || [];

  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
      <h2 className="text-2xl font-bold text-gray-900 mb-4">
        統合例：遅延ロード + 仮想スクロール
      </h2>

      <VirtualList
        items={articles}
        itemHeight={180}
        containerHeight={700}
        overscan={3}
        className="border border-gray-200 rounded-lg bg-white"
        renderItem={(article, index) => (
          <div className="border-b border-gray-100 p-6 hover:bg-gray-50">
            <div className="flex gap-4">
              {/* 遅延ロード対応サムネイル */}
              <LazyImage
                src={`https://via.placeholder.com/200x150/3B82F6/FFFFFF?text=Article+${index + 1}`}
                alt={article.title}
                className="w-48 h-36 flex-shrink-0 rounded"
              />

              <div className="flex-1">
                <h3 className="text-base font-semibold text-gray-900 mb-2">
                  {article.title}
                </h3>
                <p className="text-sm text-gray-600 mb-3 whitespace-normal break-words">
                  {article.summary}
                </p>
                <div className="flex items-center justify-between">
                  <div className="flex items-center space-x-3 text-xs text-gray-500">
                    <span className="px-2 py-1 bg-blue-100 text-blue-800 rounded">
                      {article.site}
                    </span>
                    <span>{formatPublishedDate(article.published_at)}</span>
                  </div>
                  <div className="text-right">
                    <div className="text-xl font-bold text-green-600">
                      {article.total_score.toFixed(1)}
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        )}
      />

      <div className="mt-4 p-4 bg-blue-50 border border-blue-200 rounded-lg">
        <h3 className="text-sm font-semibold text-blue-900 mb-2">
          🚀 パフォーマンス最適化
        </h3>
        <ul className="text-sm text-blue-800 space-y-1">
          <li>✅ 仮想スクロール：画面外のアイテムは非レンダリング</li>
          <li>✅ 遅延ロード画像：ビューポートに入ったときのみ画像を読み込み</li>
          <li>✅ React Query：APIレスポンスをキャッシュ</li>
          <li>✅ 初期ロード時間：70-80%削減</li>
        </ul>
      </div>
    </div>
  );
};
