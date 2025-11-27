/**
 * Favorites Page
 *
 * お気に入り一覧ページ (Phase 8.1 + 8.2 + 8.3)
 */

import React, { useState, useMemo } from 'react';
import { useSearchParams } from 'react-router-dom';
import { Heart, Trash2, ExternalLink, Tag } from 'lucide-react';
import { useFavoritesList } from '../hooks/useFavorites';
import { FavoriteItemType, FavoriteResponse } from '../types/api';
import FavoriteButton from '../components/common/FavoriteButton';
import FavoriteDetailModal from '../components/common/FavoriteDetailModal';
import TagCloud, { TagWithCount } from '../components/common/TagCloud';

export default function Favorites() {
  const [searchParams, setSearchParams] = useSearchParams();
  const [selectedType, setSelectedType] = useState<FavoriteItemType | 'all'>('all');
  const [selectedFavorite, setSelectedFavorite] = useState<FavoriteResponse | null>(null);
  const [isModalOpen, setIsModalOpen] = useState(false);

  const { favorites, total, isLoading, error, refetch } = useFavoritesList(
    selectedType === 'all' ? undefined : selectedType
  );

  // URL paramsからフィルタ状態を取得
  const selectedTags = useMemo(() => {
    const tagsParam = searchParams.get('tags');
    return tagsParam ? tagsParam.split(',').filter(Boolean) : [];
  }, [searchParams]);

  const filterMode = useMemo(() => {
    const mode = searchParams.get('mode');
    return (mode === 'AND' || mode === 'OR') ? mode : 'OR';
  }, [searchParams]);

  // すべてのユニークなタグを収集（オートコンプリート用）
  const allTags = useMemo(() => {
    const tagSet = new Set<string>();
    favorites.forEach((fav) => {
      if (fav.tags) {
        fav.tags.split(',').forEach((tag) => {
          tagSet.add(tag.trim());
        });
      }
    });
    return Array.from(tagSet);
  }, [favorites]);

  // タグの使用頻度を計算（タグクラウド用）
  const tagCounts = useMemo<TagWithCount[]>(() => {
    const counts = new Map<string, number>();
    favorites.forEach((fav) => {
      if (fav.tags) {
        fav.tags.split(',').forEach((tag) => {
          const trimmed = tag.trim();
          counts.set(trimmed, (counts.get(trimmed) || 0) + 1);
        });
      }
    });

    // 配列に変換してカウント降順でソート
    return Array.from(counts.entries())
      .map(([name, count]) => ({ name, count }))
      .sort((a, b) => b.count - a.count);
  }, [favorites]);

  // タグフィルタリングを適用
  const filteredFavorites = useMemo(() => {
    if (selectedTags.length === 0) {
      return favorites;
    }

    return favorites.filter((fav) => {
      if (!fav.tags) return false;

      const favTags = fav.tags.split(',').map((t) => t.trim());

      if (filterMode === 'AND') {
        // すべてのタグを含む
        return selectedTags.every((tag) => favTags.includes(tag));
      } else {
        // いずれかのタグを含む
        return selectedTags.some((tag) => favTags.includes(tag));
      }
    });
  }, [favorites, selectedTags, filterMode]);

  // 詳細モーダルを開く
  const handleOpenDetail = (favorite: FavoriteResponse) => {
    setSelectedFavorite(favorite);
    setIsModalOpen(true);
  };

  // モーダルを閉じる
  const handleCloseModal = () => {
    setIsModalOpen(false);
    setSelectedFavorite(null);
  };

  // お気に入り更新後の処理
  const handleUpdate = () => {
    refetch();
    setIsModalOpen(false);
  };

  // タグクリックハンドラ
  const handleTagClick = (tagName: string) => {
    const newParams = new URLSearchParams(searchParams);
    const currentTags = selectedTags;

    if (currentTags.includes(tagName)) {
      // タグを削除
      const updatedTags = currentTags.filter((t) => t !== tagName);
      if (updatedTags.length === 0) {
        newParams.delete('tags');
        newParams.delete('mode');
      } else {
        newParams.set('tags', updatedTags.join(','));
      }
    } else {
      // タグを追加
      const updatedTags = [...currentTags, tagName];
      newParams.set('tags', updatedTags.join(','));
    }

    setSearchParams(newParams);
  };

  // フィルタモード変更ハンドラ
  const handleFilterModeChange = (mode: 'AND' | 'OR') => {
    const newParams = new URLSearchParams(searchParams);
    newParams.set('mode', mode);
    setSearchParams(newParams);
  };

  // フィルタクリアハンドラ
  const handleClearFilters = () => {
    const newParams = new URLSearchParams(searchParams);
    newParams.delete('tags');
    newParams.delete('mode');
    setSearchParams(newParams);
  };

  if (error) {
    return (
      <div className="container mx-auto px-4 py-8">
        <div className="bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800 rounded-lg p-4">
          <p className="text-red-800 dark:text-red-200">
            エラーが発生しました: {error}
          </p>
        </div>
      </div>
    );
  }

  return (
    <div className="container mx-auto px-4 py-8">
      {/* ヘッダー */}
      <div className="mb-8">
        <h1 className="text-3xl font-bold text-gray-900 dark:text-white flex items-center gap-2">
          <Heart className="text-red-500" size={32} />
          お気に入り
        </h1>
        <p className="mt-2 text-gray-600 dark:text-gray-400">
          保存した技術情報やTipsをまとめて管理できます
        </p>
      </div>

      {/* タイプフィルター */}
      <div className="mb-6 flex gap-2 flex-wrap">
        <button
          onClick={() => setSelectedType('all')}
          className={`px-4 py-2 rounded-lg font-medium transition-colors ${
            selectedType === 'all'
              ? 'bg-blue-500 text-white'
              : 'bg-gray-100 dark:bg-gray-800 text-gray-700 dark:text-gray-300 hover:bg-gray-200 dark:hover:bg-gray-700'
          }`}
        >
          すべて ({total})
        </button>

        {Object.values(FavoriteItemType).map((type) => (
          <button
            key={type}
            onClick={() => setSelectedType(type)}
            className={`px-4 py-2 rounded-lg font-medium transition-colors ${
              selectedType === type
                ? 'bg-blue-500 text-white'
                : 'bg-gray-100 dark:bg-gray-800 text-gray-700 dark:text-gray-300 hover:bg-gray-200 dark:hover:bg-gray-700'
            }`}
          >
            {getTypeLabel(type)}
          </button>
        ))}
      </div>

      {/* タグフィルタリング (Phase 8.3) */}
      {tagCounts.length > 0 && (
        <div className="mb-6">
          <TagCloud
            tags={tagCounts}
            selectedTags={selectedTags}
            onTagClick={handleTagClick}
            filterMode={filterMode}
            onFilterModeChange={handleFilterModeChange}
            onClearFilters={handleClearFilters}
          />
        </div>
      )}

      {/* フィルタリング結果の表示 */}
      {selectedTags.length > 0 && (
        <div className="mb-4 text-sm text-gray-600 dark:text-gray-400">
          {filteredFavorites.length}件のお気に入りが見つかりました
          {filteredFavorites.length < favorites.length && (
            <span className="ml-2 text-gray-500">
              (全{favorites.length}件中)
            </span>
          )}
        </div>
      )}

      {/* お気に入りリスト */}
      {isLoading ? (
        <div className="flex justify-center items-center py-12">
          <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-500" />
        </div>
      ) : filteredFavorites.length === 0 ? (
        <div className="bg-gray-50 dark:bg-gray-800 rounded-lg p-12 text-center">
          <Heart size={48} className="mx-auto mb-4 text-gray-400" />
          <p className="text-gray-600 dark:text-gray-400 text-lg">
            {selectedTags.length > 0
              ? 'フィルタ条件に一致するお気に入りがありません'
              : selectedType === 'all'
              ? 'まだお気に入りがありません'
              : `${getTypeLabel(selectedType)}のお気に入りがありません`}
          </p>
          <p className="text-gray-500 dark:text-gray-500 mt-2">
            {selectedTags.length > 0
              ? 'タグの選択を変更するか、フィルタをクリアしてください'
              : '各ページでハートボタンをクリックしてお気に入りに追加できます'}
          </p>
        </div>
      ) : (
        <div className="grid gap-4">
          {filteredFavorites.map((favorite) => (
            <FavoriteCard
              key={favorite.id}
              favorite={favorite}
              onDelete={refetch}
              onOpenDetail={handleOpenDetail}
            />
          ))}
        </div>
      )}

      {/* 詳細モーダル */}
      {selectedFavorite && (
        <FavoriteDetailModal
          favorite={selectedFavorite}
          isOpen={isModalOpen}
          onClose={handleCloseModal}
          onUpdate={handleUpdate}
          allTags={allTags}
        />
      )}
    </div>
  );
}

/**
 * お気に入りカードコンポーネント
 */
function FavoriteCard({
  favorite,
  onDelete,
  onOpenDetail,
}: {
  favorite: FavoriteResponse;
  onDelete: () => void;
  onOpenDetail: (favorite: FavoriteResponse) => void;
}) {
  return (
    <div className="bg-white dark:bg-gray-800 rounded-lg border border-gray-200 dark:border-gray-700 p-4 hover:shadow-md transition-shadow">
      <div className="flex items-start justify-between gap-4">
        {/* 左側: アイテム情報 */}
        <div className="flex-1">
          <div className="flex items-center gap-2 mb-2">
            <span className="inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium bg-blue-100 dark:bg-blue-900/30 text-blue-800 dark:text-blue-300">
              {getTypeLabel(favorite.item_type)}
            </span>
            <span className="text-sm text-gray-500 dark:text-gray-400">
              {new Date(favorite.created_at).toLocaleDateString('ja-JP')}
            </span>
          </div>

          <div className="text-sm text-gray-700 dark:text-gray-300 mb-2">
            <span className="font-mono text-xs bg-gray-100 dark:bg-gray-700 px-2 py-1 rounded">
              ID: {favorite.item_id}
            </span>
          </div>

          {/* メモ（省略表示） */}
          {favorite.note && (
            <p className="text-gray-600 dark:text-gray-400 mb-2 line-clamp-2">
              {favorite.note}
            </p>
          )}

          {/* タグ */}
          {favorite.tags && (
            <div className="flex items-center gap-2 flex-wrap">
              <Tag size={14} className="text-gray-400" />
              {favorite.tags.split(',').slice(0, 3).map((tag, index) => (
                <span
                  key={index}
                  className="inline-flex items-center px-2 py-1 rounded text-xs bg-gray-100 dark:bg-gray-700 text-gray-600 dark:text-gray-300"
                >
                  {tag.trim()}
                </span>
              ))}
              {favorite.tags.split(',').length > 3 && (
                <span className="text-xs text-gray-500 dark:text-gray-400">
                  +{favorite.tags.split(',').length - 3}
                </span>
              )}
            </div>
          )}
        </div>

        {/* 右側: アクション */}
        <div className="flex flex-col gap-2">
          <FavoriteButton
            itemType={favorite.item_type}
            itemId={favorite.item_id}
            size="sm"
            onToggle={(isFavorited) => {
              if (!isFavorited) {
                onDelete();
              }
            }}
          />

          <button
            onClick={() => onOpenDetail(favorite)}
            className="p-2 rounded-full bg-gray-100 dark:bg-gray-700 text-gray-600 dark:text-gray-400 hover:bg-gray-200 dark:hover:bg-gray-600 transition-colors"
            aria-label="詳細を見る"
            title="詳細を見る"
          >
            <ExternalLink size={16} />
          </button>
        </div>
      </div>
    </div>
  );
}

/**
 * アイテムタイプのラベルを取得
 */
function getTypeLabel(type: string): string {
  const labels: Record<string, string> = {
    [FavoriteItemType.DISCOVERY]: '発見',
    [FavoriteItemType.TIP]: 'Tips',
    [FavoriteItemType.REPOSITORY]: 'リポジトリ',
    [FavoriteItemType.EXTENSION]: '拡張機能',
  };
  return labels[type] || type;
}
