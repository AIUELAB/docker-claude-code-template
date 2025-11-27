/**
 * TagInput Component
 *
 * タグ入力・管理コンポーネント (Phase 8.2)
 */

import React, { useState, KeyboardEvent, ChangeEvent } from 'react';
import { X, Plus } from 'lucide-react';

interface TagInputProps {
  tags: string[];
  onTagsChange: (tags: string[]) => void;
  suggestions?: string[];
  placeholder?: string;
  maxTags?: number;
  className?: string;
}

/**
 * タグ入力コンポーネント
 *
 * @param tags - 現在のタグ配列
 * @param onTagsChange - タグ変更時のコールバック
 * @param suggestions - オートコンプリート候補
 * @param placeholder - プレースホルダーテキスト
 * @param maxTags - 最大タグ数
 * @param className - 追加のCSSクラス
 */
export default function TagInput({
  tags,
  onTagsChange,
  suggestions = [],
  placeholder = 'タグを入力してEnterキー',
  maxTags = 10,
  className = '',
}: TagInputProps) {
  const [inputValue, setInputValue] = useState('');
  const [showSuggestions, setShowSuggestions] = useState(false);

  // 候補をフィルタリング
  const filteredSuggestions = suggestions.filter(
    (suggestion) =>
      suggestion.toLowerCase().includes(inputValue.toLowerCase()) &&
      !tags.includes(suggestion)
  );

  // タグを追加
  const addTag = (tag: string) => {
    const trimmedTag = tag.trim();

    // バリデーション
    if (!trimmedTag) return;
    if (tags.includes(trimmedTag)) return;
    if (tags.length >= maxTags) return;

    onTagsChange([...tags, trimmedTag]);
    setInputValue('');
    setShowSuggestions(false);
  };

  // タグを削除
  const removeTag = (indexToRemove: number) => {
    onTagsChange(tags.filter((_, index) => index !== indexToRemove));
  };

  // Enterキーでタグ追加
  const handleKeyDown = (e: KeyboardEvent<HTMLInputElement>) => {
    if (e.key === 'Enter') {
      e.preventDefault();
      addTag(inputValue);
    } else if (e.key === 'Backspace' && !inputValue && tags.length > 0) {
      // 入力が空の場合、Backspaceで最後のタグを削除
      removeTag(tags.length - 1);
    }
  };

  // 入力変更
  const handleInputChange = (e: ChangeEvent<HTMLInputElement>) => {
    setInputValue(e.target.value);
    setShowSuggestions(e.target.value.length > 0);
  };

  // 候補をクリック
  const handleSuggestionClick = (suggestion: string) => {
    addTag(suggestion);
  };

  return (
    <div className={`relative ${className}`}>
      {/* タグ表示エリア */}
      <div className="flex flex-wrap gap-2 mb-2">
        {tags.map((tag, index) => (
          <span
            key={index}
            className="inline-flex items-center gap-1 px-3 py-1 rounded-full text-sm font-medium bg-blue-100 dark:bg-blue-900/30 text-blue-800 dark:text-blue-300 transition-colors hover:bg-blue-200 dark:hover:bg-blue-900/50"
          >
            {tag}
            <button
              type="button"
              onClick={() => removeTag(index)}
              className="inline-flex items-center justify-center w-4 h-4 rounded-full hover:bg-blue-300 dark:hover:bg-blue-800 transition-colors focus:outline-none focus:ring-1 focus:ring-blue-500"
              aria-label={`${tag}を削除`}
            >
              <X size={12} />
            </button>
          </span>
        ))}

        {/* タグ追加ボタン（最大数に達していない場合のみ） */}
        {tags.length < maxTags && (
          <span className="inline-flex items-center gap-1 px-3 py-1 rounded-full text-sm font-medium bg-gray-100 dark:bg-gray-800 text-gray-600 dark:text-gray-400">
            <Plus size={14} />
            {tags.length}/{maxTags}
          </span>
        )}
      </div>

      {/* 入力フィールド */}
      <div className="relative">
        <input
          type="text"
          value={inputValue}
          onChange={handleInputChange}
          onKeyDown={handleKeyDown}
          onFocus={() => setShowSuggestions(inputValue.length > 0)}
          onBlur={() => setTimeout(() => setShowSuggestions(false), 200)}
          placeholder={tags.length >= maxTags ? '最大タグ数に達しました' : placeholder}
          disabled={tags.length >= maxTags}
          className="w-full px-4 py-2 rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-800 text-gray-900 dark:text-white placeholder-gray-500 dark:placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-blue-500 disabled:opacity-50 disabled:cursor-not-allowed"
          aria-label="タグ入力"
        />

        {/* オートコンプリート候補 */}
        {showSuggestions && filteredSuggestions.length > 0 && (
          <div className="absolute z-10 w-full mt-1 bg-white dark:bg-gray-800 border border-gray-300 dark:border-gray-600 rounded-lg shadow-lg max-h-48 overflow-y-auto">
            {filteredSuggestions.map((suggestion, index) => (
              <button
                key={index}
                type="button"
                onClick={() => handleSuggestionClick(suggestion)}
                className="w-full px-4 py-2 text-left hover:bg-gray-100 dark:hover:bg-gray-700 text-gray-900 dark:text-white transition-colors first:rounded-t-lg last:rounded-b-lg"
              >
                {suggestion}
              </button>
            ))}
          </div>
        )}
      </div>

      {/* ヘルプテキスト */}
      <p className="mt-1 text-xs text-gray-500 dark:text-gray-400">
        Enterキーで追加、カンマ区切りで複数入力可能
      </p>
    </div>
  );
}

/**
 * TagInput Usage Example
 *
 * const [tags, setTags] = useState<string[]>(['React', 'TypeScript']);
 *
 * <TagInput
 *   tags={tags}
 *   onTagsChange={setTags}
 *   suggestions={['React', 'TypeScript', 'Next.js', 'Tailwind']}
 *   maxTags={5}
 * />
 */
