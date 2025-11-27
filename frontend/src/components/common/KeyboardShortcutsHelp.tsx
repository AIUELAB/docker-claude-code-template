import React, { useEffect, useRef } from 'react';

/**
 * キーボードショートカットヘルプモーダル
 * Phase 5: 高度なアクセシビリティ機能
 *
 * WCAG 2.1 AA準拠:
 * - role="dialog"
 * - aria-modal="true"
 * - aria-labelledby
 * - フォーカストラップ
 * - Escキーで閉じる
 */

interface KeyboardShortcutsHelpProps {
  isOpen: boolean;
  onClose: () => void;
}

interface Shortcut {
  keys: string[];
  description: string;
  category: string;
}

const shortcuts: Shortcut[] = [
  {
    category: 'ナビゲーション',
    keys: ['Tab'],
    description: '次の要素へ移動',
  },
  {
    category: 'ナビゲーション',
    keys: ['Shift', 'Tab'],
    description: '前の要素へ移動',
  },
  {
    category: 'ナビゲーション',
    keys: ['Tab'],
    description: 'メインコンテンツへスキップ（最初のTab）',
  },
  {
    category: '検索',
    keys: ['/'],
    description: '検索フォーカス',
  },
  {
    category: 'ヘルプ',
    keys: ['?'],
    description: 'このヘルプを表示',
  },
  {
    category: '閉じる',
    keys: ['Esc'],
    description: 'モーダル/ドロワーを閉じる',
  },
];

export const KeyboardShortcutsHelp: React.FC<KeyboardShortcutsHelpProps> = ({
  isOpen,
  onClose,
}) => {
  const modalRef = useRef<HTMLDivElement>(null);
  const closeButtonRef = useRef<HTMLButtonElement>(null);

  // フォーカストラップ
  useEffect(() => {
    if (!isOpen) return;

    const focusableElements = modalRef.current?.querySelectorAll<HTMLElement>(
      'button, [href], input, select, textarea, [tabindex]:not([tabindex="-1"])'
    );

    if (!focusableElements || focusableElements.length === 0) return;

    const firstElement = focusableElements[0];
    const lastElement = focusableElements[focusableElements.length - 1];

    // 初期フォーカス
    closeButtonRef.current?.focus();

    const handleTabKey = (e: KeyboardEvent) => {
      if (e.key !== 'Tab') return;

      if (e.shiftKey) {
        // Shift + Tab
        if (document.activeElement === firstElement) {
          e.preventDefault();
          lastElement.focus();
        }
      } else {
        // Tab
        if (document.activeElement === lastElement) {
          e.preventDefault();
          firstElement.focus();
        }
      }
    };

    window.addEventListener('keydown', handleTabKey);
    return () => window.removeEventListener('keydown', handleTabKey);
  }, [isOpen]);

  // Escキーで閉じる
  useEffect(() => {
    if (!isOpen) return;

    const handleEsc = (e: KeyboardEvent) => {
      if (e.key === 'Escape') {
        onClose();
      }
    };

    window.addEventListener('keydown', handleEsc);
    return () => window.removeEventListener('keydown', handleEsc);
  }, [isOpen, onClose]);

  if (!isOpen) return null;

  // カテゴリーごとにグループ化
  const groupedShortcuts = shortcuts.reduce((acc, shortcut) => {
    if (!acc[shortcut.category]) {
      acc[shortcut.category] = [];
    }
    acc[shortcut.category].push(shortcut);
    return acc;
  }, {} as Record<string, Shortcut[]>);

  return (
    <>
      {/* オーバーレイ */}
      <div
        className="fixed inset-0 z-50 flex items-center justify-center"
        style={{
          background: 'rgba(0, 0, 0, 0.5)',
          backdropFilter: 'blur(8px)',
        }}
        onClick={onClose}
        aria-hidden="true"
      />

      {/* モーダル */}
      <div
        ref={modalRef}
        role="dialog"
        aria-modal="true"
        aria-labelledby="shortcuts-help-title"
        className="fixed inset-0 z-50 flex items-center justify-center p-4 pointer-events-none"
      >
        <div
          className="max-w-2xl w-full max-h-[80vh] overflow-auto rounded-2xl p-8 pointer-events-auto"
          style={{
            background: 'linear-gradient(135deg, rgba(255, 255, 255, 0.95) 0%, rgba(240, 240, 250, 0.95) 100%)',
            backdropFilter: 'blur(20px)',
            border: '1px solid rgba(255, 255, 255, 0.6)',
            boxShadow: '0 20px 60px 0 rgba(31, 38, 135, 0.5)',
          }}
          onClick={(e) => e.stopPropagation()}
        >
          {/* ヘッダー */}
          <div className="flex items-center justify-between mb-6">
            <h2
              id="shortcuts-help-title"
              className="text-2xl font-bold"
              style={{
                background: 'linear-gradient(135deg, #667eea 0%, #764ba2 100%)',
                WebkitBackgroundClip: 'text',
                WebkitTextFillColor: 'transparent',
                backgroundClip: 'text',
              }}
            >
              ⌨️ キーボードショートカット
            </h2>
            <button
              ref={closeButtonRef}
              onClick={onClose}
              className="p-2 rounded-lg transition-all duration-200 hover:bg-gray-200"
              aria-label="ヘルプを閉じる"
            >
              <svg
                className="w-6 h-6 text-gray-600"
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

          {/* ショートカット一覧 */}
          <div className="space-y-6">
            {Object.entries(groupedShortcuts).map(([category, items]) => (
              <div key={category}>
                <h3 className="text-lg font-semibold text-gray-800 mb-3">
                  {category}
                </h3>
                <div className="space-y-2">
                  {items.map((shortcut, index) => (
                    <div
                      key={`${category}-${index}`}
                      className="flex items-center justify-between p-3 rounded-lg bg-white/50 hover:bg-white/80 transition-colors"
                    >
                      <span className="text-gray-700">{shortcut.description}</span>
                      <div className="flex items-center space-x-1">
                        {shortcut.keys.map((key, i) => (
                          <React.Fragment key={i}>
                            {i > 0 && (
                              <span className="text-gray-400 mx-1">+</span>
                            )}
                            <kbd
                              className="px-3 py-1 text-sm font-mono font-semibold rounded"
                              style={{
                                background: 'linear-gradient(135deg, rgba(102, 126, 234, 0.15) 0%, rgba(118, 75, 162, 0.15) 100%)',
                                border: '1px solid rgba(102, 126, 234, 0.3)',
                                color: '#667eea',
                              }}
                            >
                              {key}
                            </kbd>
                          </React.Fragment>
                        ))}
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            ))}
          </div>

          {/* フッター */}
          <div className="mt-8 pt-6 border-t border-gray-300">
            <p className="text-sm text-gray-600 text-center">
              💡 ヒント: いつでも <kbd className="px-2 py-1 text-xs font-mono bg-gray-200 rounded">?</kbd> キーでこのヘルプを表示できます
            </p>
          </div>
        </div>
      </div>
    </>
  );
};
