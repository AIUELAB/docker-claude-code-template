import { test, expect } from '@playwright/test';

test('Detailed navigation debug', async ({ page }) => {
  await page.goto('/');
  await page.waitForLoadState('domcontentloaded');

  // Wait for React app to mount
  await page.waitForSelector('#root', { timeout: 10000 });
  await page.waitForSelector('text=/Tech Auto-Adopter/i');

  console.log('=== サイドバー調査 ===');
  const sidebar = await page.locator('aside').first();
  const sidebarHTML = await sidebar.innerHTML();
  console.log('Sidebar HTML length:', sidebarHTML.length);

  console.log('\n=== nav要素内のリンク ===');
  const navLinks = await page.locator('nav a').all();
  console.log('nav内のリンク数:', navLinks.length);

  for (let i = 0; i < navLinks.length; i++) {
    const link = navLinks[i];
    const href = await link.getAttribute('href');
    const text = await link.textContent();
    const isVisible = await link.isVisible();
    console.log(`${i + 1}. href="${href}" text="${text}" visible=${isVisible}`);
  }

  console.log('\n=== ページ全体のリンク ===');
  const allLinks = await page.locator('a').all();
  console.log('全リンク数:', allLinks.length);

  console.log('\n=== /contributions リンクを直接検索 ===');
  const contributionsLink = await page.locator('a[href="/contributions"]').count();
  console.log('a[href="/contributions"]の数:', contributionsLink);

  if (contributionsLink > 0) {
    const link = page.locator('a[href="/contributions"]').first();
    const isVisible = await link.isVisible();
    const text = await link.textContent();
    console.log('Contributions link: visible=', isVisible, 'text=', text);
  }

  console.log('\n=== /updates リンクを直接検索 ===');
  const updatesLink = await page.locator('a[href="/updates"]').count();
  console.log('a[href="/updates"]の数:', updatesLink);

  if (updatesLink > 0) {
    const link = page.locator('a[href="/updates"]').first();
    const isVisible = await link.isVisible();
    const text = await link.textContent();
    console.log('Updates link: visible=', isVisible, 'text=', text);
  }

  // Take screenshot for visual verification
  await page.screenshot({
    path: '../logs/detailed-debug-screenshot.png',
    fullPage: true
  });

  console.log('\n=== スクリーンショット保存完了 ===');
  console.log('Path: ../logs/detailed-debug-screenshot.png');
});
