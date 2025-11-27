import { test, expect } from '@playwright/test';

test.describe('Tech Auto-Adopter UI smoke test', () => {
  test('dashboard shell renders', async ({ page }) => {
    await page.goto('/');
    await page.waitForLoadState('domcontentloaded');
    await expect(page).toHaveTitle(/Tech Auto-Adopter/i);

    // Wait for React app to mount
    await page.waitForSelector('#root', { timeout: 10000 });

    // Check that sidebar with "Tech Auto-Adopter" title is visible
    await expect(page.locator('text=/Tech Auto-Adopter/i').first()).toBeVisible();

    // Check that we're redirected to /repositories
    await expect(page).toHaveURL('/repositories');
  });
});
