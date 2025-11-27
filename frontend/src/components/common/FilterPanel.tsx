import React, { useCallback } from 'react';

export interface FilterState {
  site: string | null;
  minScore: number | null;
  maxScore: number | null;
  sortBy: 'published_at' | 'total_score';
  order: 'asc' | 'desc';
  startDate: string | null;
  endDate: string | null;
  shouldAdopt: boolean | null;
  isAdopted: boolean | null;
}

interface FilterPanelProps {
  filters: FilterState;
  onChange: (filters: FilterState) => void;
}

/**
 * フィルタパネルコンポーネント
 *
 * Phase 6: パフォーマンス最適化
 * - React.memo適用
 * - updateFilterをuseCallbackで最適化
 */
export const FilterPanel: React.FC<FilterPanelProps> = React.memo(({ filters, onChange }) => {
  const updateFilter = useCallback(
    <K extends keyof FilterState>(key: K, value: FilterState[K]) => {
      onChange({ ...filters, [key]: value });
    },
    [filters, onChange]
  );

  return (
    <div
      className="bg-white p-4 rounded-lg shadow space-y-4"
      role="region"
      aria-labelledby="filter-panel-heading"
    >
      <h3 id="filter-panel-heading" className="text-lg font-semibold text-gray-900">フィルタ</h3>

      {/* サイト選択 */}
      <div>
        <label htmlFor="filter-site" className="block text-sm font-medium text-gray-700 mb-2">
          ソース
        </label>
        <select
          id="filter-site"
          value={filters.site || 'all'}
          onChange={(e) =>
            updateFilter('site', e.target.value === 'all' ? null : e.target.value)
          }
          className="block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500 sm:text-sm"
          aria-label="ソースサイトを選択"
        >
          <option value="all">すべて</option>
          <option value="openai">OpenAI</option>
          <option value="anthropic">Anthropic</option>
          <option value="cursor">Cursor</option>
        </select>
      </div>

      {/* 日付範囲 */}
      <div>
        <label className="block text-sm font-medium text-gray-700 mb-2">
          公開日範囲
        </label>
        <div className="space-y-2">
          <div>
            <label htmlFor="filter-start-date" className="block text-xs text-gray-500 mb-1">開始日</label>
            <input
              id="filter-start-date"
              type="date"
              value={filters.startDate ?? ''}
              onChange={(e) =>
                updateFilter('startDate', e.target.value || null)
              }
              className="block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500 sm:text-sm"
              aria-label="公開開始日を選択"
            />
          </div>
          <div>
            <label htmlFor="filter-end-date" className="block text-xs text-gray-500 mb-1">終了日</label>
            <input
              id="filter-end-date"
              type="date"
              value={filters.endDate ?? ''}
              onChange={(e) =>
                updateFilter('endDate', e.target.value || null)
              }
              className="block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500 sm:text-sm"
              aria-label="公開終了日を選択"
            />
          </div>
        </div>
      </div>

      {/* スコア範囲 */}
      <div>
        <label className="block text-sm font-medium text-gray-700 mb-2">
          評価スコア範囲
        </label>
        <div className="grid grid-cols-2 gap-2">
          <div>
            <label htmlFor="filter-min-score" className="block text-xs text-gray-500 mb-1">最小</label>
            <input
              id="filter-min-score"
              type="number"
              value={filters.minScore ?? ''}
              onChange={(e) =>
                updateFilter(
                  'minScore',
                  e.target.value ? Number(e.target.value) : null
                )
              }
              placeholder="0"
              min="0"
              max="100"
              className="block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500 sm:text-sm"
              aria-label="最小スコアを入力"
            />
          </div>
          <div>
            <label htmlFor="filter-max-score" className="block text-xs text-gray-500 mb-1">最大</label>
            <input
              id="filter-max-score"
              type="number"
              value={filters.maxScore ?? ''}
              onChange={(e) =>
                updateFilter(
                  'maxScore',
                  e.target.value ? Number(e.target.value) : null
                )
              }
              placeholder="100"
              min="0"
              max="100"
              className="block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500 sm:text-sm"
              aria-label="最大スコアを入力"
            />
          </div>
        </div>
      </div>

      {/* 採用状態フィルタ */}
      <div>
        <label className="block text-sm font-medium text-gray-700 mb-2">
          採用状態
        </label>
        <div className="space-y-2" role="group" aria-label="採用状態フィルタ">
          <label className="flex items-center">
            <input
              type="checkbox"
              checked={filters.shouldAdopt === true}
              onChange={(e) =>
                updateFilter('shouldAdopt', e.target.checked ? true : null)
              }
              className="h-4 w-4 text-blue-600 focus:ring-blue-500 border-gray-300 rounded"
              aria-label="採用推奨のみを表示"
            />
            <span className="ml-2 text-sm text-gray-700">採用推奨のみ</span>
          </label>
          <label className="flex items-center">
            <input
              type="checkbox"
              checked={filters.isAdopted === true}
              onChange={(e) =>
                updateFilter('isAdopted', e.target.checked ? true : null)
              }
              className="h-4 w-4 text-blue-600 focus:ring-blue-500 border-gray-300 rounded"
              aria-label="採用済みのみを表示"
            />
            <span className="ml-2 text-sm text-gray-700">採用済みのみ</span>
          </label>
        </div>
      </div>

      {/* ソート設定 */}
      <div>
        <label className="block text-sm font-medium text-gray-700 mb-2">
          並び順
        </label>
        <div className="space-y-2">
          <select
            id="filter-sort-by"
            value={filters.sortBy}
            onChange={(e) =>
              updateFilter('sortBy', e.target.value as 'published_at' | 'total_score')
            }
            className="block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500 sm:text-sm"
            aria-label="ソート基準を選択"
          >
            <option value="published_at">公開日</option>
            <option value="total_score">評価スコア</option>
          </select>
          <select
            id="filter-order"
            value={filters.order}
            onChange={(e) => updateFilter('order', e.target.value as 'asc' | 'desc')}
            className="block w-full px-3 py-2 border border-gray-300 rounded-md shadow-sm focus:outline-none focus:ring-blue-500 focus:border-blue-500 sm:text-sm"
            aria-label="ソート順序を選択"
          >
            <option value="desc">降順</option>
            <option value="asc">昇順</option>
          </select>
        </div>
      </div>

      {/* リセットボタン */}
      <button
        onClick={() =>
          onChange({
            site: null,
            minScore: null,
            maxScore: null,
            sortBy: 'published_at',
            order: 'desc',
            startDate: null,
            endDate: null,
            shouldAdopt: null,
            isAdopted: null,
          })
        }
        className="w-full px-4 py-2 border border-gray-300 rounded-md shadow-sm text-sm font-medium text-gray-700 bg-white hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-blue-500"
        aria-label="すべてのフィルタをリセット"
      >
        フィルタをリセット
      </button>
    </div>
  );
});

FilterPanel.displayName = 'FilterPanel';
