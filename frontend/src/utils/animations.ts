/**
 * Tech Auto-Adopter Dashboard v2 アニメーションシステム
 * 統一されたアニメーションバリアント、イージング、トランジション定義
 */

import { theme } from '../config/theme';

/**
 * Framer Motion用アニメーションバリアント
 */
export const animations = {
  // フェードイン
  fadeIn: {
    initial: { opacity: 0 },
    animate: { opacity: 1 },
    exit: { opacity: 0 },
    transition: {
      duration: 0.3,
      ease: 'easeOut',
    },
  },

  // フェードインアップ（下から上へ）
  fadeInUp: {
    initial: { opacity: 0, y: 20 },
    animate: { opacity: 1, y: 0 },
    exit: { opacity: 0, y: 20 },
    transition: {
      duration: 0.4,
      ease: 'easeOut',
    },
  },

  // フェードインダウン（上から下へ）
  fadeInDown: {
    initial: { opacity: 0, y: -20 },
    animate: { opacity: 1, y: 0 },
    exit: { opacity: 0, y: -20 },
    transition: {
      duration: 0.4,
      ease: 'easeOut',
    },
  },

  // フェードインレフト（右から左へ）
  fadeInLeft: {
    initial: { opacity: 0, x: 20 },
    animate: { opacity: 1, x: 0 },
    exit: { opacity: 0, x: 20 },
    transition: {
      duration: 0.4,
      ease: 'easeOut',
    },
  },

  // フェードインライト（左から右へ）
  fadeInRight: {
    initial: { opacity: 0, x: -20 },
    animate: { opacity: 1, x: 0 },
    exit: { opacity: 0, x: -20 },
    transition: {
      duration: 0.4,
      ease: 'easeOut',
    },
  },

  // スケールイン（拡大）
  scaleIn: {
    initial: { opacity: 0, scale: 0.9 },
    animate: { opacity: 1, scale: 1 },
    exit: { opacity: 0, scale: 0.9 },
    transition: {
      duration: 0.3,
      ease: 'easeOut',
    },
  },

  // スケールアウト（縮小）
  scaleOut: {
    initial: { opacity: 1, scale: 1 },
    animate: { opacity: 0, scale: 0.9 },
    exit: { opacity: 0, scale: 0.9 },
    transition: {
      duration: 0.3,
      ease: 'easeIn',
    },
  },

  // ホバーエフェクト（浮き上がり）
  hoverLift: {
    rest: { y: 0, scale: 1 },
    hover: {
      y: -4,
      scale: 1.02,
      transition: {
        duration: 0.2,
        ease: 'easeOut',
      },
    },
  },

  // ホバーエフェクト（拡大）
  hoverScale: {
    rest: { scale: 1 },
    hover: {
      scale: 1.05,
      transition: {
        duration: 0.2,
        ease: 'easeOut',
      },
    },
  },

  // ホバーエフェクト（グロー）
  hoverGlow: {
    rest: {
      boxShadow: '0 0 0 rgba(102, 126, 234, 0)',
    },
    hover: {
      boxShadow: '0 0 20px rgba(102, 126, 234, 0.5)',
      transition: {
        duration: 0.3,
        ease: 'easeOut',
      },
    },
  },

  // パルスアニメーション（心拍）
  pulse: {
    animate: {
      scale: [1, 1.05, 1],
      opacity: [1, 0.9, 1],
      transition: {
        duration: 2,
        repeat: Infinity,
        ease: 'easeInOut',
      },
    },
  },

  // スピンアニメーション（回転）
  spin: {
    animate: {
      rotate: 360,
      transition: {
        duration: 1,
        repeat: Infinity,
        ease: 'linear',
      },
    },
  },

  // バウンスアニメーション
  bounce: {
    animate: {
      y: [0, -10, 0],
      transition: {
        duration: 0.6,
        repeat: Infinity,
        ease: 'easeInOut',
      },
    },
  },

  // スタッガー子要素（順次表示）
  staggerChildren: {
    animate: {
      transition: {
        staggerChildren: 0.1,
        delayChildren: 0.1,
      },
    },
  },

  // スタッガー子アイテム
  staggerItem: {
    initial: { opacity: 0, y: 20 },
    animate: { opacity: 1, y: 0 },
    transition: {
      duration: 0.4,
      ease: 'easeOut',
    },
  },

  // ローディングスピナー
  loadingSpinner: {
    animate: {
      rotate: 360,
      transition: {
        duration: 1,
        repeat: Infinity,
        ease: 'linear',
      },
    },
  },

  // シマーエフェクト（スケルトンスクリーン）
  shimmer: {
    animate: {
      backgroundPosition: ['200% 0', '-200% 0'],
      transition: {
        duration: 2,
        repeat: Infinity,
        ease: 'linear',
      },
    },
  },

  // スライドイン（左から）
  slideInLeft: {
    initial: { x: '-100%', opacity: 0 },
    animate: { x: 0, opacity: 1 },
    exit: { x: '-100%', opacity: 0 },
    transition: {
      duration: 0.4,
      ease: 'easeOut',
    },
  },

  // スライドイン（右から）
  slideInRight: {
    initial: { x: '100%', opacity: 0 },
    animate: { x: 0, opacity: 1 },
    exit: { x: '100%', opacity: 0 },
    transition: {
      duration: 0.4,
      ease: 'easeOut',
    },
  },

  // アコーディオン展開
  accordion: {
    collapsed: {
      height: 0,
      opacity: 0,
      transition: {
        duration: 0.3,
        ease: 'easeInOut',
      },
    },
    expanded: {
      height: 'auto',
      opacity: 1,
      transition: {
        duration: 0.3,
        ease: 'easeInOut',
      },
    },
  },
};

/**
 * CSSトランジション文字列生成
 */
export const transition = {
  // 全プロパティ
  all: (duration = 300) => `all ${duration}ms cubic-bezier(0.4, 0, 0.2, 1)`,

  // 個別プロパティ
  opacity: (duration = 300) => `opacity ${duration}ms cubic-bezier(0.4, 0, 0.2, 1)`,
  transform: (duration = 300) => `transform ${duration}ms cubic-bezier(0.4, 0, 0.2, 1)`,
  color: (duration = 300) => `color ${duration}ms cubic-bezier(0.4, 0, 0.2, 1)`,
  background: (duration = 300) => `background ${duration}ms cubic-bezier(0.4, 0, 0.2, 1)`,
  boxShadow: (duration = 300) => `box-shadow ${duration}ms cubic-bezier(0.4, 0, 0.2, 1)`,
  border: (duration = 300) => `border ${duration}ms cubic-bezier(0.4, 0, 0.2, 1)`,

  // 複数プロパティ
  multiple: (properties: string[], duration = 300) =>
    properties.map((prop) => `${prop} ${duration}ms cubic-bezier(0.4, 0, 0.2, 1)`).join(', '),
};

/**
 * CSS Keyframesアニメーション
 */
export const keyframes = {
  // グラデーションアニメーション
  gradientShift: `
    @keyframes gradient-shift {
      0% { background-position: 0% 50%; }
      50% { background-position: 100% 50%; }
      100% { background-position: 0% 50%; }
    }
  `,

  // パルス
  pulse: `
    @keyframes pulse {
      0%, 100% { opacity: 1; transform: scale(1); }
      50% { opacity: 0.9; transform: scale(1.05); }
    }
  `,

  // フェードイン
  fadeIn: `
    @keyframes fade-in {
      from { opacity: 0; }
      to { opacity: 1; }
    }
  `,

  // スライドインアップ
  slideInUp: `
    @keyframes slide-in-up {
      from { opacity: 0; transform: translateY(20px); }
      to { opacity: 1; transform: translateY(0); }
    }
  `,

  // シマー
  shimmer: `
    @keyframes shimmer {
      0% { background-position: -1000px 0; }
      100% { background-position: 1000px 0; }
    }
  `,

  // スピン
  spin: `
    @keyframes spin {
      from { transform: rotate(0deg); }
      to { transform: rotate(360deg); }
    }
  `,
};

/**
 * ユーティリティ関数: delay計算（stagger用）
 */
export const getStaggerDelay = (index: number, baseDelay = 100) => {
  return index * baseDelay;
};

/**
 * ユーティリティ関数: spring設定
 */
export const spring = {
  soft: { type: 'spring', stiffness: 100, damping: 15 },
  medium: { type: 'spring', stiffness: 200, damping: 20 },
  hard: { type: 'spring', stiffness: 300, damping: 25 },
  bouncy: { type: 'spring', stiffness: 400, damping: 10 },
};

export default animations;
