import React, { useState } from 'react';
import { useQuery } from '@tanstack/react-query';
import { TipCard } from '../components/common/TipCard';
import { TipResponse, PaginatedTipResponse, TipStatsResponse, TipCategory, TipType } from '../types/api';

/**
 * Tipsページ
 * 技術記事から抽出されたTipsを表示
 */
export const Tips: React.FC = () => {
  const [selectedCategory, setSelectedCategory] = useState<string | null>(null);
  const [selectedType, setSelectedType] = useState<string | null>(null);
  const [minPracticality, setMinPracticality] = useState<number>(0);
  const [minReproducibility, setMinReproducibility] = useState<number>(0);
  const [searchQuery, setSearchQuery] = useState<string>('');
  const [page, setPage] = useState<number>(1);
  const pageSize = 12;

  // Tips一覧取得
  const { data: tipsData, isLoading: tipsLoading } = useQuery<PaginatedTipResponse>({
    queryKey: [
      'tips',
      page,
      selectedCategory,
      selectedType,
      minPracticality,
      minReproducibility,
      searchQuery,
    ],
    queryFn: async () => {
      const params = new URLSearchParams({
        skip: ((page - 1) * pageSize).toString(),
        limit: pageSize.toString(),
      });
      if (selectedCategory) params.append('category', selectedCategory);
      if (selectedType) params.append('tip_type', selectedType);
      if (minPracticality > 0) params.append('min_practicality', minPracticality.toString());
      if (minReproducibility > 0) params.append('min_reproducibility', minReproducibility.toString());
      if (searchQuery) params.append('search', searchQuery);

      const response = await fetch(`/api/tips?${params}`);
      if (!response.ok) throw new Error('Failed to fetch tips');
      return response.json();
    },
  });

  // Tips統計取得
  const { data: statsData } = useQuery<TipStatsResponse>({
    queryKey: ['tips-stats'],
    queryFn: async () => {
      const response = await fetch('/api/tips/stats');
      if (!response.ok) throw new Error('Failed to fetch tips stats');
      return response.json();
    },
  });

  const totalPages = tipsData ? Math.ceil(tipsData.total / pageSize) : 0;

  // カテゴリタブ
  const categories = [
    { id: null, label: 'すべて', icon: '📌' },
    { id: TipCategory.SETTING, label: '設定', icon: '⚙️' },
    { id: TipCategory.PROMPT, label: 'プロンプト', icon: '💬' },
    { id: TipCategory.SHORTCUT, label: 'ショートカット', icon: '⌨️' },
    { id: TipCategory.WORKFLOW, label: 'ワークフロー', icon: '🔄' },
    { id: TipCategory.COMMAND, label: 'コマンド', icon: '💻' },
    { id: TipCategory.CONFIG, label: '設定ファイル', icon: '📝' },
  ];

  // タイプフィルター
  const types = [
    { id: null, label: 'すべて' },
    { id: TipType.QUICK_WIN, label: 'すぐに使える' },
    { id: TipType.OPTIMIZATION, label: '最適化' },
    { id: TipType.TROUBLESHOOTING, label: 'トラブルシューティング' },
    { id: TipType.BEST_PRACTICE, label: 'ベストプラクティス' },
  ];

  return (
    <div className="min-h-screen bg-gradient-to-br from-gray-900 via-purple-900/20 to-gray-900 p-6">
      {/* ヘッダー */}
      <div className="mb-8">
        <h1 className="mb-2 text-4xl font-bold text-white">💡 実践Tips集</h1>
        <p className="text-gray-400">技術記事から抽出された実用的なTips</p>
      </div>

      {/* 統計ウィジェット */}
      {statsData && (
        <div className="mb-8 grid grid-cols-1 gap-4 md:grid-cols-4">
          <div className="rounded-xl border border-white/10 bg-gradient-to-br from-white/5 to-white/0 p-6 backdrop-blur-sm">
            <div className="text-sm text-gray-400">総Tips数</div>
            <div className="text-3xl font-bold text-white">{statsData.total_tips}</div>
          </div>
          <div className="rounded-xl border border-white/10 bg-gradient-to-br from-white/5 to-white/0 p-6 backdrop-blur-sm">
            <div className="text-sm text-gray-400">高品質Tips</div>
            <div className="text-3xl font-bold text-green-400">{statsData.high_quality_count}</div>
          </div>
          <div className="rounded-xl border border-white/10 bg-gradient-to-br from-white/5 to-white/0 p-6 backdrop-blur-sm">
            <div className="text-sm text-gray-400">平均実用性</div>
            <div className="text-3xl font-bold text-blue-400">
              {statsData.avg_practicality_score.toFixed(1)}
            </div>
          </div>
          <div className="rounded-xl border border-white/10 bg-gradient-to-br from-white/5 to-white/0 p-6 backdrop-blur-sm">
            <div className="text-sm text-gray-400">平均再現性</div>
            <div className="text-3xl font-bold text-purple-400">
              {statsData.avg_reproducibility_score.toFixed(1)}
            </div>
          </div>
        </div>
      )}

      {/* カテゴリタブ */}
      <div className="mb-6 flex flex-wrap gap-2">
        {categories.map((category) => (
          <button
            key={category.id || 'all'}
            onClick={() => {
              setSelectedCategory(category.id);
              setPage(1);
            }}
            className={`flex items-center gap-2 rounded-lg px-4 py-2 text-sm font-medium transition-all ${
              selectedCategory === category.id
                ? 'border-purple-500 bg-purple-500/20 text-purple-300 shadow-lg shadow-purple-500/20'
                : 'border-white/10 bg-white/5 text-gray-400 hover:border-purple-500/50 hover:bg-purple-500/10 hover:text-purple-300'
            } border backdrop-blur-sm`}
          >
            <span className="text-lg">{category.icon}</span>
            <span>{category.label}</span>
          </button>
        ))}
      </div>

      {/* フィルターパネル */}
      <div className="mb-6 rounded-xl border border-white/10 bg-gradient-to-br from-white/5 to-white/0 p-6 backdrop-blur-sm">
        <div className="grid grid-cols-1 gap-4 md:grid-cols-2 lg:grid-cols-4">
          {/* タイプフィルター */}
          <div>
            <label className="mb-2 block text-sm font-medium text-gray-300">タイプ</label>
            <select
              value={selectedType || ''}
              onChange={(e) => {
                setSelectedType(e.target.value || null);
                setPage(1);
              }}
              className="w-full rounded-lg border border-white/10 bg-white/5 px-3 py-2 text-sm text-white backdrop-blur-sm focus:border-purple-500 focus:outline-none focus:ring-2 focus:ring-purple-500/50"
            >
              {types.map((type) => (
                <option key={type.id || 'all'} value={type.id || ''}>
                  {type.label}
                </option>
              ))}
            </select>
          </div>

          {/* 実用性スコアフィルター */}
          <div>
            <label className="mb-2 block text-sm font-medium text-gray-300">
              最小実用性スコア: {minPracticality}
            </label>
            <input
              type="range"
              min="0"
              max="100"
              step="10"
              value={minPracticality}
              onChange={(e) => {
                setMinPracticality(Number(e.target.value));
                setPage(1);
              }}
              className="w-full accent-purple-500"
            />
          </div>

          {/* 再現性スコアフィルター */}
          <div>
            <label className="mb-2 block text-sm font-medium text-gray-300">
              最小再現性スコア: {minReproducibility}
            </label>
            <input
              type="range"
              min="0"
              max="100"
              step="10"
              value={minReproducibility}
              onChange={(e) => {
                setMinReproducibility(Number(e.target.value));
                setPage(1);
              }}
              className="w-full accent-purple-500"
            />
          </div>

          {/* 検索 */}
          <div>
            <label className="mb-2 block text-sm font-medium text-gray-300">検索</label>
            <input
              type="text"
              value={searchQuery}
              onChange={(e) => {
                setSearchQuery(e.target.value);
                setPage(1);
              }}
              placeholder="キーワード検索..."
              className="w-full rounded-lg border border-white/10 bg-white/5 px-3 py-2 text-sm text-white placeholder-gray-500 backdrop-blur-sm focus:border-purple-500 focus:outline-none focus:ring-2 focus:ring-purple-500/50"
            />
          </div>
        </div>
      </div>

      {/* Tips一覧 */}
      {tipsLoading ? (
        <div className="flex h-64 items-center justify-center">
          <div className="h-12 w-12 animate-spin rounded-full border-4 border-purple-500/20 border-t-purple-500"></div>
        </div>
      ) : tipsData && tipsData.items.length > 0 ? (
        <>
          <div className="mb-8 grid grid-cols-1 gap-6 md:grid-cols-2 lg:grid-cols-3">
            {tipsData.items.map((tip) => (
              <TipCard key={tip.id} tip={tip} />
            ))}
          </div>

          {/* ページネーション */}
          {totalPages > 1 && (
            <div className="flex items-center justify-center gap-2">
              <button
                onClick={() => setPage((p) => Math.max(1, p - 1))}
                disabled={page === 1}
                className="rounded-lg border border-white/10 bg-white/5 px-4 py-2 text-sm font-medium text-white backdrop-blur-sm transition-all hover:border-purple-500/50 hover:bg-purple-500/10 disabled:cursor-not-allowed disabled:opacity-50 disabled:hover:border-white/10 disabled:hover:bg-white/5"
              >
                前へ
              </button>
              <span className="text-sm text-gray-400">
                {page} / {totalPages}
              </span>
              <button
                onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
                disabled={page === totalPages}
                className="rounded-lg border border-white/10 bg-white/5 px-4 py-2 text-sm font-medium text-white backdrop-blur-sm transition-all hover:border-purple-500/50 hover:bg-purple-500/10 disabled:cursor-not-allowed disabled:opacity-50 disabled:hover:border-white/10 disabled:hover:bg-white/5"
              >
                次へ
              </button>
            </div>
          )}
        </>
      ) : (
        <div className="rounded-xl border border-white/10 bg-gradient-to-br from-white/5 to-white/0 p-12 text-center backdrop-blur-sm">
          <div className="mb-4 text-6xl">🔍</div>
          <h3 className="mb-2 text-xl font-bold text-white">Tipsが見つかりませんでした</h3>
          <p className="text-gray-400">フィルター条件を変更してお試しください</p>
        </div>
      )}
    </div>
  );
};
