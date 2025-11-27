import type { ArbiterDecision } from "../lib/types";

interface ArbiterPanelProps {
  arbiter: ArbiterDecision;
}

const decisionColors = {
  "full-consensus": "bg-green-100 text-green-800 border-green-300",
  "partial-consensus": "bg-yellow-100 text-yellow-800 border-yellow-300",
  "no-consensus": "bg-red-100 text-red-800 border-red-300",
};

const decisionLabels = {
  "full-consensus": "完全合意",
  "partial-consensus": "部分合意",
  "no-consensus": "合意なし",
};

const decisionIcons = {
  "full-consensus": "✅",
  "partial-consensus": "⚠️",
  "no-consensus": "❌",
};

export function ArbiterPanel({ arbiter }: ArbiterPanelProps) {
  return (
    <div className="space-y-4">
      {/* 判定結果 */}
      <div
        className={`p-4 rounded-lg border ${decisionColors[arbiter.decision]}`}
      >
        <div className="flex items-center gap-2 mb-2">
          <span className="text-2xl">{decisionIcons[arbiter.decision]}</span>
          <h3 className="text-xl font-bold">
            {decisionLabels[arbiter.decision]}
          </h3>
        </div>
        <div className="flex items-center gap-4 text-sm">
          <span>信頼度: {(arbiter.confidence * 100).toFixed(0)}%</span>
          <span>処理時間: {arbiter.processingTime}ms</span>
        </div>
      </div>

      {/* 推奨事項 */}
      <div className="bg-blue-50 p-4 rounded-lg border border-blue-200">
        <h4 className="font-semibold text-blue-900 mb-2">推奨事項</h4>
        <p className="text-sm text-blue-800">{arbiter.recommendation}</p>
      </div>

      {/* 分析結果 */}
      <div className="bg-gray-50 p-4 rounded-lg border border-gray-200">
        <h4 className="font-semibold text-gray-900 mb-3">詳細分析</h4>

        {/* 共通提案 */}
        {arbiter.analysis.commonSuggestions.length > 0 && (
          <div className="mb-4">
            <h5 className="text-sm font-semibold text-green-700 mb-2">
              🤝 共通提案（両レビューワーが合意）
            </h5>
            <ul className="space-y-1">
              {arbiter.analysis.commonSuggestions.map((suggestion, index) => (
                <li
                  key={index}
                  className="text-sm text-gray-700 pl-4 border-l-2 border-green-500"
                >
                  {suggestion}
                </li>
              ))}
            </ul>
          </div>
        )}

        {/* 対立提案 */}
        {arbiter.analysis.conflictingSuggestions.length > 0 && (
          <div className="mb-4">
            <h5 className="text-sm font-semibold text-red-700 mb-2">
              ⚔️ 対立提案（意見が分かれる）
            </h5>
            <ul className="space-y-1">
              {arbiter.analysis.conflictingSuggestions.map(
                (suggestion, index) => (
                  <li
                    key={index}
                    className="text-sm text-gray-700 pl-4 border-l-2 border-red-500"
                  >
                    {suggestion}
                  </li>
                )
              )}
            </ul>
          </div>
        )}

        {/* Alpha独自の提案 */}
        {arbiter.analysis.uniqueToAlpha.length > 0 && (
          <div className="mb-4">
            <h5 className="text-sm font-semibold text-purple-700 mb-2">
              💜 Alpha独自の提案
            </h5>
            <ul className="space-y-1">
              {arbiter.analysis.uniqueToAlpha.map((suggestion, index) => (
                <li
                  key={index}
                  className="text-sm text-gray-700 pl-4 border-l-2 border-purple-500"
                >
                  {suggestion}
                </li>
              ))}
            </ul>
          </div>
        )}

        {/* Beta独自の提案 */}
        {arbiter.analysis.uniqueToBeta.length > 0 && (
          <div>
            <h5 className="text-sm font-semibold text-green-700 mb-2">
              💚 Beta独自の提案
            </h5>
            <ul className="space-y-1">
              {arbiter.analysis.uniqueToBeta.map((suggestion, index) => (
                <li
                  key={index}
                  className="text-sm text-gray-700 pl-4 border-l-2 border-green-500"
                >
                  {suggestion}
                </li>
              ))}
            </ul>
          </div>
        )}
      </div>
    </div>
  );
}
