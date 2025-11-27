import { test, expect } from '@playwright/test';

test('Debug screenshot', async ({ page }) => {
  await page.goto('/');
  await page.waitForLoadState('domcontentloaded');
  await page.waitForSelector('text=/Tech Auto-Adopter/i');

  // Take screenshot
  await page.screenshot({ path: '../logs/debug-screenshot.png', fullPage: true });

  // Get page HTML
  const html = await page.content();
  console.log('Page HTML length:', html.length);

  // Find all links
  const links = await page.locator('a').all();
  console.log('Number of <a> tags found:', links.length);

  for (const link of links) {
    const href = await link.getAttribute('href');
    const text = await link.textContent();
    console.log(`Link: href="${href}" text="${text}"`);
  }

  // Check for sidebar
  const sidebar = await page.locator('aside').count();
  console.log('Sidebars found:', sidebar);

  // Check for navigation
  const nav = await page.locator('nav').count();
  console.log('Nav elements found:', nav);

  // Check for buttons
  const buttons = await page.locator('button').all();
  console.log('Buttons found:', buttons.length);

  // Check for Tech Auto-Adopter text
  const appTitle = await page.locator('text=/Tech Auto-Adopter/i').all();
  console.log('Tech Auto-Adopter titles found:', appTitle.length);

  // Check if React app mounted
  const root = await page.locator('#root').count();
  console.log('Root div found:', root);

  // Get root innerHTML length
  if (root > 0) {
    const rootHTML = await page.locator('#root').innerHTML();
    console.log('Root innerHTML length:', rootHTML.length);
    console.log('Root innerHTML preview:', rootHTML.substring(0, 500));
  }
});
