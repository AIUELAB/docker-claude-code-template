import type { GuardrailResult } from "../lib/types";

interface GuardrailPanelProps {
  guardrail: GuardrailResult;
}

const statusColors = {
  passed: "bg-green-100 text-green-800 border-green-300",
  failed: "bg-red-100 text-red-800 border-red-300",
  warning: "bg-yellow-100 text-yellow-800 border-yellow-300",
};

const statusIcons = {
  passed: "✅",
  failed: "❌",
  warning: "⚠️",
};

function getRiskColor(score: number): string {
  if (score >= 0.7) return "text-red-600";
  if (score >= 0.4) return "text-yellow-600";
  return "text-green-600";
}

function getRiskLevel(score: number): string {
  if (score >= 0.7) return "高リスク";
  if (score >= 0.4) return "中リスク";
  return "低リスク";
}

export function GuardrailPanel({ guardrail }: GuardrailPanelProps) {
  const riskPercentage = (guardrail.riskScore * 100).toFixed(0);

  return (
    <div className="space-y-4">
      {/* 総合判定 */}
      <div
        className={`p-4 rounded-lg border ${
          guardrail.passed
            ? "bg-green-100 border-green-300"
            : "bg-red-100 border-red-300"
        }`}
      >
        <div className="flex items-center justify-between">
          <div className="flex items-center gap-2">
            <span className="text-2xl">{guardrail.passed ? "✅" : "🚨"}</span>
            <h3 className="text-xl font-bold">
              {guardrail.passed ? "検証合格" : "検証不合格"}
            </h3>
          </div>
          <div className="text-right">
            <div className={`text-2xl font-bold ${getRiskColor(guardrail.riskScore)}`}>
              {riskPercentage}%
            </div>
            <div className="text-sm text-gray-600">
              {getRiskLevel(guardrail.riskScore)}
            </div>
          </div>
        </div>
      </div>

      {/* リスクスコアバー */}
      <div className="bg-gray-50 p-4 rounded-lg border border-gray-200">
        <div className="flex items-center justify-between mb-2">
          <h4 className="font-semibold text-gray-900">リスクスコア</h4>
          <span className="text-sm text-gray-600">
            {guardrail.riskScore.toFixed(2)}
          </span>
        </div>
        <div className="w-full bg-gray-200 rounded-full h-4 overflow-hidden">
          <div
            className={`h-full ${
              guardrail.riskScore >= 0.7
                ? "bg-red-500"
                : guardrail.riskScore >= 0.4
                  ? "bg-yellow-500"
                  : "bg-green-500"
            }`}
            style={{ width: `${riskPercentage}%` }}
          />
        </div>
      </div>

      {/* チェック結果 */}
      <div className="bg-gray-50 p-4 rounded-lg border border-gray-200">
        <h4 className="font-semibold text-gray-900 mb-3">検証項目</h4>
        <div className="space-y-2">
          {guardrail.checks.map((check, index) => (
            <div
              key={index}
              className={`p-3 rounded border ${statusColors[check.status]}`}
            >
              <div className="flex items-start gap-2">
                <span className="text-lg flex-shrink-0">
                  {statusIcons[check.status]}
                </span>
                <div className="flex-1">
                  <h5 className="font-semibold mb-1">{check.name}</h5>
                  <p className="text-sm">{check.message}</p>
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* タイムスタンプ */}
      <div className="text-xs text-gray-500 text-right">
        検証実施: {new Date(guardrail.timestamp).toLocaleString("ja-JP")}
      </div>
    </div>
  );
}
