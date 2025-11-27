/**
 * TagCloud Component
 *
 * タグクラウド表示コンポーネント (Phase 8.3)
 * 使用頻度に応じたサイズ・色で タグを表示し、クリックでフィルタリング
 */

import React from 'react';
import { X } from 'lucide-react';

export interface TagWithCount {
  name: string;
  count: number;
}

export interface TagCloudProps {
  /** タグとその使用回数の配列 */
  tags: TagWithCount[];
  /** 選択中のタグ名の配列 */
  selectedTags: string[];
  /** タグがクリックされたときのコールバック */
  onTagClick: (tagName: string) => void;
  /** フィルタモード */
  filterMode: 'AND' | 'OR';
  /** フィルタモード変更のコールバック */
  onFilterModeChange: (mode: 'AND' | 'OR') => void;
  /** すべてのフィルタをクリア */
  onClearFilters: () => void;
}

/**
 * タグの使用回数に基づいてサイズクラスを決定
 */
function getTagSizeClass(count: number, maxCount: number): string {
  const ratio = count / maxCount;

  if (ratio >= 0.8) return 'text-xl';      // 80%以上: 最大
  if (ratio >= 0.6) return 'text-lg';      // 60-79%: 大
  if (ratio >= 0.4) return 'text-base';    // 40-59%: 中
  if (ratio >= 0.2) return 'text-sm';      // 20-39%: 小
  return 'text-xs';                         // 0-19%: 最小
}

/**
 * タグの使用回数に基づいて色クラスを決定
 */
function getTagColorClass(count: number, maxCount: number, isSelected: boolean): string {
  if (isSelected) {
    return 'bg-blue-500 text-white border-blue-600 hover:bg-blue-600';
  }

  const ratio = count / maxCount;

  if (ratio >= 0.8) {
    return 'bg-blue-100 dark:bg-blue-900/30 text-blue-800 dark:text-blue-300 border-blue-200 dark:border-blue-800 hover:bg-blue-200 dark:hover:bg-blue-800/40';
  }
  if (ratio >= 0.6) {
    return 'bg-indigo-100 dark:bg-indigo-900/30 text-indigo-800 dark:text-indigo-300 border-indigo-200 dark:border-indigo-800 hover:bg-indigo-200 dark:hover:bg-indigo-800/40';
  }
  if (ratio >= 0.4) {
    return 'bg-purple-100 dark:bg-purple-900/30 text-purple-800 dark:text-purple-300 border-purple-200 dark:border-purple-800 hover:bg-purple-200 dark:hover:bg-purple-800/40';
  }
  if (ratio >= 0.2) {
    return 'bg-pink-100 dark:bg-pink-900/30 text-pink-800 dark:text-pink-300 border-pink-200 dark:border-pink-800 hover:bg-pink-200 dark:hover:bg-pink-800/40';
  }
  return 'bg-gray-100 dark:bg-gray-800 text-gray-700 dark:text-gray-300 border-gray-200 dark:border-gray-700 hover:bg-gray-200 dark:hover:bg-gray-700';
}

export default function TagCloud({
  tags,
  selectedTags,
  onTagClick,
  filterMode,
  onFilterModeChange,
  onClearFilters,
}: TagCloudProps) {
  if (tags.length === 0) {
    return null;
  }

  const maxCount = Math.max(...tags.map((t) => t.count));
  const hasSelectedTags = selectedTags.length > 0;

  return (
    <div className="bg-white dark:bg-gray-800 rounded-lg border border-gray-200 dark:border-gray-700 p-4">
      {/* ヘッダー */}
      <div className="flex items-center justify-between mb-3">
        <h3 className="text-sm font-semibold text-gray-700 dark:text-gray-300">
          タグでフィルタリング
        </h3>

        <div className="flex items-center gap-2">
          {/* AND/ORモード切り替え */}
          {hasSelectedTags && (
            <div className="flex items-center gap-1 bg-gray-100 dark:bg-gray-700 rounded-lg p-1">
              <button
                onClick={() => onFilterModeChange('OR')}
                className={`px-2 py-1 text-xs font-medium rounded transition-colors ${
                  filterMode === 'OR'
                    ? 'bg-blue-500 text-white'
                    : 'text-gray-600 dark:text-gray-400 hover:text-gray-900 dark:hover:text-gray-100'
                }`}
                title="いずれかのタグを含む"
              >
                OR
              </button>
              <button
                onClick={() => onFilterModeChange('AND')}
                className={`px-2 py-1 text-xs font-medium rounded transition-colors ${
                  filterMode === 'AND'
                    ? 'bg-blue-500 text-white'
                    : 'text-gray-600 dark:text-gray-400 hover:text-gray-900 dark:hover:text-gray-100'
                }`}
                title="すべてのタグを含む"
              >
                AND
              </button>
            </div>
          )}

          {/* クリアボタン */}
          {hasSelectedTags && (
            <button
              onClick={onClearFilters}
              className="flex items-center gap-1 px-2 py-1 text-xs font-medium text-red-600 dark:text-red-400 hover:bg-red-50 dark:hover:bg-red-900/20 rounded transition-colors"
              title="フィルタをクリア"
            >
              <X size={14} />
              クリア
            </button>
          )}
        </div>
      </div>

      {/* 選択中のタグ表示 */}
      {hasSelectedTags && (
        <div className="mb-3 p-2 bg-blue-50 dark:bg-blue-900/20 rounded border border-blue-200 dark:border-blue-800">
          <p className="text-xs text-blue-800 dark:text-blue-300">
            <span className="font-semibold">
              {filterMode === 'AND' ? 'すべてのタグを含む' : 'いずれかのタグを含む'}:
            </span>{' '}
            {selectedTags.join(', ')}
          </p>
        </div>
      )}

      {/* タグクラウド */}
      <div className="flex flex-wrap gap-2">
        {tags.map((tag) => {
          const isSelected = selectedTags.includes(tag.name);
          const sizeClass = getTagSizeClass(tag.count, maxCount);
          const colorClass = getTagColorClass(tag.count, maxCount, isSelected);

          return (
            <button
              key={tag.name}
              onClick={() => onTagClick(tag.name)}
              className={`
                inline-flex items-center gap-1.5 px-3 py-1.5 rounded-full border
                font-medium transition-all duration-200
                ${sizeClass} ${colorClass}
                ${isSelected ? 'ring-2 ring-blue-300 dark:ring-blue-700' : ''}
                hover:scale-105 active:scale-95
              `}
              title={`${tag.name} (${tag.count}件)`}
            >
              <span>{tag.name}</span>
              <span
                className={`
                  text-xs px-1.5 py-0.5 rounded-full
                  ${
                    isSelected
                      ? 'bg-blue-600 text-white'
                      : 'bg-white/50 dark:bg-black/20'
                  }
                `}
              >
                {tag.count}
              </span>
            </button>
          );
        })}
      </div>

      {/* ヘルプテキスト */}
      <div className="mt-3 pt-3 border-t border-gray-200 dark:border-gray-700">
        <p className="text-xs text-gray-500 dark:text-gray-400">
          💡 タグをクリックしてお気に入りを絞り込めます。複数選択可能です。
        </p>
      </div>
    </div>
  );
}
