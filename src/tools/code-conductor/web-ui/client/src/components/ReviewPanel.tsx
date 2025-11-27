import type { ReviewerResponse, SuggestionSeverity } from "../lib/types";

interface ReviewPanelProps {
  alpha: ReviewerResponse;
  beta: ReviewerResponse;
}

const severityColors: Record<SuggestionSeverity, string> = {
  critical: "bg-red-100 text-red-800 border-red-300",
  high: "bg-orange-100 text-orange-800 border-orange-300",
  medium: "bg-yellow-100 text-yellow-800 border-yellow-300",
  low: "bg-blue-100 text-blue-800 border-blue-300",
};

const severityIcons: Record<SuggestionSeverity, string> = {
  critical: "🔴",
  high: "🟠",
  medium: "🟡",
  low: "🔵",
};

export function ReviewPanel({ alpha, beta }: ReviewPanelProps) {
  return (
    <div className="space-y-6">
      {/* Alpha Review */}
      <div className="bg-purple-50 rounded-lg p-4 border border-purple-200">
        <div className="flex items-center justify-between mb-4">
          <div className="flex items-center gap-2">
            <h3 className="text-lg font-semibold text-purple-900">
              {alpha.reviewer}
            </h3>
            <span className="text-sm text-purple-700">
              信頼度: {(alpha.confidence * 100).toFixed(0)}%
            </span>
          </div>
          <span className="text-xs text-purple-600">
            処理時間: {alpha.processingTime}ms
          </span>
        </div>

        <div className="space-y-3">
          {alpha.suggestions.map((suggestion, index) => (
            <div
              key={index}
              className={`p-3 rounded border ${severityColors[suggestion.severity]}`}
            >
              <div className="flex items-start gap-2">
                <span className="text-lg flex-shrink-0">
                  {severityIcons[suggestion.severity]}
                </span>
                <div className="flex-1">
                  <div className="flex items-center gap-2 mb-1">
                    <h4 className="font-semibold">{suggestion.title}</h4>
                    <span className="text-xs px-2 py-0.5 bg-white rounded">
                      {suggestion.type}
                    </span>
                  </div>
                  <p className="text-sm mb-2">{suggestion.description}</p>
                  <div className="text-xs space-y-1">
                    <p>
                      <strong>場所:</strong> 行 {suggestion.location.startLine}-
                      {suggestion.location.endLine}
                    </p>
                    <p>
                      <strong>推奨:</strong> {suggestion.recommendation}
                    </p>
                  </div>
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>

      {/* Beta Review */}
      <div className="bg-green-50 rounded-lg p-4 border border-green-200">
        <div className="flex items-center justify-between mb-4">
          <div className="flex items-center gap-2">
            <h3 className="text-lg font-semibold text-green-900">
              {beta.reviewer}
            </h3>
            <span className="text-sm text-green-700">
              信頼度: {(beta.confidence * 100).toFixed(0)}%
            </span>
          </div>
          <span className="text-xs text-green-600">
            処理時間: {beta.processingTime}ms
          </span>
        </div>

        <div className="space-y-3">
          {beta.suggestions.map((suggestion, index) => (
            <div
              key={index}
              className={`p-3 rounded border ${severityColors[suggestion.severity]}`}
            >
              <div className="flex items-start gap-2">
                <span className="text-lg flex-shrink-0">
                  {severityIcons[suggestion.severity]}
                </span>
                <div className="flex-1">
                  <div className="flex items-center gap-2 mb-1">
                    <h4 className="font-semibold">{suggestion.title}</h4>
                    <span className="text-xs px-2 py-0.5 bg-white rounded">
                      {suggestion.type}
                    </span>
                  </div>
                  <p className="text-sm mb-2">{suggestion.description}</p>
                  <div className="text-xs space-y-1">
                    <p>
                      <strong>場所:</strong> 行 {suggestion.location.startLine}-
                      {suggestion.location.endLine}
                    </p>
                    <p>
                      <strong>推奨:</strong> {suggestion.recommendation}
                    </p>
                  </div>
                </div>
              </div>
            </div>
          ))}
        </div>
      </div>
    </div>
  );
}
