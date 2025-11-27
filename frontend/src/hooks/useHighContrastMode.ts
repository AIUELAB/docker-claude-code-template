import { useEffect, useState } from 'react';

/**
 * 高コントラストモードフック
 * Phase 5: 高度なアクセシビリティ機能
 *
 * WCAG 2.1 AA準拠:
 * - prefers-contrast: more/less/no-preference検出
 * - 動的なスタイル調整
 * - システム設定との連携
 *
 * 用途:
 * - 視覚障害ユーザー対応
 * - 屋外/明るい環境での視認性向上
 * - ユーザー設定の尊重
 */

export type ContrastPreference = 'no-preference' | 'more' | 'less' | 'custom';

interface UseHighContrastModeOptions {
  /**
   * カスタム高コントラストモード（手動設定）
   */
  customMode?: boolean;
}

export const useHighContrastMode = (options: UseHighContrastModeOptions = {}) => {
  const [contrastMode, setContrastMode] = useState<ContrastPreference>('no-preference');
  const [isHighContrast, setIsHighContrast] = useState(false);

  useEffect(() => {
    // カスタムモードが有効な場合
    if (options.customMode !== undefined) {
      setContrastMode('custom');
      setIsHighContrast(options.customMode);
      return;
    }

    // prefers-contrast: more をサポートしているか確認
    const moreQuery = window.matchMedia('(prefers-contrast: more)');
    const lessQuery = window.matchMedia('(prefers-contrast: less)');

    const updateContrastMode = () => {
      if (moreQuery.matches) {
        setContrastMode('more');
        setIsHighContrast(true);
      } else if (lessQuery.matches) {
        setContrastMode('less');
        setIsHighContrast(false);
      } else {
        setContrastMode('no-preference');
        setIsHighContrast(false);
      }
    };

    // 初期値を設定
    updateContrastMode();

    // Media Queryの変更を監視
    const moreListener = (e: MediaQueryListEvent) => {
      if (e.matches) {
        setContrastMode('more');
        setIsHighContrast(true);
      }
    };

    const lessListener = (e: MediaQueryListEvent) => {
      if (e.matches) {
        setContrastMode('less');
        setIsHighContrast(false);
      }
    };

    moreQuery.addEventListener('change', moreListener);
    lessQuery.addEventListener('change', lessListener);

    return () => {
      moreQuery.removeEventListener('change', moreListener);
      lessQuery.removeEventListener('change', lessListener);
    };
  }, [options.customMode]);

  return {
    /**
     * 現在のコントラスト設定
     */
    contrastMode,

    /**
     * 高コントラストモードが有効かどうか
     * (prefers-contrast: more または customMode: true)
     */
    isHighContrast,

    /**
     * 高コントラスト用のCSS classを取得
     */
    getContrastClass: () => (isHighContrast ? 'high-contrast-mode' : ''),

    /**
     * 高コントラスト用のinline styleを取得
     */
    getContrastStyles: (baseStyles: React.CSSProperties): React.CSSProperties => {
      if (!isHighContrast) return baseStyles;

      return {
        ...baseStyles,
        // ボーダーを強化
        borderWidth: '2px',
        borderColor: 'currentColor',
        // テキストコントラストを強化
        color: '#000000',
        // 背景を強化
        backgroundColor: '#FFFFFF',
        // フォーカスインジケータを強化
        outlineWidth: '3px',
        outlineColor: '#000000',
      };
    },
  };
};

/**
 * 高コントラストモード用のグローバルスタイル
 * index.cssまたはApp.tsxで使用
 */
export const getHighContrastGlobalStyles = () => `
  @media (prefers-contrast: more) {
    /* ボーダーと輪郭を強化 */
    * {
      border-width: 2px !important;
      outline-width: 3px !important;
    }

    /* フォーカスインジケータを強化 */
    *:focus {
      outline: 3px solid #000 !important;
      outline-offset: 2px !important;
    }

    /* テキストコントラストを強化 */
    body {
      color: #000 !important;
      background: #FFF !important;
    }

    /* リンクのコントラストを強化 */
    a {
      color: #0000EE !important;
      text-decoration: underline !important;
    }

    a:visited {
      color: #551A8B !important;
    }

    /* ボタンのコントラストを強化 */
    button, [role="button"] {
      border: 2px solid #000 !important;
      background: #FFF !important;
      color: #000 !important;
    }

    button:hover, [role="button"]:hover {
      background: #EEE !important;
    }

    /* 入力フィールドのコントラストを強化 */
    input, textarea, select {
      border: 2px solid #000 !important;
      background: #FFF !important;
      color: #000 !important;
    }

    /* カード/パネルのコントラストを強化 */
    [role="article"], [role="region"] {
      border: 2px solid #000 !important;
      background: #FFF !important;
    }

    /* Glassmorphism効果を無効化（視認性向上） */
    * {
      backdrop-filter: none !important;
      background-blend-mode: normal !important;
    }
  }

  /* 手動高コントラストクラス */
  .high-contrast-mode {
    border-width: 2px !important;
    outline-width: 3px !important;
  }

  .high-contrast-mode:focus {
    outline: 3px solid #000 !important;
    outline-offset: 2px !important;
  }
`;
