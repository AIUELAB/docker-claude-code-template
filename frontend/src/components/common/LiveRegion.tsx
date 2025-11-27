import React, { useEffect, useState } from 'react';

/**
 * ライブリージョンコンポーネント
 * Phase 5: 高度なアクセシビリティ機能
 *
 * WCAG 2.1 AA準拠:
 * - aria-live="polite" または "assertive"
 * - aria-atomic="true" - 全体を読み上げ
 * - role="status" または "alert"
 *
 * 用途:
 * - フィルタ適用結果の通知
 * - データ読み込み完了の通知
 * - エラーメッセージの通知
 */

export type LiveRegionPriority = 'polite' | 'assertive';
export type LiveRegionRole = 'status' | 'alert' | 'log';

interface LiveRegionProps {
  /**
   * 通知メッセージ
   */
  message: string;

  /**
   * 優先度
   * - polite: 現在の読み上げが終わってから通知（デフォルト）
   * - assertive: すぐに読み上げを中断して通知
   */
  priority?: LiveRegionPriority;

  /**
   * ロール
   * - status: ステータス更新（デフォルト）
   * - alert: 警告・エラー
   * - log: ログメッセージ
   */
  role?: LiveRegionRole;

  /**
   * 表示時間（ミリ秒）
   * - 0: 自動クリアしない
   * - > 0: 指定時間後に自動クリア
   */
  clearAfter?: number;

  /**
   * クリア時のコールバック
   */
  onClear?: () => void;
}

export const LiveRegion: React.FC<LiveRegionProps> = ({
  message,
  priority = 'polite',
  role = 'status',
  clearAfter = 3000,
  onClear,
}) => {
  const [displayMessage, setDisplayMessage] = useState(message);

  useEffect(() => {
    setDisplayMessage(message);

    if (clearAfter > 0 && message) {
      const timer = setTimeout(() => {
        setDisplayMessage('');
        onClear?.();
      }, clearAfter);

      return () => clearTimeout(timer);
    }
  }, [message, clearAfter, onClear]);

  return (
    <div
      role={role}
      aria-live={priority}
      aria-atomic="true"
      className="sr-only"
    >
      {displayMessage}
    </div>
  );
};

/**
 * スクリーンリーダー専用テキスト（視覚的に非表示）
 */
export const VisuallyHidden: React.FC<{ children: React.ReactNode }> = ({ children }) => {
  return (
    <span className="sr-only">
      {children}
    </span>
  );
};

/**
 * ライブリージョンフック
 * コンポーネント内で簡単にライブリージョンを使用できる
 */
export const useLiveRegion = () => {
  const [message, setMessage] = useState('');
  const [priority, setPriority] = useState<LiveRegionPriority>('polite');
  const [role, setRole] = useState<LiveRegionRole>('status');

  const announce = React.useCallback((
    text: string,
    options?: {
      priority?: LiveRegionPriority;
      role?: LiveRegionRole;
    }
  ) => {
    setMessage(text);
    if (options?.priority) setPriority(options.priority);
    if (options?.role) setRole(options.role);
  }, []);

  const clear = React.useCallback(() => {
    setMessage('');
  }, []);

  return {
    message,
    priority,
    role,
    announce,
    clear,
    LiveRegionComponent: (
      <LiveRegion
        message={message}
        priority={priority}
        role={role}
        onClear={clear}
      />
    ),
  };
};
