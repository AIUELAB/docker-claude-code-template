import { test, expect } from '@playwright/test';

/**
 * ビジュアルリグレッションテスト
 *
 * 主要ページとコンポーネントのスクリーンショットを撮影し、
 * ベースラインと比較して視覚的な変更を検出します。
 */

test.describe('Visual Regression Tests', () => {
  // デスクトップビューポート
  test.use({ viewport: { width: 1280, height: 720 } });

  test.beforeEach(async ({ page }) => {
    // APIモックの設定（必要に応じて）
    await page.route('**/api/**', (route) => {
      route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({ status: 'ok' }),
      });
    });
  });

  test('Updates Dashboard - デスクトップ表示', async ({ page }) => {
    await page.goto('/updates');
    await page.waitForLoadState('networkidle');

    // ページ全体のスクリーンショット
    await expect(page).toHaveScreenshot('updates-dashboard-desktop.png', {
      fullPage: true,
      maxDiffPixels: 100, // 許容する差分ピクセル数
    });
  });

  test('Contributions Dashboard - デスクトップ表示', async ({ page }) => {
    await page.goto('/contributions');
    await page.waitForLoadState('networkidle');

    await expect(page).toHaveScreenshot('contributions-dashboard-desktop.png', {
      fullPage: true,
      maxDiffPixels: 100,
    });
  });

  test('Dashboard - デスクトップ表示', async ({ page }) => {
    await page.goto('/');
    await page.waitForLoadState('networkidle');

    await expect(page).toHaveScreenshot('main-dashboard-desktop.png', {
      fullPage: true,
      maxDiffPixels: 100,
    });
  });

  test('Updates Stats Widget - コンポーネント表示', async ({ page }) => {
    await page.goto('/updates');
    await page.waitForSelector('[data-testid="update-stats-widget"]');

    const widget = page.locator('[data-testid="update-stats-widget"]');
    await expect(widget).toHaveScreenshot('update-stats-widget.png', {
      maxDiffPixels: 50,
    });
  });

  test('Contribution Stats Widget - コンポーネント表示', async ({ page }) => {
    await page.goto('/contributions');
    await page.waitForSelector('[data-testid="contribution-stats-widget"]');

    const widget = page.locator('[data-testid="contribution-stats-widget"]');
    await expect(widget).toHaveScreenshot('contribution-stats-widget.png', {
      maxDiffPixels: 50,
    });
  });
});

test.describe('Visual Regression Tests - Mobile', () => {
  // モバイルビューポート
  test.use({ viewport: { width: 375, height: 667 } });

  test('Updates Dashboard - モバイル表示', async ({ page }) => {
    await page.goto('/updates');
    await page.waitForLoadState('networkidle');

    await expect(page).toHaveScreenshot('updates-dashboard-mobile.png', {
      fullPage: true,
      maxDiffPixels: 100,
    });
  });

  test('Contributions Dashboard - モバイル表示', async ({ page }) => {
    await page.goto('/contributions');
    await page.waitForLoadState('networkidle');

    await expect(page).toHaveScreenshot('contributions-dashboard-mobile.png', {
      fullPage: true,
      maxDiffPixels: 100,
    });
  });

  test('Dashboard - モバイル表示', async ({ page }) => {
    await page.goto('/');
    await page.waitForLoadState('networkidle');

    await expect(page).toHaveScreenshot('main-dashboard-mobile.png', {
      fullPage: true,
      maxDiffPixels: 100,
    });
  });
});

test.describe('Visual Regression Tests - Interactions', () => {
  test.use({ viewport: { width: 1280, height: 720 } });

  test('Updates Dashboard - リスト表示モード', async ({ page }) => {
    await page.goto('/updates');
    await page.waitForLoadState('networkidle');

    // リスト表示ボタンをクリック
    await page.click('[data-testid="view-mode-list"]');
    await page.waitForTimeout(500); // アニメーション待機

    await expect(page).toHaveScreenshot('updates-list-view.png', {
      fullPage: true,
      maxDiffPixels: 100,
    });
  });

  test('Updates Dashboard - タイムライン表示モード', async ({ page }) => {
    await page.goto('/updates');
    await page.waitForLoadState('networkidle');

    // タイムライン表示ボタンをクリック
    await page.click('[data-testid="view-mode-timeline"]');
    await page.waitForTimeout(500); // アニメーション待機

    await expect(page).toHaveScreenshot('updates-timeline-view.png', {
      fullPage: true,
      maxDiffPixels: 100,
    });
  });

  test('フィルター適用後の表示', async ({ page }) => {
    await page.goto('/updates');
    await page.waitForLoadState('networkidle');

    // 重要度フィルターを適用
    await page.selectOption('[data-testid="severity-filter"]', 'high');
    await page.waitForTimeout(500);

    await expect(page).toHaveScreenshot('updates-filtered-high.png', {
      fullPage: true,
      maxDiffPixels: 100,
    });
  });
});
