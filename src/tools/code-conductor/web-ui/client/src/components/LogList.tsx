/**
 * Code Conductor Web UI - Log List Component
 *
 * ログ一覧表示コンポーネント
 */

import { useState } from "react";
import { useLogList } from "../hooks/useLogList";
import { formatTimestamp, formatExecutionTime, truncatePath, cn } from "../lib/utils";
import type { ConsensusLevel, ReviewStatus } from "../lib/types";
import { LogDetailModal } from "./LogDetailModal";

/**
 * ステータスバッジコンポーネント
 */
function StatusBadge({ status }: { status: ReviewStatus }) {
  const styles = {
    success: "bg-green-100 text-green-800 border-green-200",
    error: "bg-red-100 text-red-800 border-red-200",
    skipped: "bg-gray-100 text-gray-800 border-gray-200",
  };

  const labels = {
    success: "成功",
    error: "エラー",
    skipped: "スキップ",
  };

  return (
    <span
      className={cn(
        "inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border",
        styles[status]
      )}
    >
      {labels[status]}
    </span>
  );
}

/**
 * コンセンサスレベルバッジコンポーネント
 */
function ConsensusLevelBadge({ level }: { level: ConsensusLevel }) {
  const styles = {
    full: "bg-blue-100 text-blue-800 border-blue-200",
    partial: "bg-yellow-100 text-yellow-800 border-yellow-200",
    none: "bg-gray-100 text-gray-800 border-gray-200",
  };

  const labels = {
    full: "完全合意",
    partial: "部分合意",
    none: "合意なし",
  };

  return (
    <span
      className={cn(
        "inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border",
        styles[level]
      )}
    >
      {labels[level]}
    </span>
  );
}

/**
 * 適用状態バッジコンポーネント
 */
function AppliedBadge({ applied }: { applied: boolean }) {
  return (
    <span
      className={cn(
        "inline-flex items-center px-2.5 py-0.5 rounded-full text-xs font-medium border",
        applied
          ? "bg-purple-100 text-purple-800 border-purple-200"
          : "bg-gray-100 text-gray-600 border-gray-200"
      )}
    >
      {applied ? "適用済み" : "未適用"}
    </span>
  );
}

/**
 * ローディングスケルトンコンポーネント
 */
function LoadingSkeleton() {
  return (
    <div className="animate-pulse space-y-4">
      {[...Array(5)].map((_, i) => (
        <div key={i} className="border rounded-lg p-4">
          <div className="h-4 bg-gray-200 rounded w-3/4 mb-3"></div>
          <div className="h-3 bg-gray-200 rounded w-1/2 mb-2"></div>
          <div className="flex gap-2">
            <div className="h-6 bg-gray-200 rounded w-16"></div>
            <div className="h-6 bg-gray-200 rounded w-20"></div>
            <div className="h-6 bg-gray-200 rounded w-16"></div>
          </div>
        </div>
      ))}
    </div>
  );
}

/**
 * エラー表示コンポーネント
 */
function ErrorDisplay({ message }: { message: string }) {
  return (
    <div className="border border-red-200 rounded-lg p-6 bg-red-50">
      <div className="flex">
        <div className="flex-shrink-0">
          <svg
            className="h-5 w-5 text-red-400"
            xmlns="http://www.w3.org/2000/svg"
            viewBox="0 0 20 20"
            fill="currentColor"
          >
            <path
              fillRule="evenodd"
              d="M10 18a8 8 0 100-16 8 8 0 000 16zM8.707 7.293a1 1 0 00-1.414 1.414L8.586 10l-1.293 1.293a1 1 0 101.414 1.414L10 11.414l1.293 1.293a1 1 0 001.414-1.414L11.414 10l1.293-1.293a1 1 0 00-1.414-1.414L10 8.586 8.707 7.293z"
              clipRule="evenodd"
            />
          </svg>
        </div>
        <div className="ml-3">
          <h3 className="text-sm font-medium text-red-800">エラーが発生しました</h3>
          <div className="mt-2 text-sm text-red-700">{message}</div>
        </div>
      </div>
    </div>
  );
}

/**
 * 空の状態表示コンポーネント
 */
function EmptyState() {
  return (
    <div className="text-center py-12">
      <svg
        className="mx-auto h-12 w-12 text-gray-400"
        fill="none"
        viewBox="0 0 24 24"
        stroke="currentColor"
      >
        <path
          strokeLinecap="round"
          strokeLinejoin="round"
          strokeWidth={2}
          d="M9 12h6m-6 4h6m2 5H7a2 2 0 01-2-2V5a2 2 0 012-2h5.586a1 1 0 01.707.293l5.414 5.414a1 1 0 01.293.707V19a2 2 0 01-2 2z"
        />
      </svg>
      <h3 className="mt-2 text-sm font-medium text-gray-900">ログがありません</h3>
      <p className="mt-1 text-sm text-gray-500">
        Code Conductorを実行すると、ここにレビュー結果が表示されます。
      </p>
    </div>
  );
}

/**
 * ログ一覧コンポーネント
 */
export function LogList() {
  const { data, isLoading, error } = useLogList();
  const [selectedLogId, setSelectedLogId] = useState<string | null>(null);

  if (isLoading) {
    return <LoadingSkeleton />;
  }

  if (error) {
    return <ErrorDisplay message={error.message} />;
  }

  if (!data || data.logs.length === 0) {
    return <EmptyState />;
  }

  return (
    <>
      <div className="space-y-4">
        {data.logs.map((log) => (
          <div
            key={log.id}
            onClick={() => setSelectedLogId(log.id)}
            className="border rounded-lg p-4 hover:bg-gray-50 transition-colors cursor-pointer"
          >
            {/* ファイルパス */}
            <div className="flex items-center justify-between mb-2">
              <h3 className="text-sm font-medium text-gray-900 truncate">
                {truncatePath(log.filePath, 60)}
              </h3>
              {log.executionTime && (
                <span className="text-xs text-gray-500 ml-2 flex-shrink-0">
                  {formatExecutionTime(log.executionTime)}
                </span>
              )}
            </div>

            {/* タイムスタンプ */}
            <div className="text-xs text-gray-500 mb-3">
              {formatTimestamp(log.timestamp)}
            </div>

            {/* バッジ群 */}
            <div className="flex flex-wrap gap-2">
              <StatusBadge status={log.status} />
              <ConsensusLevelBadge level={log.consensusLevel} />
              <AppliedBadge applied={log.applied} />
            </div>
          </div>
        ))}
      </div>

      {/* モーダル */}
      <LogDetailModal
        logId={selectedLogId}
        onClose={() => setSelectedLogId(null)}
      />
    </>
  );
}
