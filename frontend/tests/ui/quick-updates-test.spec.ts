import { test, expect } from '@playwright/test';

test('Updates page quick test', async ({ page }) => {
  await page.goto('/updates');
  await page.waitForLoadState('domcontentloaded');

  // Wait for React app
  await page.waitForSelector('#root', { timeout: 10000 });

  // Check page title
  const pageTitle = await page.getByRole('heading', { name: /リポジトリ更新履歴|Repository Updates/i }).count();
  console.log('Page title found:', pageTitle);

  // Check if page loads (either data or loading state)
  const hasContent = await page.locator('text=/データを読み込んでいます|リポジトリ更新履歴/i').count();
  console.log('Has content or loading:', hasContent);

  expect(hasContent).toBeGreaterThan(0);
});
