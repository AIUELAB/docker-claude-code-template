import { test } from '@playwright/test';

test('Take screenshot of /contributions page', async ({ page }) => {
  await page.goto('/contributions');
  await page.waitForLoadState('domcontentloaded');
  await page.waitForTimeout(3000); // Wait 3 seconds for any async rendering

  // Take screenshot
  await page.screenshot({
    path: '../logs/contributions-page-screenshot.png',
    fullPage: true
  });

  // Get page HTML
  const html = await page.content();
  console.log('Page HTML length:', html.length);
  console.log('Page URL:', page.url());

  // Get all text content
  const bodyText = await page.locator('body').textContent();
  console.log('Body text length:', bodyText?.length || 0);
  console.log('Body text preview:', bodyText?.substring(0, 500));
});
