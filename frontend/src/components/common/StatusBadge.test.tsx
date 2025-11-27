/**
 * StatusBadge コンポーネントのユニットテスト
 * Phase 7: テストカバレッジ拡充
 */

import { describe, it, expect } from 'vitest';
import { render, screen } from '@testing-library/react';
import { StatusBadge, type BadgeStatus } from './StatusBadge';

describe('StatusBadge', () => {
  describe('レンダリング', () => {
    it('onlineステータスで正しくレンダリングされる', () => {
      render(<StatusBadge status="online" />);
      expect(screen.getByText('ONLINE')).toBeInTheDocument();
    });

    it('offlineステータスで正しくレンダリングされる', () => {
      render(<StatusBadge status="offline" />);
      expect(screen.getByText('OFFLINE')).toBeInTheDocument();
    });

    it('loadingステータスで正しくレンダリングされる', () => {
      render(<StatusBadge status="loading" />);
      expect(screen.getByText('LOADING')).toBeInTheDocument();
    });

    it('カスタムテキストが表示される', () => {
      render(<StatusBadge status="success" text="完了しました" />);
      expect(screen.getByText('完了しました')).toBeInTheDocument();
      expect(screen.queryByText('SUCCESS')).not.toBeInTheDocument();
    });
  });

  describe('スタイリング', () => {
    it('onlineステータスで緑色のグラデーションが適用される', () => {
      const { container } = render(<StatusBadge status="online" />);
      const badge = container.firstChild as HTMLElement;
      expect(badge.className).toContain('bg-gradient-to-r');
      expect(badge.className).toContain('from-green-500');
    });

    it('errorステータスで赤色のグラデーションが適用される', () => {
      const { container } = render(<StatusBadge status="error" />);
      const badge = container.firstChild as HTMLElement;
      expect(badge.className).toContain('from-red-500');
    });

    it('pulse=falseでアニメーションが無効になる', () => {
      const { container } = render(<StatusBadge status="online" pulse={false} />);
      const badge = container.firstChild as HTMLElement;
      expect(badge.className).not.toContain('pulse-animation');
    });

    it('カスタムclassNameが適用される', () => {
      const { container } = render(<StatusBadge status="success" className="custom-class" />);
      const badge = container.firstChild as HTMLElement;
      expect(badge.className).toContain('custom-class');
    });
  });

  describe('すべてのステータスタイプ', () => {
    const statuses: BadgeStatus[] = ['online', 'offline', 'loading', 'success', 'warning', 'error'];

    statuses.forEach((status) => {
      it(`${status}ステータスでエラーなくレンダリングされる`, () => {
        expect(() => render(<StatusBadge status={status} />)).not.toThrow();
      });
    });
  });

  describe('アクセシビリティ', () => {
    it('ステータスインジケーターが表示される', () => {
      const { container } = render(<StatusBadge status="online" />);
      // ステータスインジケーター（白い丸）が存在することを確認
      const indicators = container.querySelectorAll('.bg-white');
      expect(indicators.length).toBeGreaterThan(0);
    });
  });
});
