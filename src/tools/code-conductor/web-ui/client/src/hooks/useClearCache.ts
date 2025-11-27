/**
 * Code Conductor Web UI - useClearCache Hook
 *
 * キャッシュクリア操作を行うカスタムフック
 */

import { useMutation, useQueryClient } from "@tanstack/react-query";
import { clearCache } from "../lib/api";
import { queryKeys } from "../lib/queryClient";

/**
 * キャッシュクリアフック
 *
 * @returns ミューテーション関数とステータス
 */
export function useClearCache() {
  const queryClient = useQueryClient();

  return useMutation({
    mutationFn: clearCache,
    onSuccess: () => {
      // キャッシュクリア成功時にログ一覧を再取得
      queryClient.invalidateQueries({ queryKey: queryKeys.logs.all });
      queryClient.invalidateQueries({ queryKey: queryKeys.stats.all });
    },
  });
}
