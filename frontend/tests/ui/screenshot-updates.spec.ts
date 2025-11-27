import { test } from '@playwright/test';

test('Take screenshot of /updates page', async ({ page }) => {
  await page.goto('/updates');
  await page.waitForLoadState('domcontentloaded');
  await page.waitForTimeout(3000); // Wait 3 seconds for any async rendering

  // Take screenshot
  await page.screenshot({
    path: '../logs/updates-page-screenshot.png',
    fullPage: true
  });

  // Get page HTML
  const html = await page.content();
  console.log('Page HTML length:', html.length);
  console.log('Page URL:', page.url());

  // Check console errors
  const consoleMessages: string[] = [];
  page.on('console', (msg) => {
    if (msg.type() === 'error') {
      consoleMessages.push(msg.text());
    }
  });

  // Get all text content
  const bodyText = await page.locator('body').textContent();
  console.log('Body text length:', bodyText?.length || 0);
  console.log('Body text preview:', bodyText?.substring(0, 500));

  if (consoleMessages.length > 0) {
    console.log('Console errors:', consoleMessages);
  }
});
