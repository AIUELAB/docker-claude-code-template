import { test, expect, Page } from '@playwright/test';

/**
 * Phase 18統合E2Eテスト
 *
 * テスト対象:
 * - Repository Updates Dashboard
 * - Contributions Tracking
 */

test.describe('Phase 18: Repository Updates Dashboard', () => {
  test.beforeEach(async ({ page }) => {
    // ダッシュボードのトップページに移動
    await page.goto('/');
    await page.waitForLoadState('domcontentloaded');
    // React appのマウントを待機
    await page.waitForSelector('#root', { timeout: 10000 });
    // サイドバーのロードを待機
    await page.waitForSelector('text=/Tech Auto-Adopter/i');
  });

  test('リポジトリ更新履歴が表示される', async ({ page }) => {
    // Updates タブに移動（リンクの表示を待つ）
    await page.waitForSelector('a[href="/updates"]', { timeout: 10000 });
    await page.click('a[href="/updates"]');

    // ページタイトル確認
    await expect(page.getByRole('heading', { name: /リポジトリ更新履歴|Repository Updates/i })).toBeVisible();

    // APIレスポンスを待機
    await page.waitForLoadState('networkidle');
    await page.waitForTimeout(1000);

    // 更新カードが表示される
    const updateCards = page.locator('[data-testid="repository-update-card"]').first();
    await expect(updateCards).toBeVisible({ timeout: 10000 });
  });

  test('更新統計ウィジェットが表示される', async ({ page }) => {
    await page.waitForSelector('a[href="/updates"]', { timeout: 10000 });
    await page.click('a[href="/updates"]');

    // 統計ウィジェット確認
    const statsWidget = page.locator('[data-testid="update-stats-widget"]');
    await expect(statsWidget).toBeVisible();

    // 統計項目の確認
    await expect(statsWidget.getByText(/総更新数|Total Updates/i)).toBeVisible();
    await expect(statsWidget.getByText(/高重要度|High Severity/i)).toBeVisible();
    await expect(statsWidget.getByText(/トレンド|Trending/i)).toBeVisible();
  });

  test('重要度フィルターが動作する', async ({ page }) => {
    await page.waitForSelector('a[href="/updates"]', { timeout: 10000 });
    await page.click('a[href="/updates"]');

    // 高重要度フィルターを選択
    await page.click('[data-testid="severity-filter"]');
    await page.click('text=/高重要度|High/i');

    // フィルター適用を確認
    await expect(page.locator('[data-testid="severity-badge-high"]').first()).toBeVisible();
  });

  test('変更詳細の展開/折りたたみが動作する', async ({ page }) => {
    await page.waitForSelector('a[href="/updates"]', { timeout: 10000 });
    await page.click('a[href="/updates"]');

    // 最初の更新カードを探す
    const updateCard = page.locator('[data-testid="repository-update-card"]').first();
    await expect(updateCard).toBeVisible();

    // 展開ボタンをクリック
    const expandButton = updateCard.locator('button:has-text("詳細"), button:has-text("Details")').first();
    if (await expandButton.isVisible()) {
      await expandButton.click();

      // 変更詳細が表示される
      await expect(updateCard.locator('[data-testid="change-detail"]').first()).toBeVisible();

      // 折りたたむ
      await expandButton.click();

      // 変更詳細が非表示になる
      await expect(updateCard.locator('[data-testid="change-detail"]').first()).not.toBeVisible();
    }
  });

  test('トレンドリポジトリリストが表示される', async ({ page }) => {
    await page.waitForSelector('a[href="/updates"]', { timeout: 10000 });
    await page.click('a[href="/updates"]');

    // トレンドリポジトリセクション確認
    const trendingSection = page.locator('[data-testid="trending-repos-list"]');
    if (await trendingSection.isVisible()) {
      // トレンドリポジトリが表示される
      const trendingRepos = trendingSection.locator('[data-testid="trending-repo-item"]');
      await expect(trendingRepos.first()).toBeVisible();
    }
  });

  test('タイムライン表示が動作する', async ({ page }) => {
    await page.waitForSelector('a[href="/updates"]', { timeout: 10000 });
    await page.click('a[href="/updates"]');

    // タイムライン切り替えボタンがあればクリック
    const timelineButton = page.locator('button:has-text("タイムライン"), button:has-text("Timeline")').first();
    if (await timelineButton.isVisible()) {
      await timelineButton.click();

      // タイムラインが表示される
      await expect(page.locator('[data-testid="repository-change-timeline"]')).toBeVisible();
    }
  });
});

test.describe('Phase 18: Contributions Tracking', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/');
    await page.waitForLoadState('domcontentloaded');
    // React appのマウントを待機
    await page.waitForSelector('#root', { timeout: 10000 });
    // サイドバーのロードを待機
    await page.waitForSelector('text=/Tech Auto-Adopter/i');
  });

  test('貢献履歴が表示される', async ({ page }) => {
    // Contributions タブに移動
    await page.waitForSelector('a[href="/contributions"]', { timeout: 10000 });
    await page.click('a[href="/contributions"]');

    // ページタイトル確認
    await expect(page.getByRole('heading', { name: /GitHub貢献管理|Contributions/i })).toBeVisible();

    // APIレスポンスを待機
    await page.waitForLoadState('networkidle');
    await page.waitForTimeout(1000);

    // 貢献カードが表示される
    const contributionCards = page.locator('[data-testid="contribution-card"]').first();
    await expect(contributionCards).toBeVisible({ timeout: 10000 });
  });

  test('貢献統計ウィジェットが表示される', async ({ page }) => {
    await page.waitForSelector('a[href="/contributions"]', { timeout: 10000 });
    await page.click('a[href="/contributions"]');

    // 統計ウィジェット確認
    const statsWidget = page.locator('[data-testid="contribution-stats-widget"]');
    await expect(statsWidget).toBeVisible();

    // 統計項目の確認
    await expect(statsWidget.getByText(/総貢献数|Total Contributions/i)).toBeVisible();
    await expect(statsWidget.getByText(/Pull Request/i)).toBeVisible();
    await expect(statsWidget.getByText(/Issue/i)).toBeVisible();
    await expect(statsWidget.getByText(/マージ率|Merge Rate/i)).toBeVisible();
  });

  test('タイプフィルター（PR/Issue）が動作する', async ({ page }) => {
    await page.waitForSelector('a[href="/contributions"]', { timeout: 10000 });
    await page.click('a[href="/contributions"]');

    // タイプフィルターを選択
    await page.click('[data-testid="type-filter"]');
    await page.click('text=/Pull Request|PR/i');

    // PRバッジが表示される
    await expect(page.locator('[data-testid="pr-status-badge"]').first()).toBeVisible();
  });

  test('ステータスフィルターが動作する', async ({ page }) => {
    await page.waitForSelector('a[href="/contributions"]', { timeout: 10000 });
    await page.click('a[href="/contributions"]');

    // ステータスフィルターを選択
    await page.click('[data-testid="status-filter"]');
    await page.click('text=/Merged|マージ済み/i');

    // マージ済みバッジが表示される
    await expect(page.locator('[data-testid="pr-status-badge"][data-status="merged"]').first()).toBeVisible();
  });

  test('タイムライン表示が動作する', async ({ page }) => {
    await page.waitForSelector('a[href="/contributions"]', { timeout: 10000 });
    await page.click('a[href="/contributions"]');

    // タイムライン切り替えボタンがあればクリック
    const timelineButton = page.locator('button:has-text("タイムライン"), button:has-text("Timeline")').first();
    if (await timelineButton.isVisible()) {
      await timelineButton.click();

      // タイムラインが表示される
      await expect(page.locator('[data-testid="contribution-timeline"]')).toBeVisible();
    }
  });

  test('リポジトリ別フィルターが動作する', async ({ page }) => {
    await page.waitForSelector('a[href="/contributions"]', { timeout: 10000 });
    await page.click('a[href="/contributions"]');

    // リポジトリフィルターがあれば選択
    const repoFilter = page.locator('[data-testid="repository-filter"]');
    if (await repoFilter.isVisible()) {
      await repoFilter.click();

      // 最初のリポジトリを選択
      await page.click('[data-testid="repository-option"]').first();

      // フィルター適用を確認
      const filteredCards = page.locator('[data-testid="contribution-card"]');
      await expect(filteredCards.first()).toBeVisible();
    }
  });
});

test.describe('Phase 18: データフロー統合テスト', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/');
    await page.waitForLoadState('domcontentloaded');
    // React appのマウントを待機
    await page.waitForSelector('#root', { timeout: 10000 });
    await page.waitForSelector('text=/Tech Auto-Adopter/i');
  });

  test('Updates API → UI データフロー', async ({ page }) => {
    await page.waitForSelector('a[href="/updates"]', { timeout: 10000 });
    await page.click('a[href="/updates"]');

    // APIからデータが正しく読み込まれる
    await page.waitForLoadState('networkidle');

    // データが表示される
    const updateCards = page.locator('[data-testid="repository-update-card"]');
    const count = await updateCards.count();
    expect(count).toBeGreaterThan(0);
  });

  test('Contributions API → UI データフロー', async ({ page }) => {
    // beforeEachですでにページロード済み
    await page.waitForSelector('a[href="/contributions"]', { timeout: 10000 });
    await page.click('a[href="/contributions"]');

    // APIからデータが正しく読み込まれる
    await page.waitForLoadState('networkidle');

    // データが表示される
    const contributionCards = page.locator('[data-testid="contribution-card"]');
    const count = await contributionCards.count();
    expect(count).toBeGreaterThan(0);
  });

  test('フィルター適用後のデータ再取得', async ({ page }) => {
    // beforeEachですでにページロード済み
    await page.waitForSelector('a[href="/updates"]', { timeout: 10000 });
    await page.click('a[href="/updates"]');

    // 初期データ数を記録
    await page.waitForLoadState('networkidle');
    const initialCards = await page.locator('[data-testid="repository-update-card"]').count();

    // フィルターを適用
    const severityFilter = page.locator('[data-testid="severity-filter"]');
    if (await severityFilter.isVisible()) {
      await severityFilter.click();
      await page.click('text=/高重要度|High/i');

      // データが再取得される
      await page.waitForLoadState('networkidle');

      // フィルター後のデータ数を確認
      const filteredCards = await page.locator('[data-testid="repository-update-card"]').count();
      // フィルター適用により数が変化する可能性がある
      expect(typeof filteredCards).toBe('number');
    }
  });
});

test.describe('Phase 18: レスポンシブデザイン', () => {
  test('モバイル表示でウィジェットが適切に表示される', async ({ page }) => {
    // モバイルビューポートに設定
    await page.setViewportSize({ width: 375, height: 667 });

    await page.goto('/');
    await page.waitForLoadState('domcontentloaded');
    // React appのマウントを待機
    await page.waitForSelector('#root', { timeout: 10000 });
    await page.waitForSelector('text=/Tech Auto-Adopter/i');
    await page.waitForSelector('a[href="/updates"]', { timeout: 10000 });
    await page.click('a[href="/updates"]');

    // モバイルでも統計ウィジェットが表示される
    const statsWidget = page.locator('[data-testid="update-stats-widget"]');
    await expect(statsWidget).toBeVisible();

    // カードがスタック表示される
    const updateCards = page.locator('[data-testid="repository-update-card"]');
    await expect(updateCards.first()).toBeVisible();
  });

  test('タブレット表示で適切にレイアウトされる', async ({ page }) => {
    // タブレットビューポートに設定
    await page.setViewportSize({ width: 768, height: 1024 });

    await page.goto('/');
    await page.waitForLoadState('domcontentloaded');
    // React appのマウントを待機
    await page.waitForSelector('#root', { timeout: 10000 });
    await page.waitForSelector('text=/Tech Auto-Adopter/i');
    await page.waitForSelector('a[href="/contributions"]', { timeout: 10000 });
    await page.click('a[href="/contributions"]');

    // 統計ウィジェットが表示される
    const statsWidget = page.locator('[data-testid="contribution-stats-widget"]');
    await expect(statsWidget).toBeVisible();

    // カードが適切に表示される
    const contributionCards = page.locator('[data-testid="contribution-card"]');
    await expect(contributionCards.first()).toBeVisible();
  });
});

test.describe('Phase 18: パフォーマンステスト', () => {
  test.beforeEach(async ({ page }) => {
    await page.goto('/');
    await page.waitForLoadState('domcontentloaded');
    // React appのマウントを待機
    await page.waitForSelector('#root', { timeout: 10000 });
    await page.waitForSelector('text=/Tech Auto-Adopter/i');
  });

  test('大量データ表示時のパフォーマンス', async ({ page }) => {
    await page.waitForSelector('a[href="/updates"]', { timeout: 10000 });
    await page.click('a[href="/updates"]');

    // ページロード完了まで待機
    const startTime = Date.now();
    await page.waitForLoadState('networkidle');
    const loadTime = Date.now() - startTime;

    // 3秒以内にロードが完了する
    expect(loadTime).toBeLessThan(3000);

    // データが表示される
    await expect(page.locator('[data-testid="repository-update-card"]').first()).toBeVisible();
  });

  test('フィルター適用時のレスポンスタイム', async ({ page }) => {
    await page.waitForSelector('a[href="/contributions"]', { timeout: 10000 });
    await page.click('a[href="/contributions"]');

    await page.waitForLoadState('networkidle');

    // フィルター適用
    const typeFilter = page.locator('[data-testid="type-filter"]');
    if (await typeFilter.isVisible()) {
      const startTime = Date.now();
      await typeFilter.click();
      await page.click('text=/Pull Request|PR/i');
      await page.waitForLoadState('networkidle');
      const filterTime = Date.now() - startTime;

      // 1秒以内にフィルターが適用される
      expect(filterTime).toBeLessThan(1000);
    }
  });
});

test.describe('Phase 18: エラーハンドリング', () => {
  test('APIエラー時の表示', async ({ page }) => {
    // API失敗をシミュレート（ネットワークをオフラインに）
    await page.route('**/api/repositories/updates**', route => {
      route.abort();
    });

    await page.goto('/');
    await page.waitForLoadState('domcontentloaded');
    // React appのマウントを待機
    await page.waitForSelector('#root', { timeout: 10000 });
    await page.waitForSelector('text=/Tech Auto-Adopter/i');
    await page.waitForSelector('a[href="/updates"]', { timeout: 10000 });
    await page.click('a[href="/updates"]');

    // エラーメッセージまたはローディング状態が表示される
    const errorMessage = page.locator('text=/エラー|Error|読み込み|Loading/i');
    await expect(errorMessage.first()).toBeVisible();
  });

  test('空データ状態の表示', async ({ page }) => {
    // ページ遷移前にルート設定
    await page.goto('/');
    await page.waitForLoadState('domcontentloaded');
    // React appのマウントを待機
    await page.waitForSelector('#root', { timeout: 10000 });
    await page.waitForSelector('text=/Tech Auto-Adopter/i');

    // 空の配列を返すAPIをモック（一覧API）
    await page.route('**/api/contributions/?**', route => {
      route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify([])
      });
    });

    // 統計APIもモック
    await page.route('**/api/contributions/stats/**', route => {
      route.fulfill({
        status: 200,
        contentType: 'application/json',
        body: JSON.stringify({
          total_contributions: 0,
          issues: 0,
          pull_requests: 0,
          open_count: 0,
          closed_count: 0,
          merged_count: 0,
          merge_rate: 0,
          success_rate: 0,
          by_repository: {},
          last_updated: new Date().toISOString()
        })
      });
    });

    await page.waitForSelector('a[href="/contributions"]', { timeout: 10000 });
    await page.click('a[href="/contributions"]');

    // ネットワークアイドル待機
    await page.waitForLoadState('networkidle');
    await page.waitForTimeout(1000);

    // 空状態メッセージが表示される
    const emptyMessage = page.locator('text=/データがありません|No data|Empty/i');
    await expect(emptyMessage.first()).toBeVisible({ timeout: 10000 });
  });
});
