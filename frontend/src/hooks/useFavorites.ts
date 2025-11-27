/**
 * useFavorites Hook
 *
 * お気に入り機能のための React Hook (Phase 8.1)
 */

import { useState, useEffect, useCallback } from 'react';
import {
  FavoriteResponse,
  FavoriteItemType,
  CreateFavoriteRequest,
  UpdateFavoriteRequest,
  FavoriteStatusResponse,
  PaginatedFavoriteResponse,
} from '../types/api';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8100';

/**
 * ユーザーIDをlocalStorageから取得（なければ生成）
 */
function getUserId(): string {
  const STORAGE_KEY = 'tech_dashboard_user_id';
  let userId = localStorage.getItem(STORAGE_KEY);

  if (!userId) {
    // ランダムなユーザーIDを生成（Phase 8 MVP版）
    userId = `user_${Date.now()}_${Math.random().toString(36).substring(7)}`;
    localStorage.setItem(STORAGE_KEY, userId);
  }

  return userId;
}

/**
 * お気に入りボタン用フック
 */
export function useFavoriteButton(itemType: FavoriteItemType | string, itemId: string) {
  const [isFavorited, setIsFavorited] = useState(false);
  const [favoriteId, setFavoriteId] = useState<string | null>(null);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const userId = getUserId();

  // お気に入り状態をチェック
  const checkStatus = useCallback(async () => {
    try {
      const response = await fetch(
        `${API_BASE_URL}/api/favorites/check/${userId}/${itemType}/${itemId}`
      );

      if (!response.ok) {
        throw new Error('Failed to check favorite status');
      }

      const data: FavoriteStatusResponse = await response.json();
      setIsFavorited(data.is_favorited);
      setFavoriteId(data.favorite_id);
    } catch (err) {
      console.error('Error checking favorite status:', err);
      setError(err instanceof Error ? err.message : 'Unknown error');
    }
  }, [userId, itemType, itemId]);

  // 初回ロード時に状態をチェック
  useEffect(() => {
    checkStatus();
  }, [checkStatus]);

  // お気に入りをトグル
  const toggleFavorite = useCallback(async () => {
    setIsLoading(true);
    setError(null);

    try {
      if (isFavorited && favoriteId) {
        // 削除
        const response = await fetch(
          `${API_BASE_URL}/api/favorites/${favoriteId}`,
          { method: 'DELETE' }
        );

        if (!response.ok) {
          throw new Error('Failed to remove favorite');
        }

        setIsFavorited(false);
        setFavoriteId(null);
      } else {
        // 追加
        const request: CreateFavoriteRequest = {
          user_id: userId,
          item_type: itemType,
          item_id: itemId,
        };

        const response = await fetch(
          `${API_BASE_URL}/api/favorites`,
          {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(request),
          }
        );

        if (!response.ok) {
          const errorData = await response.json();
          throw new Error(errorData.detail || 'Failed to add favorite');
        }

        const data: FavoriteResponse = await response.json();
        setIsFavorited(true);
        setFavoriteId(data.id);
      }
    } catch (err) {
      console.error('Error toggling favorite:', err);
      setError(err instanceof Error ? err.message : 'Unknown error');
    } finally {
      setIsLoading(false);
    }
  }, [userId, itemType, itemId, isFavorited, favoriteId]);

  return {
    isFavorited,
    isLoading,
    error,
    toggleFavorite,
  };
}

/**
 * お気に入り一覧取得用フック
 */
export function useFavoritesList(
  itemType?: FavoriteItemType | string,
  limit: number = 50,
  skip: number = 0
) {
  const [favorites, setFavorites] = useState<FavoriteResponse[]>([]);
  const [total, setTotal] = useState(0);
  const [isLoading, setIsLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const userId = getUserId();

  const fetchFavorites = useCallback(async () => {
    setIsLoading(true);
    setError(null);

    try {
      const params = new URLSearchParams({
        user_id: userId,
        limit: limit.toString(),
        skip: skip.toString(),
      });

      if (itemType) {
        params.append('item_type', itemType);
      }

      const response = await fetch(
        `${API_BASE_URL}/api/favorites?${params.toString()}`
      );

      if (!response.ok) {
        throw new Error('Failed to fetch favorites');
      }

      const data: PaginatedFavoriteResponse = await response.json();
      setFavorites(data.items);
      setTotal(data.total);
    } catch (err) {
      console.error('Error fetching favorites:', err);
      setError(err instanceof Error ? err.message : 'Unknown error');
    } finally {
      setIsLoading(false);
    }
  }, [userId, itemType, limit, skip]);

  useEffect(() => {
    fetchFavorites();
  }, [fetchFavorites]);

  return {
    favorites,
    total,
    isLoading,
    error,
    refetch: fetchFavorites,
  };
}

/**
 * お気に入り更新用フック
 */
export function useUpdateFavorite(favoriteId: string) {
  const [isUpdating, setIsUpdating] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const updateFavorite = useCallback(async (updates: UpdateFavoriteRequest) => {
    setIsUpdating(true);
    setError(null);

    try {
      const response = await fetch(
        `${API_BASE_URL}/api/favorites/${favoriteId}`,
        {
          method: 'PUT',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify(updates),
        }
      );

      if (!response.ok) {
        throw new Error('Failed to update favorite');
      }

      const data: FavoriteResponse = await response.json();
      return data;
    } catch (err) {
      console.error('Error updating favorite:', err);
      setError(err instanceof Error ? err.message : 'Unknown error');
      throw err;
    } finally {
      setIsUpdating(false);
    }
  }, [favoriteId]);

  return {
    updateFavorite,
    isUpdating,
    error,
  };
}
