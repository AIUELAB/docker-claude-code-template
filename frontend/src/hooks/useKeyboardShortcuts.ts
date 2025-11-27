import { useEffect, useCallback } from 'react';

/**
 * キーボードショートカットフック
 * Phase 5: 高度なアクセシビリティ機能
 *
 * サポートされるショートカット:
 * - `/`: 検索フォーカス
 * - `?`: ショートカットヘルプ表示
 * - `Esc`: モーダル/ドロワー閉じる
 */

export interface KeyboardShortcut {
  key: string;
  ctrlKey?: boolean;
  shiftKey?: boolean;
  altKey?: boolean;
  metaKey?: boolean;
  action: () => void;
  description: string;
}

interface UseKeyboardShortcutsOptions {
  shortcuts: KeyboardShortcut[];
  enabled?: boolean;
}

export const useKeyboardShortcuts = ({
  shortcuts,
  enabled = true,
}: UseKeyboardShortcutsOptions) => {
  const handleKeyDown = useCallback(
    (event: KeyboardEvent) => {
      if (!enabled) return;

      // 入力フィールド内では無効化（検索フォーカスのみ許可）
      const target = event.target as HTMLElement;
      const isInputField =
        target.tagName === 'INPUT' ||
        target.tagName === 'TEXTAREA' ||
        target.contentEditable === 'true';

      // `/` キーは入力フィールド外でのみ有効
      if (isInputField && event.key !== 'Escape') {
        return;
      }

      for (const shortcut of shortcuts) {
        const ctrlMatch = shortcut.ctrlKey === undefined || shortcut.ctrlKey === event.ctrlKey;
        const shiftMatch = shortcut.shiftKey === undefined || shortcut.shiftKey === event.shiftKey;
        const altMatch = shortcut.altKey === undefined || shortcut.altKey === event.altKey;
        const metaMatch = shortcut.metaKey === undefined || shortcut.metaKey === event.metaKey;
        const keyMatch = shortcut.key === event.key;

        if (ctrlMatch && shiftMatch && altMatch && metaMatch && keyMatch) {
          event.preventDefault();
          shortcut.action();
          break;
        }
      }
    },
    [shortcuts, enabled]
  );

  useEffect(() => {
    if (!enabled) return;

    window.addEventListener('keydown', handleKeyDown);
    return () => window.removeEventListener('keydown', handleKeyDown);
  }, [handleKeyDown, enabled]);
};

/**
 * グローバルキーボードショートカット定義
 */
export const createGlobalShortcuts = (handlers: {
  onSearchFocus: () => void;
  onHelpToggle: () => void;
  onEscape: () => void;
}): KeyboardShortcut[] => [
  {
    key: '/',
    action: handlers.onSearchFocus,
    description: '検索フォーカス',
  },
  {
    key: '?',
    shiftKey: true,
    action: handlers.onHelpToggle,
    description: 'ショートカットヘルプ表示',
  },
  {
    key: 'Escape',
    action: handlers.onEscape,
    description: 'モーダル/ドロワーを閉じる',
  },
];
