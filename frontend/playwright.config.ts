import { defineConfig, devices } from '@playwright/test';

export default defineConfig({
  testDir: './tests/ui',

  // タイムアウト設定
  timeout: 30_000,
  expect: {
    timeout: 5_000,
  },

  // フルパラレル実行（CI環境で高速化）
  fullyParallel: true,

  // CI環境では失敗時にリトライしない（高速化）
  // ローカルでは1回リトライ
  retries: process.env.CI ? 0 : 1,

  // CI環境では並列実行ワーカー数を2に制限
  // ローカルでは未定義（自動設定）
  workers: process.env.CI ? 2 : undefined,

  // レポーター設定
  reporter: process.env.CI
    ? [
        ['html', { outputFolder: 'playwright-report', open: 'never' }],
        ['json', { outputFile: 'test-results.json' }],
        ['junit', { outputFile: 'test-results.xml' }],
        ['github'], // GitHub Actionsでの詳細出力
      ]
    : [
        ['html', { open: 'on-failure' }],
        ['list'],
      ],

  use: {
    baseURL: process.env.PLAYWRIGHT_BASE_URL || 'http://localhost:3000',

    // スクリーンショット設定
    screenshot: 'only-on-failure',

    // ビデオ設定
    video: 'retain-on-failure',

    // トレース設定
    trace: 'on-first-retry',

    // CI環境ではヘッドレスモード
    headless: process.env.CI ? true : false,
  },

  projects: [
    {
      name: 'chromium',
      use: { ...devices['Desktop Chrome'] },
    },
    {
      name: 'firefox',
      use: { ...devices['Desktop Firefox'] },
    },
  ],

  // 開発サーバーの自動起動（ローカル環境のみ）
  webServer: process.env.CI
    ? undefined
    : {
        command: 'npm run dev',
        url: 'http://localhost:3000',
        reuseExistingServer: !process.env.CI,
        timeout: 120_000,
      },
});
