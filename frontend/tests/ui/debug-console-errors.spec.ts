import { test, expect } from '@playwright/test';

test('Debug console errors on /updates page', async ({ page }) => {
  const consoleMessages: Array<{ type: string; text: string }> = [];
  const errors: string[] = [];

  // Capture all console messages
  page.on('console', (msg) => {
    consoleMessages.push({
      type: msg.type(),
      text: msg.text()
    });
    if (msg.type() === 'error') {
      errors.push(msg.text());
    }
  });

  // Capture page errors
  page.on('pageerror', (error) => {
    errors.push(`Page Error: ${error.message}`);
  });

  // Navigate to updates page
  await page.goto('/updates');
  await page.waitForLoadState('domcontentloaded');
  await page.waitForTimeout(3000); // Wait for any async rendering

  // Print all console messages
  console.log('\n=== All Console Messages ===');
  consoleMessages.forEach(msg => {
    console.log(`[${msg.type}] ${msg.text}`);
  });

  // Print errors
  console.log('\n=== Errors ===');
  if (errors.length === 0) {
    console.log('No errors detected');
  } else {
    errors.forEach(err => console.log(`ERROR: ${err}`));
  }

  // Check if React app mounted
  const rootElement = await page.locator('#root').count();
  console.log(`\n#root elements found: ${rootElement}`);

  const rootHTML = await page.locator('#root').innerHTML().catch(() => 'FAILED TO GET HTML');
  console.log(`\n#root innerHTML length: ${rootHTML.length}`);
  console.log(`#root innerHTML preview:\n${rootHTML.substring(0, 500)}`);

  // Check for main content
  const mainContent = await page.locator('main').count();
  console.log(`\nmain elements found: ${mainContent}`);

  const bodyText = await page.locator('body').textContent();
  console.log(`\nBody text content:\n${bodyText?.substring(0, 500) || 'EMPTY'}`);

  // Check network requests
  const failedRequests: string[] = [];
  page.on('requestfailed', (request) => {
    failedRequests.push(`${request.method()} ${request.url()} - ${request.failure()?.errorText}`);
  });

  await page.waitForTimeout(1000);

  console.log('\n=== Failed Network Requests ===');
  if (failedRequests.length === 0) {
    console.log('No failed requests');
  } else {
    failedRequests.forEach(req => console.log(req));
  }
});
