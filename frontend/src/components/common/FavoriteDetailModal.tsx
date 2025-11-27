/**
 * FavoriteDetailModal Component
 *
 * お気に入り詳細モーダル (Phase 8.2)
 */

import React, { useState, useEffect } from 'react';
import { X, Save, ExternalLink, Calendar, Hash } from 'lucide-react';
import { FavoriteResponse, FavoriteItemType } from '../../types/api';
import { useUpdateFavorite } from '../../hooks/useFavorites';
import TagInput from './TagInput';

interface FavoriteDetailModalProps {
  favorite: FavoriteResponse;
  isOpen: boolean;
  onClose: () => void;
  onUpdate?: (updatedFavorite: FavoriteResponse) => void;
  allTags?: string[];
}

/**
 * お気に入り詳細モーダルコンポーネント
 *
 * @param favorite - お気に入りアイテム
 * @param isOpen - モーダルの表示状態
 * @param onClose - 閉じるコールバック
 * @param onUpdate - 更新後のコールバック
 * @param allTags - 全タグ候補（オートコンプリート用）
 */
export default function FavoriteDetailModal({
  favorite,
  isOpen,
  onClose,
  onUpdate,
  allTags = [],
}: FavoriteDetailModalProps) {
  const [note, setNote] = useState(favorite.note || '');
  const [tags, setTags] = useState<string[]>(
    favorite.tags ? favorite.tags.split(',').map((t) => t.trim()) : []
  );
  const [hasChanges, setHasChanges] = useState(false);

  const { updateFavorite, isUpdating, error } = useUpdateFavorite(favorite.id);

  // favorite変更時に状態をリセット
  useEffect(() => {
    setNote(favorite.note || '');
    setTags(favorite.tags ? favorite.tags.split(',').map((t) => t.trim()) : []);
    setHasChanges(false);
  }, [favorite]);

  // 変更検出
  useEffect(() => {
    const originalNote = favorite.note || '';
    const originalTags = favorite.tags ? favorite.tags.split(',').map((t) => t.trim()) : [];

    const noteChanged = note !== originalNote;
    const tagsChanged = JSON.stringify(tags.sort()) !== JSON.stringify(originalTags.sort());

    setHasChanges(noteChanged || tagsChanged);
  }, [note, tags, favorite]);

  // 保存処理
  const handleSave = async () => {
    try {
      const updatedFavorite = await updateFavorite({
        note: note || null,
        tags: tags.length > 0 ? tags.join(', ') : null,
      });

      if (onUpdate && updatedFavorite) {
        onUpdate(updatedFavorite);
      }

      setHasChanges(false);
    } catch (err) {
      console.error('Failed to update favorite:', err);
    }
  };

  // ESCキーで閉じる
  useEffect(() => {
    const handleEsc = (e: KeyboardEvent) => {
      if (e.key === 'Escape' && isOpen) {
        onClose();
      }
    };

    document.addEventListener('keydown', handleEsc);
    return () => document.removeEventListener('keydown', handleEsc);
  }, [isOpen, onClose]);

  if (!isOpen) return null;

  // アイテムタイプのラベル
  const getTypeLabel = (type: string): string => {
    const labels: Record<string, string> = {
      [FavoriteItemType.DISCOVERY]: '発見',
      [FavoriteItemType.TIP]: 'Tips',
      [FavoriteItemType.REPOSITORY]: 'リポジトリ',
      [FavoriteItemType.EXTENSION]: '拡張機能',
    };
    return labels[type] || type;
  };

  return (
    <>
      {/* オーバーレイ */}
      <div
        className="fixed inset-0 bg-black bg-opacity-50 z-40 transition-opacity"
        onClick={onClose}
        aria-hidden="true"
      />

      {/* モーダル */}
      <div
        className="fixed inset-0 z-50 flex items-center justify-center p-4"
        role="dialog"
        aria-modal="true"
        aria-labelledby="favorite-detail-title"
      >
        <div className="bg-white dark:bg-gray-800 rounded-lg shadow-2xl w-full max-w-2xl max-h-[90vh] overflow-hidden flex flex-col">
          {/* ヘッダー */}
          <div className="flex items-center justify-between p-6 border-b border-gray-200 dark:border-gray-700">
            <div className="flex items-center gap-3">
              <span className="inline-flex items-center px-3 py-1 rounded-full text-sm font-medium bg-blue-100 dark:bg-blue-900/30 text-blue-800 dark:text-blue-300">
                {getTypeLabel(favorite.item_type)}
              </span>
              <h2
                id="favorite-detail-title"
                className="text-xl font-bold text-gray-900 dark:text-white"
              >
                お気に入り詳細
              </h2>
            </div>

            <button
              onClick={onClose}
              className="p-2 rounded-full hover:bg-gray-100 dark:hover:bg-gray-700 transition-colors focus:outline-none focus:ring-2 focus:ring-blue-500"
              aria-label="閉じる"
            >
              <X size={20} />
            </button>
          </div>

          {/* コンテンツ */}
          <div className="flex-1 overflow-y-auto p-6 space-y-6">
            {/* 基本情報 */}
            <div className="space-y-3">
              <div className="flex items-center gap-2 text-sm text-gray-600 dark:text-gray-400">
                <Calendar size={16} />
                <span>
                  追加日: {new Date(favorite.created_at).toLocaleDateString('ja-JP', {
                    year: 'numeric',
                    month: 'long',
                    day: 'numeric',
                  })}
                </span>
              </div>

              <div className="flex items-center gap-2 text-sm text-gray-600 dark:text-gray-400">
                <Hash size={16} />
                <span className="font-mono bg-gray-100 dark:bg-gray-700 px-2 py-1 rounded">
                  {favorite.item_id}
                </span>
              </div>

              {/* 元のアイテムへのリンク */}
              <a
                href={`/${favorite.item_type}s/${favorite.item_id}`}
                className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-blue-50 dark:bg-blue-900/20 text-blue-600 dark:text-blue-400 hover:bg-blue-100 dark:hover:bg-blue-900/30 transition-colors"
                target="_blank"
                rel="noopener noreferrer"
              >
                <ExternalLink size={16} />
                元のアイテムを表示
              </a>
            </div>

            {/* メモエリア */}
            <div className="space-y-2">
              <label
                htmlFor="favorite-note"
                className="block text-sm font-medium text-gray-700 dark:text-gray-300"
              >
                メモ
              </label>
              <textarea
                id="favorite-note"
                value={note}
                onChange={(e) => setNote(e.target.value)}
                placeholder="このお気に入りについてのメモを入力..."
                rows={6}
                className="w-full px-4 py-3 rounded-lg border border-gray-300 dark:border-gray-600 bg-white dark:bg-gray-900 text-gray-900 dark:text-white placeholder-gray-500 dark:placeholder-gray-400 focus:outline-none focus:ring-2 focus:ring-blue-500 resize-none"
              />
              <p className="text-xs text-gray-500 dark:text-gray-400">
                {note.length} / 1000文字
              </p>
            </div>

            {/* タグエリア */}
            <div className="space-y-2">
              <label className="block text-sm font-medium text-gray-700 dark:text-gray-300">
                タグ
              </label>
              <TagInput
                tags={tags}
                onTagsChange={setTags}
                suggestions={allTags}
                maxTags={10}
              />
            </div>

            {/* エラー表示 */}
            {error && (
              <div className="p-4 rounded-lg bg-red-50 dark:bg-red-900/20 border border-red-200 dark:border-red-800">
                <p className="text-sm text-red-800 dark:text-red-200">
                  エラー: {error}
                </p>
              </div>
            )}
          </div>

          {/* フッター */}
          <div className="flex items-center justify-between p-6 border-t border-gray-200 dark:border-gray-700 bg-gray-50 dark:bg-gray-900">
            <div className="text-sm text-gray-500 dark:text-gray-400">
              {hasChanges && (
                <span className="text-orange-600 dark:text-orange-400">
                  未保存の変更があります
                </span>
              )}
            </div>

            <div className="flex gap-3">
              <button
                onClick={onClose}
                className="px-4 py-2 rounded-lg border border-gray-300 dark:border-gray-600 text-gray-700 dark:text-gray-300 hover:bg-gray-100 dark:hover:bg-gray-700 transition-colors focus:outline-none focus:ring-2 focus:ring-blue-500"
              >
                キャンセル
              </button>

              <button
                onClick={handleSave}
                disabled={!hasChanges || isUpdating}
                className="inline-flex items-center gap-2 px-4 py-2 rounded-lg bg-blue-600 text-white hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors focus:outline-none focus:ring-2 focus:ring-blue-500"
              >
                <Save size={16} />
                {isUpdating ? '保存中...' : '保存'}
              </button>
            </div>
          </div>
        </div>
      </div>
    </>
  );
}

/**
 * FavoriteDetailModal Usage Example
 *
 * const [isModalOpen, setIsModalOpen] = useState(false);
 * const [selectedFavorite, setSelectedFavorite] = useState<FavoriteResponse | null>(null);
 *
 * <FavoriteDetailModal
 *   favorite={selectedFavorite!}
 *   isOpen={isModalOpen}
 *   onClose={() => setIsModalOpen(false)}
 *   onUpdate={(updated) => {
 *     // お気に入りリストを更新
 *     refetch();
 *     setIsModalOpen(false);
 *   }}
 *   allTags={['React', 'TypeScript', 'Next.js']}
 * />
 */
