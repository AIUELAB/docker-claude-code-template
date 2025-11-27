import React, { useState, useCallback } from 'react';

export interface FilterState {
  sources: string[];
  minScore: number;
  maxScore: number;
  category: string;
  search: string;
  dateFrom: string;
  dateTo: string;
  sortBy: string;
  sortOrder: 'asc' | 'desc';
  adoptableOnly?: boolean; // 導入可能な技術のみ表示（ライブラリ・ツール・パッケージ）
}

interface AdvancedFilterProps {
  filters: FilterState;
  onChange: (filters: FilterState) => void;
  onReset: () => void;
}

const AVAILABLE_SOURCES = [
  { value: 'openai_official', label: 'OpenAI公式' },
  { value: 'anthropic', label: 'Anthropic' },
  { value: 'cursor', label: 'Cursor' },
  { value: 'youtube', label: 'YouTube' },
  { value: 'github', label: 'GitHub' },
  { value: 'qiita', label: 'Qiita' },
  { value: 'zenn', label: 'Zenn' },
  { value: 'reddit', label: 'Reddit' },
  { value: 'hackernews', label: 'HackerNews' },
  { value: 'dev_article', label: '開発記事' },
];

const AVAILABLE_CATEGORIES = [
  { value: '', label: 'すべて' },
  { value: 'mcp', label: 'MCP' },
  { value: 'python', label: 'Python' },
  { value: 'typescript', label: 'TypeScript' },
  { value: 'javascript', label: 'JavaScript' },
  { value: 'dev_article', label: '開発記事' },
  { value: 'ai', label: 'AI' },
  { value: 'web', label: 'Web' },
];

const SORT_OPTIONS = [
  { value: 'discovered_at', label: '発見日時' },
  { value: 'total_score', label: 'スコア' },
  { value: 'title', label: 'タイトル' },
  { value: 'source', label: 'ソース' },
];

export const AdvancedFilter: React.FC<AdvancedFilterProps> = ({
  filters,
  onChange,
  onReset,
}) => {
  const [isExpanded, setIsExpanded] = useState(false);

  const handleSourceToggle = useCallback(
    (source: string) => {
      const newSources = filters.sources.includes(source)
        ? filters.sources.filter((s) => s !== source)
        : [...filters.sources, source];
      onChange({ ...filters, sources: newSources });
    },
    [filters, onChange]
  );

  const handleScoreChange = useCallback(
    (type: 'min' | 'max', value: number) => {
      if (type === 'min') {
        onChange({ ...filters, minScore: value });
      } else {
        onChange({ ...filters, maxScore: value });
      }
    },
    [filters, onChange]
  );

  const handleSearchChange = useCallback(
    (e: React.ChangeEvent<HTMLInputElement>) => {
      onChange({ ...filters, search: e.target.value });
    },
    [filters, onChange]
  );

  const handleCategoryChange = useCallback(
    (e: React.ChangeEvent<HTMLSelectElement>) => {
      onChange({ ...filters, category: e.target.value });
    },
    [filters, onChange]
  );

  const handleDateChange = useCallback(
    (type: 'from' | 'to', value: string) => {
      if (type === 'from') {
        onChange({ ...filters, dateFrom: value });
      } else {
        onChange({ ...filters, dateTo: value });
      }
    },
    [filters, onChange]
  );

  const handleSortChange = useCallback(
    (e: React.ChangeEvent<HTMLSelectElement>) => {
      onChange({ ...filters, sortBy: e.target.value });
    },
    [filters, onChange]
  );

  const handleSortOrderToggle = useCallback(() => {
    onChange({
      ...filters,
      sortOrder: filters.sortOrder === 'asc' ? 'desc' : 'asc',
    });
  }, [filters, onChange]);

  const handleAdoptableOnlyToggle = useCallback(() => {
    onChange({
      ...filters,
      adoptableOnly: !filters.adoptableOnly,
    });
  }, [filters, onChange]);

  return (
    <div className="bg-white rounded-lg shadow-md p-6 mb-6">
      {/* ヘッダー */}
      <div className="flex items-center justify-between mb-4">
        <h2 className="text-xl font-bold text-gray-800">🔍 高度なフィルター</h2>
        <div className="flex gap-2">
          <button
            onClick={() => setIsExpanded(!isExpanded)}
            className="px-4 py-2 text-sm font-medium text-gray-700 bg-gray-100 rounded-md hover:bg-gray-200 transition-colors"
          >
            {isExpanded ? '閉じる' : '展開'}
          </button>
          <button
            onClick={onReset}
            className="px-4 py-2 text-sm font-medium text-white bg-red-700 rounded-md hover:bg-red-800 transition-colors"
          >
            🔄 リセット
          </button>
        </div>
      </div>

      {/* 検索ボックス（常に表示） */}
      <div className="mb-4">
        <label className="block text-sm font-medium text-gray-700 mb-2">
          🔍 全文検索
        </label>
        <input
          type="text"
          value={filters.search}
          onChange={handleSearchChange}
          placeholder="タイトルや説明で検索..."
          className="w-full px-4 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
        />
      </div>

      {/* 導入可能な技術のみ表示トグル（常に表示） */}
      <div className="mb-4">
        <label className="flex items-center gap-3 cursor-pointer group">
          <input
            type="checkbox"
            checked={filters.adoptableOnly || false}
            onChange={handleAdoptableOnlyToggle}
            className="w-5 h-5 text-blue-600 border-gray-300 rounded focus:ring-2 focus:ring-blue-500"
          />
          <span className="text-sm font-medium text-gray-700 group-hover:text-blue-600 transition-colors">
            📦 導入可能な技術のみ表示（ライブラリ・ツール・パッケージ）
          </span>
          {filters.adoptableOnly && (
            <span className="px-2 py-1 text-xs font-semibold text-blue-800 bg-blue-100 rounded-full">
              ON
            </span>
          )}
        </label>
        <p className="mt-1 text-xs text-gray-500 ml-8">
          ※ 学習リソース（ブログ記事、YouTube動画）やGitコミットメッセージを除外します
        </p>
      </div>

      {/* 展開可能なフィルター */}
      {isExpanded && (
        <div className="space-y-6">
          {/* スコア範囲スライダー */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              🎚️ スコア範囲: {filters.minScore} - {filters.maxScore}
            </label>
            <div className="flex items-center gap-4">
              <input
                type="range"
                min="0"
                max="100"
                value={filters.minScore}
                onChange={(e) =>
                  handleScoreChange('min', parseInt(e.target.value))
                }
                className="flex-1"
                aria-label={`最小スコア: ${filters.minScore}`}
              />
              <input
                type="range"
                min="0"
                max="100"
                value={filters.maxScore}
                onChange={(e) =>
                  handleScoreChange('max', parseInt(e.target.value))
                }
                className="flex-1"
                aria-label={`最大スコア: ${filters.maxScore}`}
              />
            </div>
            <div className="flex justify-between text-xs text-gray-500 mt-1">
              <span>0</span>
              <span>50</span>
              <span>100</span>
            </div>
          </div>

          {/* ソース複数選択 */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              🔘 ソース選択
            </label>
            <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-5 gap-2">
              {AVAILABLE_SOURCES.map((source) => (
                <label
                  key={source.value}
                  className="flex items-center space-x-2 p-2 bg-gray-50 rounded-md hover:bg-gray-100 cursor-pointer"
                >
                  <input
                    type="checkbox"
                    checked={filters.sources.includes(source.value)}
                    onChange={() => handleSourceToggle(source.value)}
                    className="rounded text-blue-500 focus:ring-2 focus:ring-blue-500"
                  />
                  <span className="text-sm text-gray-700">{source.label}</span>
                </label>
              ))}
            </div>
          </div>

          {/* カテゴリフィルター */}
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-2">
              🏷️ カテゴリ
            </label>
            <select
              value={filters.category}
              onChange={handleCategoryChange}
              className="w-full px-4 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              aria-label="カテゴリフィルター"
            >
              {AVAILABLE_CATEGORIES.map((cat) => (
                <option key={cat.value} value={cat.value}>
                  {cat.label}
                </option>
              ))}
            </select>
          </div>

          {/* 日付範囲選択 */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                📅 開始日
              </label>
              <input
                type="date"
                value={filters.dateFrom}
                onChange={(e) => handleDateChange('from', e.target.value)}
                className="w-full px-4 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              />
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                📅 終了日
              </label>
              <input
                type="date"
                value={filters.dateTo}
                onChange={(e) => handleDateChange('to', e.target.value)}
                className="w-full px-4 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
              />
            </div>
          </div>

          {/* ソート設定 */}
          <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                ⬇️ ソート項目
              </label>
              <select
                value={filters.sortBy}
                onChange={handleSortChange}
                className="w-full px-4 py-2 border border-gray-300 rounded-md focus:ring-2 focus:ring-blue-500 focus:border-transparent"
                aria-label="ソート項目"
              >
                {SORT_OPTIONS.map((option) => (
                  <option key={option.value} value={option.value}>
                    {option.label}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <label className="block text-sm font-medium text-gray-700 mb-2">
                🔄 ソート順序
              </label>
              <button
                onClick={handleSortOrderToggle}
                className="w-full px-4 py-2 border border-gray-300 rounded-md bg-white hover:bg-gray-50 transition-colors"
              >
                {filters.sortOrder === 'asc' ? '昇順 ⬆️' : '降順 ⬇️'}
              </button>
            </div>
          </div>
        </div>
      )}

      {/* アクティブフィルター表示 */}
      <div className="mt-4 pt-4 border-t border-gray-200">
        <div className="flex flex-wrap gap-2">
          {filters.sources.length > 0 && (
            <span className="px-3 py-1 bg-blue-100 text-blue-800 text-sm rounded-full">
              ソース: {filters.sources.length}件
            </span>
          )}
          {(filters.minScore > 0 || filters.maxScore < 100) && (
            <span className="px-3 py-1 bg-green-100 text-green-800 text-sm rounded-full">
              スコア: {filters.minScore}-{filters.maxScore}
            </span>
          )}
          {filters.category && (
            <span className="px-3 py-1 bg-purple-100 text-purple-800 text-sm rounded-full">
              カテゴリ: {filters.category}
            </span>
          )}
          {filters.search && (
            <span className="px-3 py-1 bg-yellow-100 text-yellow-800 text-sm rounded-full">
              検索: {filters.search}
            </span>
          )}
          {(filters.dateFrom || filters.dateTo) && (
            <span className="px-3 py-1 bg-pink-100 text-pink-800 text-sm rounded-full">
              期間: {filters.dateFrom || '始まり'} 〜 {filters.dateTo || '今'}
            </span>
          )}
        </div>
      </div>
    </div>
  );
};
