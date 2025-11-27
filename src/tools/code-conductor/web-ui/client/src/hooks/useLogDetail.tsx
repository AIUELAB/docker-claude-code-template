import { useQuery } from "@tanstack/react-query";
import type { ConductorResult } from "../lib/types";

const API_BASE_URL = "http://localhost:3001";

/**
 * ログ詳細を取得するカスタムフック
 * @param logId ログID
 */
export function useLogDetail(logId: string | null) {
  return useQuery<ConductorResult>({
    queryKey: ["log-detail", logId],
    queryFn: async () => {
      if (!logId) {
        throw new Error("Log ID is required");
      }

      const response = await fetch(`${API_BASE_URL}/api/logs/${logId}`);

      if (!response.ok) {
        throw new Error(`Failed to fetch log detail: ${response.statusText}`);
      }

      return response.json();
    },
    enabled: !!logId, // logIdがnullでない場合のみクエリを実行
    staleTime: 30000, // 30秒間はキャッシュを使用
    retry: 1,
  });
}
