import React from 'react';

/**
 * Skip to Main Content Link
 * WCAG 2.1 Success Criterion 2.4.1 (Bypass Blocks) - Level A
 *
 * キーボードユーザーが繰り返されるナビゲーションをスキップして
 * メインコンテンツに直接移動できるようにするリンク
 */

interface SkipLinkProps {
  href?: string;
  children?: React.ReactNode;
}

export const SkipLink: React.FC<SkipLinkProps> = ({
  href = '#main-content',
  children = 'メインコンテンツへスキップ',
}) => {
  return (
    <a
      href={href}
      className="skip-link"
      style={{
        position: 'absolute',
        left: '-9999px',
        zIndex: 9999,
        padding: '1rem 1.5rem',
        background: 'linear-gradient(135deg, rgba(234, 179, 8, 0.95) 0%, rgba(253, 224, 71, 0.95) 100%)',
        backdropFilter: 'blur(20px)',
        color: '#1a1a1a',
        fontWeight: 'bold',
        fontSize: '1.125rem',
        textDecoration: 'none',
        borderRadius: '0.5rem',
        border: '2px solid rgba(255, 255, 255, 0.6)',
        boxShadow: '0 8px 32px 0 rgba(31, 38, 135, 0.37)',
        transition: 'all 0.2s ease-in-out',
      }}
      onFocus={(e) => {
        // フォーカス時に画面内に表示
        e.currentTarget.style.left = '1rem';
        e.currentTarget.style.top = '1rem';
      }}
      onBlur={(e) => {
        // フォーカスを失ったら画面外に移動
        e.currentTarget.style.left = '-9999px';
      }}
      onClick={(e) => {
        e.preventDefault();
        const target = document.querySelector(href);
        if (target instanceof HTMLElement) {
          target.focus();
          target.scrollIntoView({ behavior: 'smooth', block: 'start' });
        }
      }}
    >
      {children}
    </a>
  );
};
