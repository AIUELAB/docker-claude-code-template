/**
 * Code Conductor Web UI - useLogList Hook
 *
 * ログ一覧を取得するカスタムフック
 */

import { useQuery } from "@tanstack/react-query";
import { fetchLogs } from "../lib/api";
import { queryKeys } from "../lib/queryClient";

/**
 * ログ一覧取得フック
 *
 * @returns ログ一覧データとクエリ状態
 */
export function useLogList() {
  return useQuery({
    queryKey: queryKeys.logs.list(),
    queryFn: fetchLogs,
    // 30秒ごとに自動更新
    refetchInterval: 30 * 1000,
  });
}
