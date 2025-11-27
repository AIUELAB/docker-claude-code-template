/**
 * Code Conductor Web UI - useSSE Hook
 *
 * Server-Sent Events接続を管理するカスタムフック
 */

import { useEffect, useRef, useState } from "react";
import { useQueryClient } from "@tanstack/react-query";
import { connectSSE } from "../lib/api";
import { queryKeys } from "../lib/queryClient";
import type { LogEntry } from "../lib/types";

/**
 * SSE接続オプション
 */
interface UseSSEOptions {
  /** 自動接続するか（デフォルト: true） */
  autoConnect?: boolean;
  /** 新しいログ受信時のコールバック */
  onNewLog?: (log: LogEntry) => void;
  /** エラー発生時のコールバック */
  onError?: (error: Event) => void;
}

/**
 * SSE接続管理フック
 *
 * @param options - 接続オプション
 * @returns 接続状態と制御関数
 */
export function useSSE(options: UseSSEOptions = {}) {
  const { autoConnect = true, onNewLog, onError } = options;

  const queryClient = useQueryClient();
  const [isConnected, setIsConnected] = useState(false);
  const [error, setError] = useState<Event | null>(null);
  const eventSourceRef = useRef<EventSource | null>(null);
  const disconnectRef = useRef<(() => void) | null>(null);

  useEffect(() => {
    if (!autoConnect) {
      return;
    }

    // SSE接続を確立
    const { eventSource, disconnect } = connectSSE(
      (log) => {
        // 新しいログをキャッシュに追加
        queryClient.setQueryData(queryKeys.logs.list(), (oldData: any) => {
          if (!oldData) return oldData;
          return {
            ...oldData,
            logs: [log, ...oldData.logs],
            total: oldData.total + 1,
          };
        });

        // 統計情報を再取得
        queryClient.invalidateQueries({ queryKey: queryKeys.stats.all });

        // コールバック実行
        if (onNewLog) {
          onNewLog(log);
        }
      },
      (err) => {
        setError(err);
        setIsConnected(false);

        // コールバック実行
        if (onError) {
          onError(err);
        }
      }
    );

    eventSourceRef.current = eventSource;
    disconnectRef.current = disconnect;

    // 接続確認
    eventSource.addEventListener("open", () => {
      setIsConnected(true);
      setError(null);
    });

    // クリーンアップ
    return () => {
      disconnect();
      setIsConnected(false);
    };
  }, [autoConnect, onNewLog, onError, queryClient]);

  /**
   * 手動で接続
   */
  const connect = () => {
    if (eventSourceRef.current) {
      console.warn("[useSSE] Already connected");
      return;
    }

    const { eventSource, disconnect } = connectSSE(
      (log) => {
        queryClient.setQueryData(queryKeys.logs.list(), (oldData: any) => {
          if (!oldData) return oldData;
          return {
            ...oldData,
            logs: [log, ...oldData.logs],
            total: oldData.total + 1,
          };
        });

        queryClient.invalidateQueries({ queryKey: queryKeys.stats.all });

        if (onNewLog) {
          onNewLog(log);
        }
      },
      (err) => {
        setError(err);
        setIsConnected(false);

        if (onError) {
          onError(err);
        }
      }
    );

    eventSourceRef.current = eventSource;
    disconnectRef.current = disconnect;

    eventSource.addEventListener("open", () => {
      setIsConnected(true);
      setError(null);
    });
  };

  /**
   * 手動で切断
   */
  const disconnect = () => {
    if (disconnectRef.current) {
      disconnectRef.current();
      disconnectRef.current = null;
      eventSourceRef.current = null;
      setIsConnected(false);
    }
  };

  return {
    isConnected,
    error,
    connect,
    disconnect,
  };
}
