import React, { useState } from 'react';
import { useHighContrastMode } from '../../hooks/useHighContrastMode';

/**
 * アクセシビリティステータス表示
 * Phase 5: 高度なアクセシビリティ機能
 *
 * WCAG 2.1 AA準拠:
 * - 現在のアクセシビリティ機能の状態を表示
 * - トグル可能なステータスパネル
 * - スクリーンリーダー対応
 *
 * 表示内容:
 * - キーボードショートカット: 有効
 * - ライブリージョン: 有効
 * - 高コントラストモード: システム設定に基づく
 * - スキップリンク: 有効
 */

interface AccessibilityFeature {
  name: string;
  enabled: boolean;
  description: string;
  icon: string;
}

export const AccessibilityStatus: React.FC = () => {
  const [isExpanded, setIsExpanded] = useState(false);
  const { isHighContrast, contrastMode } = useHighContrastMode();

  const features: AccessibilityFeature[] = [
    {
      name: 'キーボードショートカット',
      enabled: true,
      description: '/, ?, Escキーでナビゲーション',
      icon: '⌨️',
    },
    {
      name: 'ライブリージョン',
      enabled: true,
      description: '動的コンテンツの自動通知',
      icon: '🔔',
    },
    {
      name: '高コントラストモード',
      enabled: isHighContrast,
      description: contrastMode === 'more' ? 'システム設定: 高コントラスト' : 'システム設定: 標準',
      icon: '🎨',
    },
    {
      name: 'スキップリンク',
      enabled: true,
      description: 'メインコンテンツへ即座にジャンプ',
      icon: '⏭️',
    },
    {
      name: 'フォーカス管理',
      enabled: true,
      description: 'キーボードナビゲーション最適化',
      icon: '🎯',
    },
  ];

  const enabledCount = features.filter((f) => f.enabled).length;

  return (
    <div
      className="fixed bottom-4 right-4 z-50"
      role="region"
      aria-label="アクセシビリティステータス"
    >
      {!isExpanded ? (
        /* 折りたたみ時: 小さなバッジ */
        <button
          onClick={() => setIsExpanded(true)}
          className="flex items-center space-x-2 px-4 py-2 rounded-full shadow-lg transition-all duration-200 hover:scale-105"
          style={{
            background: 'linear-gradient(135deg, rgba(16, 185, 129, 0.95) 0%, rgba(5, 150, 105, 0.95) 100%)',
            backdropFilter: 'blur(10px)',
            border: '1px solid rgba(255, 255, 255, 0.3)',
          }}
          aria-label={`アクセシビリティステータスを表示 (${enabledCount}/${features.length}機能が有効)`}
          aria-expanded={isExpanded}
        >
          <span className="text-white text-2xl" aria-hidden="true">
            ♿
          </span>
          <span className="text-white font-semibold text-sm">
            {enabledCount}/{features.length}
          </span>
        </button>
      ) : (
        /* 展開時: 詳細パネル */
        <div
          className="w-80 rounded-2xl shadow-2xl"
          style={{
            background: 'linear-gradient(135deg, rgba(255, 255, 255, 0.95) 0%, rgba(240, 240, 250, 0.95) 100%)',
            backdropFilter: 'blur(20px)',
            border: '1px solid rgba(255, 255, 255, 0.6)',
          }}
        >
          {/* ヘッダー */}
          <div className="flex items-center justify-between p-4 border-b border-gray-200">
            <div className="flex items-center space-x-2">
              <span className="text-2xl" aria-hidden="true">
                ♿
              </span>
              <h3 className="text-lg font-bold text-gray-900">
                アクセシビリティ
              </h3>
            </div>
            <button
              onClick={() => setIsExpanded(false)}
              className="p-1 rounded-lg transition-all duration-200 hover:bg-gray-200"
              aria-label="ステータスパネルを閉じる"
            >
              <svg
                className="w-5 h-5 text-gray-600"
                fill="none"
                stroke="currentColor"
                viewBox="0 0 24 24"
                aria-hidden="true"
              >
                <path
                  strokeLinecap="round"
                  strokeLinejoin="round"
                  strokeWidth={2}
                  d="M6 18L18 6M6 6l12 12"
                />
              </svg>
            </button>
          </div>

          {/* 機能リスト */}
          <div className="p-4 space-y-3">
            <div className="text-sm text-gray-600 mb-4">
              {enabledCount}個の機能が有効です
            </div>

            {features.map((feature) => (
              <div
                key={feature.name}
                className="flex items-start space-x-3 p-3 rounded-lg transition-colors"
                style={{
                  background: feature.enabled
                    ? 'rgba(16, 185, 129, 0.1)'
                    : 'rgba(156, 163, 175, 0.1)',
                }}
              >
                <span className="text-2xl flex-shrink-0" aria-hidden="true">
                  {feature.icon}
                </span>
                <div className="flex-1 min-w-0">
                  <div className="flex items-center space-x-2">
                    <h4 className="text-sm font-semibold text-gray-900">
                      {feature.name}
                    </h4>
                    {feature.enabled ? (
                      <span
                        className="px-2 py-0.5 text-xs font-medium rounded-full text-white"
                        style={{
                          background: 'linear-gradient(135deg, #10b981 0%, #059669 100%)',
                        }}
                        aria-label="有効"
                      >
                        有効
                      </span>
                    ) : (
                      <span
                        className="px-2 py-0.5 text-xs font-medium rounded-full bg-gray-300 text-gray-700"
                        aria-label="無効"
                      >
                        無効
                      </span>
                    )}
                  </div>
                  <p className="text-xs text-gray-600 mt-1">
                    {feature.description}
                  </p>
                </div>
              </div>
            ))}
          </div>

          {/* フッター */}
          <div
            className="p-4 border-t border-gray-200 rounded-b-2xl"
            style={{
              background: 'rgba(249, 250, 251, 0.8)',
            }}
          >
            <p className="text-xs text-gray-600 text-center">
              💡 ヒント: <kbd className="px-2 py-1 text-xs font-mono bg-gray-200 rounded">?</kbd> キーでショートカット一覧を表示
            </p>
          </div>
        </div>
      )}
    </div>
  );
};
