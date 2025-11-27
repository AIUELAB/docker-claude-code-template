/**
 * FavoriteButton Component
 *
 * お気に入りボタンコンポーネント (Phase 8.1)
 */

import React from 'react';
import { Heart } from 'lucide-react';
import { useFavoriteButton } from '../../hooks/useFavorites';
import { FavoriteItemType } from '../../types/api';

interface FavoriteButtonProps {
  itemType: FavoriteItemType | string;
  itemId: string;
  size?: 'sm' | 'md' | 'lg';
  showCount?: boolean;
  className?: string;
  onToggle?: (isFavorited: boolean) => void;
}

/**
 * お気に入りボタンコンポーネント
 *
 * @param itemType - アイテムタイプ（discovery/tip/repository/extension）
 * @param itemId - アイテムID
 * @param size - ボタンサイズ（sm/md/lg）
 * @param showCount - お気に入り数を表示するか
 * @param className - 追加のCSSクラス
 * @param onToggle - トグル時のコールバック
 */
export default function FavoriteButton({
  itemType,
  itemId,
  size = 'md',
  showCount = false,
  className = '',
  onToggle,
}: FavoriteButtonProps) {
  const { isFavorited, isLoading, error, toggleFavorite } = useFavoriteButton(
    itemType,
    itemId
  );

  const handleClick = async (e: React.MouseEvent) => {
    e.preventDefault();
    e.stopPropagation();

    if (isLoading) return;

    await toggleFavorite();

    // コールバック実行
    if (onToggle) {
      onToggle(!isFavorited);
    }
  };

  // サイズに応じたスタイル
  const sizeClasses = {
    sm: 'p-1 text-sm',
    md: 'p-2',
    lg: 'p-3 text-lg',
  };

  const iconSize = {
    sm: 16,
    md: 20,
    lg: 24,
  };

  return (
    <button
      onClick={handleClick}
      disabled={isLoading}
      className={`
        inline-flex items-center gap-1 rounded-full
        transition-all duration-200
        ${sizeClasses[size]}
        ${
          isFavorited
            ? 'bg-red-100 text-red-600 hover:bg-red-200 dark:bg-red-900/30 dark:text-red-400 dark:hover:bg-red-900/50'
            : 'bg-gray-100 text-gray-600 hover:bg-gray-200 dark:bg-gray-800 dark:text-gray-400 dark:hover:bg-gray-700'
        }
        ${isLoading ? 'opacity-50 cursor-not-allowed' : 'cursor-pointer'}
        focus:outline-none focus:ring-2 focus:ring-offset-2 focus:ring-red-500
        disabled:opacity-50 disabled:cursor-not-allowed
        ${className}
      `}
      aria-label={isFavorited ? 'お気に入りから削除' : 'お気に入りに追加'}
      aria-pressed={isFavorited}
      title={error || (isFavorited ? 'お気に入りから削除' : 'お気に入りに追加')}
    >
      <Heart
        size={iconSize[size]}
        className={`
          transition-all duration-200
          ${isFavorited ? 'fill-current' : 'fill-none'}
          ${isLoading ? 'animate-pulse' : ''}
        `}
      />

      {showCount && (
        <span className="text-xs font-medium">
          {/* TODO: Phase 8.2でお気に入り数を表示 */}
        </span>
      )}
    </button>
  );
}

/**
 * FavoriteButton Usage Example
 *
 * <FavoriteButton
 *   itemType={FavoriteItemType.DISCOVERY}
 *   itemId="abc123"
 *   size="md"
 *   onToggle={(isFavorited) => console.log('Favorited:', isFavorited)}
 * />
 */
