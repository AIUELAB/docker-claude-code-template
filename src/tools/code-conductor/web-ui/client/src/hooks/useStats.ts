/**
 * Code Conductor Web UI - useStats Hook
 *
 * 統計情報を取得するカスタムフック
 */

import { useQuery } from "@tanstack/react-query";
import { fetchStats } from "../lib/api";
import { queryKeys } from "../lib/queryClient";

/**
 * 統計情報取得フック
 *
 * @returns 統計データとクエリ状態
 */
export function useStats() {
  return useQuery({
    queryKey: queryKeys.stats.all,
    queryFn: fetchStats,
    // 1分ごとに自動更新
    refetchInterval: 60 * 1000,
  });
}
