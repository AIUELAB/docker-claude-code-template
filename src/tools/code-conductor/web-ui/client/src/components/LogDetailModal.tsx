import { useState } from "react";
import { useLogDetail } from "../hooks/useLogDetail";
import { ReviewPanel } from "./ReviewPanel";
import { ArbiterPanel } from "./ArbiterPanel";
import { GuardrailPanel } from "./GuardrailPanel";

interface LogDetailModalProps {
  logId: string | null;
  onClose: () => void;
}

type TabType = "reviews" | "arbiter" | "guardrail" | "metadata";

const tabs: { id: TabType; label: string; icon: string }[] = [
  { id: "reviews", label: "レビュー", icon: "📝" },
  { id: "arbiter", label: "Arbiter判定", icon: "⚖️" },
  { id: "guardrail", label: "Guardrail検証", icon: "🛡️" },
  { id: "metadata", label: "メタデータ", icon: "ℹ️" },
];

export function LogDetailModal({ logId, onClose }: LogDetailModalProps) {
  const [activeTab, setActiveTab] = useState<TabType>("reviews");
  const { data: log, isLoading, error } = useLogDetail(logId);

  if (!logId) return null;

  // オーバーレイクリック時にモーダルを閉じる
  const handleOverlayClick = (e: React.MouseEvent<HTMLDivElement>) => {
    if (e.target === e.currentTarget) {
      onClose();
    }
  };

  return (
    <div
      className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center p-4 z-50"
      onClick={handleOverlayClick}
    >
      <div className="bg-white rounded-lg shadow-xl max-w-4xl w-full max-h-[90vh] flex flex-col">
        {/* ヘッダー */}
        <div className="px-6 py-4 border-b border-gray-200">
          <div className="flex items-start justify-between">
            <div className="flex-1">
              <h2 className="text-xl font-bold text-gray-900 mb-1">
                レビュー詳細
              </h2>
              {log && (
                <p className="text-sm text-gray-600 truncate">
                  {log.filePath}
                </p>
              )}
            </div>
            <button
              onClick={onClose}
              className="ml-4 text-gray-400 hover:text-gray-600 text-2xl leading-none"
              aria-label="閉じる"
            >
              ×
            </button>
          </div>
        </div>

        {/* タブナビゲーション */}
        <div className="px-6 py-3 border-b border-gray-200 overflow-x-auto">
          <div className="flex gap-1">
            {tabs.map((tab) => (
              <button
                key={tab.id}
                onClick={() => setActiveTab(tab.id)}
                className={`px-4 py-2 rounded-t text-sm font-medium transition-colors whitespace-nowrap ${
                  activeTab === tab.id
                    ? "bg-blue-50 text-blue-700 border-b-2 border-blue-500"
                    : "text-gray-600 hover:text-gray-900 hover:bg-gray-50"
                }`}
              >
                <span className="mr-1">{tab.icon}</span>
                {tab.label}
              </button>
            ))}
          </div>
        </div>

        {/* コンテンツエリア */}
        <div className="flex-1 overflow-y-auto px-6 py-4">
          {isLoading && (
            <div className="flex items-center justify-center py-12">
              <div className="text-center">
                <div className="animate-spin rounded-full h-12 w-12 border-b-2 border-blue-500 mx-auto mb-4"></div>
                <p className="text-gray-600">読み込み中...</p>
              </div>
            </div>
          )}

          {error && (
            <div className="bg-red-50 border border-red-200 rounded-lg p-4">
              <p className="text-red-800">
                エラー: ログの読み込みに失敗しました
              </p>
              <p className="text-sm text-red-600 mt-1">
                {error instanceof Error ? error.message : "不明なエラー"}
              </p>
            </div>
          )}

          {log && (
            <>
              {activeTab === "reviews" && (
                <ReviewPanel alpha={log.reviews.alpha} beta={log.reviews.beta} />
              )}

              {activeTab === "arbiter" && (
                <ArbiterPanel arbiter={log.arbiter} />
              )}

              {activeTab === "guardrail" && (
                <GuardrailPanel guardrail={log.guardrail} />
              )}

              {activeTab === "metadata" && (
                <div className="space-y-4">
                  <div className="grid grid-cols-2 gap-4">
                    <div className="bg-gray-50 p-4 rounded-lg border border-gray-200">
                      <p className="text-sm text-gray-600 mb-1">ステータス</p>
                      <p className="text-lg font-semibold">{log.status}</p>
                    </div>
                    <div className="bg-gray-50 p-4 rounded-lg border border-gray-200">
                      <p className="text-sm text-gray-600 mb-1">実行モード</p>
                      <p className="text-lg font-semibold">{log.mode}</p>
                    </div>
                    <div className="bg-gray-50 p-4 rounded-lg border border-gray-200">
                      <p className="text-sm text-gray-600 mb-1">適用状態</p>
                      <p className="text-lg font-semibold">
                        {log.applied ? "適用済み" : "未適用"}
                      </p>
                    </div>
                    <div className="bg-gray-50 p-4 rounded-lg border border-gray-200">
                      <p className="text-sm text-gray-600 mb-1">実行時間</p>
                      <p className="text-lg font-semibold">
                        {log.executionTime}ms
                      </p>
                    </div>
                    <div className="bg-gray-50 p-4 rounded-lg border border-gray-200">
                      <p className="text-sm text-gray-600 mb-1">ファイルサイズ</p>
                      <p className="text-lg font-semibold">
                        {log.metadata.fileSize} bytes
                      </p>
                    </div>
                    <div className="bg-gray-50 p-4 rounded-lg border border-gray-200">
                      <p className="text-sm text-gray-600 mb-1">行数</p>
                      <p className="text-lg font-semibold">
                        {log.metadata.linesOfCode} lines
                      </p>
                    </div>
                    <div className="bg-gray-50 p-4 rounded-lg border border-gray-200">
                      <p className="text-sm text-gray-600 mb-1">言語</p>
                      <p className="text-lg font-semibold">
                        {log.metadata.language}
                      </p>
                    </div>
                    {log.metadata.framework && (
                      <div className="bg-gray-50 p-4 rounded-lg border border-gray-200">
                        <p className="text-sm text-gray-600 mb-1">
                          フレームワーク
                        </p>
                        <p className="text-lg font-semibold">
                          {log.metadata.framework}
                        </p>
                      </div>
                    )}
                  </div>
                  <div className="bg-gray-50 p-4 rounded-lg border border-gray-200">
                    <p className="text-sm text-gray-600 mb-1">タイムスタンプ</p>
                    <p className="text-lg font-semibold">
                      {new Date(log.timestamp).toLocaleString("ja-JP")}
                    </p>
                  </div>
                </div>
              )}
            </>
          )}
        </div>

        {/* フッター */}
        <div className="px-6 py-4 border-t border-gray-200 bg-gray-50">
          <div className="flex justify-end">
            <button
              onClick={onClose}
              className="px-4 py-2 bg-gray-200 text-gray-700 rounded hover:bg-gray-300 transition-colors"
            >
              閉じる
            </button>
          </div>
        </div>
      </div>
    </div>
  );
}
