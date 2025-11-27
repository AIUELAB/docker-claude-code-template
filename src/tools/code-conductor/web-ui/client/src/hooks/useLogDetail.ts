/**
 * Code Conductor Web UI - useLogDetail Hook
 *
 * 個別ログ詳細を取得するカスタムフック
 */

import { useQuery } from "@tanstack/react-query";
import { fetchLogById } from "../lib/api";
import { queryKeys } from "../lib/queryClient";

/**
 * ログ詳細取得フック
 *
 * @param id - ログID
 * @returns ログ詳細データとクエリ状態
 */
export function useLogDetail(id: string | undefined) {
  return useQuery({
    queryKey: queryKeys.logs.detail(id || ""),
    queryFn: () => {
      if (!id) {
        throw new Error("Log ID is required");
      }
      return fetchLogById(id);
    },
    // IDが指定されていない場合は実行しない
    enabled: !!id,
  });
}
