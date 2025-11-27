import { useEffect, useState, useCallback } from 'react';
import { useQueryClient } from '@tanstack/react-query';
import { getApiBasePath } from '../lib/runtimeConfig';

const API_BASE_PATH = getApiBasePath();

interface LastModifiedResponse {
  history: string;
  matrix: string;
}

interface UseAutoRefreshOptions {
  enabled?: boolean;
  interval?: number; // ミリ秒
  onRefresh?: () => void;
}

/**
 * 自動更新フック
 *
 * バックエンドのLast-Modified APIを定期的にポーリングし、
 * データが更新されていた場合に自動的にReact Queryキャッシュを無効化します。
 *
 * @param options - 自動更新オプション
 * @param options.enabled - 自動更新を有効にするか（デフォルト: false）
 * @param options.interval - ポーリング間隔（ミリ秒、デフォルト: 60000 = 1分）
 * @param options.onRefresh - 更新検出時のコールバック
 */
export const useAutoRefresh = (options: UseAutoRefreshOptions = {}) => {
  const {
    enabled = false,
    interval = 60000, // デフォルト1分
    onRefresh,
  } = options;

  const queryClient = useQueryClient();
  const [lastKnownModified, setLastKnownModified] = useState<LastModifiedResponse | null>(null);
  const [isChecking, setIsChecking] = useState(false);
  const [lastCheckTime, setLastCheckTime] = useState<Date | null>(null);

  const checkForUpdates = useCallback(async () => {
    if (!enabled || isChecking) return;

    try {
      setIsChecking(true);
      const response = await fetch(`${API_BASE_PATH}/extensions/last-modified`);
      if (!response.ok) {
        console.error('Failed to fetch last-modified timestamps');
        return;
      }

      const data: LastModifiedResponse = await response.json();
      setLastCheckTime(new Date());

      // 初回チェック時は記録のみ
      if (!lastKnownModified) {
        setLastKnownModified(data);
        return;
      }

      // 更新検出
      let hasUpdates = false;

      if (data.history !== lastKnownModified.history) {
        // 採用履歴が更新された
        queryClient.invalidateQueries({ queryKey: ['extensions', 'history'] });
        hasUpdates = true;
      }

      if (data.matrix !== lastKnownModified.matrix) {
        // プロジェクトマトリクスが更新された
        queryClient.invalidateQueries({ queryKey: ['extensions', 'matrix'] });
        hasUpdates = true;
      }

      if (hasUpdates) {
        setLastKnownModified(data);
        onRefresh?.();
      }
    } catch (error) {
      console.error('Auto-refresh check failed:', error);
    } finally {
      setIsChecking(false);
    }
  }, [enabled, isChecking, lastKnownModified, queryClient, onRefresh]);

  // 定期ポーリング
  useEffect(() => {
    if (!enabled) return;

    // 初回チェック
    checkForUpdates();

    // 定期チェック
    const timer = setInterval(checkForUpdates, interval);

    return () => clearInterval(timer);
  }, [enabled, interval, checkForUpdates]);

  return {
    isChecking,
    lastCheckTime,
    checkNow: checkForUpdates, // 手動チェック用
  };
};
