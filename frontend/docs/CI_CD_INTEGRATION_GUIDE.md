# CI/CD統合ガイド

**Phase 7.2完了**: GitHub Actions CI/CD、Codecov、Lighthouse CI統合

---

## 📋 目次

1. [概要](#概要)
2. [GitHub Actionsワークフロー](#github-actionsワークフロー)
3. [Codecov統合](#codecov統合)
4. [Lighthouse CI統合](#lighthouse-ci統合)
5. [バッジの追加](#バッジの追加)
6. [セットアップ手順](#セットアップ手順)
7. [トラブルシューティング](#トラブルシューティング)

---

## 概要

このプロジェクトは完全なCI/CDパイプラインを実装しており、以下の自動化を提供します：

- ✅ **TypeScript型チェック** - コンパイルエラーの早期発見
- ✅ **ユニットテスト** - Vitestによる高速テスト実行
- ✅ **E2Eテスト** - Playwrightによるブラウザテスト
- ✅ **ビルド検証** - 本番ビルドの成功確認
- ✅ **コードカバレッジ** - Codecovによる可視化
- ✅ **パフォーマンス監査** - Lighthouse CIによる継続的な品質管理

---

## GitHub Actionsワークフロー

### 1. メインCI/CDパイプライン (`.github/workflows/ci.yml`)

**トリガー:**
- すべてのブランチへのpush
- main/masterブランチへのPull Request

**ジョブ構成:**

#### ① TypeScript型チェック
```yaml
typecheck:
  - TypeScriptコンパイラによる静的型チェック
  - 実行コマンド: npx tsc --noEmit
```

#### ② ユニットテスト + カバレッジ
```yaml
unit-tests:
  - Vitestによるユニットテスト実行
  - V8カバレッジレポート生成
  - カバレッジレポートのアーティファクト保存
  - GitHub Step Summaryにカバレッジ表示
```

**生成されるアーティファクト:**
- `coverage-report/` - HTML/JSON/LCOV形式のカバレッジレポート（保存期間: 30日）

#### ③ E2Eテスト (Playwright)
```yaml
e2e-tests:
  - Chromiumブラウザでのテスト実行
  - Playwrightレポート生成
  - 失敗時もレポートを保存（if: always()）
```

**生成されるアーティファクト:**
- `playwright-report/` - Playwrightテストレポート（保存期間: 30日）

#### ④ ビルド検証
```yaml
build:
  - TypeScriptコンパイル + Viteビルド
  - dist/ディレクトリの存在確認
  - ビルド成果物のアーティファクト保存
```

**生成されるアーティファクト:**
- `build-output/` - dist/ディレクトリの内容（保存期間: 7日）

#### ⑤ 全チェック完了確認
```yaml
all-checks-passed:
  - すべてのジョブ成功時に実行
  - GitHub Step Summaryに完了通知
```

---

### 2. Codecovワークフロー (`.github/workflows/codecov.yml`)

**トリガー:**
- main/masterブランチへのpush
- main/masterブランチへのPull Request

**機能:**
- カバレッジレポートのCodecovアップロード
- Pull Request時の自動コメント
- カバレッジトレンドの可視化

**アップロードファイル:**
- `coverage/lcov.info` - LCOV形式のカバレッジデータ

---

### 3. Lighthouse CIワークフロー (`.github/workflows/lighthouse.yml`)

**トリガー:**
- main/masterブランチへのpush
- main/masterブランチへのPull Request

**実行ステップ:**
1. アプリケーションをビルド
2. プレビューサーバーを起動（ポート3000）
3. サーバー起動待機（最大60秒）
4. Lighthouse CI実行（3回実行の平均値）
5. レポート生成とアーティファクト保存

**監査対象ページ:**
- `/` - トップページ
- `/updates` - 更新ページ
- `/contributions` - コントリビューションページ

**品質基準:**
| メトリック | レベル | 目標値 |
|-----------|-------|--------|
| Performance | warn | ≥ 80 |
| Accessibility | **error** | ≥ 90 |
| Best Practices | warn | ≥ 80 |
| SEO | warn | ≥ 80 |
| FCP (First Contentful Paint) | warn | ≤ 2000ms |
| LCP (Largest Contentful Paint) | warn | ≤ 2500ms |
| CLS (Cumulative Layout Shift) | warn | ≤ 0.1 |
| TBT (Total Blocking Time) | warn | ≤ 300ms |
| Speed Index | warn | ≤ 3000ms |
| Time to Interactive | warn | ≤ 3500ms |

**生成されるアーティファクト:**
- `.lighthouseci/` - Lighthouseレポート（保存期間: 30日）

---

## Codecov統合

### 設定ファイル (`codecov.yml`)

```yaml
coverage:
  precision: 2
  round: down
  range: "70...100"

  status:
    project:
      default:
        target: 80%        # プロジェクト全体の目標カバレッジ
        threshold: 2%      # 許容される低下幅

    patch:
      default:
        target: 80%        # 新規コードの目標カバレッジ
        threshold: 5%      # 許容される低下幅
```

### カバレッジレポート除外パス

- `node_modules/`
- `dist/`
- `coverage/`
- `**/*.test.ts`, `**/*.test.tsx`
- `**/*.spec.ts`, `**/*.spec.tsx`
- `**/*.config.ts`, `**/*.config.js`
- `src/test/**`
- `tests/**`
- `.storybook/**`
- `**/*.d.ts`

---

## Lighthouse CI統合

### 設定ファイル (`lighthouserc.json`)

```json
{
  "ci": {
    "collect": {
      "numberOfRuns": 3,           // 3回実行して平均値を取得
      "settings": {
        "preset": "desktop",       // デスクトップ環境でテスト
        "throttling": {
          "rttMs": 40,
          "throughputKbps": 10240,
          "cpuSlowdownMultiplier": 1
        }
      }
    },
    "upload": {
      "target": "temporary-public-storage"  // 一時的な公開ストレージ
    }
  }
}
```

---

## バッジの追加

### README.mdへの追加例

```markdown
# Tech Auto-Adopter Dashboard

[![CI/CD Pipeline](https://github.com/YOUR_USERNAME/YOUR_REPO/actions/workflows/ci.yml/badge.svg)](https://github.com/YOUR_USERNAME/YOUR_REPO/actions/workflows/ci.yml)
[![codecov](https://codecov.io/gh/YOUR_USERNAME/YOUR_REPO/branch/main/graph/badge.svg)](https://codecov.io/gh/YOUR_USERNAME/YOUR_REPO)
[![Lighthouse CI](https://github.com/YOUR_USERNAME/YOUR_REPO/actions/workflows/lighthouse.yml/badge.svg)](https://github.com/YOUR_USERNAME/YOUR_REPO/actions/workflows/lighthouse.yml)

<!-- 以下、プロジェクト説明 -->
```

**バッジURL生成方法:**
1. GitHub ActionsバッジはGitHub UIから自動生成可能
2. Codecovバッジは https://codecov.io/gh/YOUR_USERNAME/YOUR_REPO/settings/badge から取得

---

## セットアップ手順

### 1. GitHubリポジトリ設定

1. GitHubリポジトリを作成（まだの場合）
2. ローカルリポジトリをプッシュ

```bash
git add .
git commit -m "feat: Add CI/CD pipelines (Phase 7.2)"
git push origin main
```

### 2. Codecov連携

1. https://codecov.io/ にアクセス
2. GitHubアカウントでログイン
3. リポジトリを追加
4. `CODECOV_TOKEN`を取得
5. GitHubリポジトリのSettings > Secrets > Actionsで以下を設定:
   - Name: `CODECOV_TOKEN`
   - Value: Codecovで取得したトークン

### 3. 初回実行確認

1. GitHubリポジトリの「Actions」タブを開く
2. 以下のワークフローが実行されることを確認:
   - ✅ CI/CD Pipeline
   - ✅ Code Coverage (Codecov)
   - ✅ Lighthouse CI

### 4. Pull Request設定

**推奨設定:**
1. Settings > Branches > Branch protection rules
2. main/masterブランチに以下を設定:
   - ✅ Require status checks to pass before merging
   - 必須チェック:
     - `typecheck`
     - `unit-tests`
     - `e2e-tests`
     - `build`
     - `all-checks-passed`

---

## トラブルシューティング

### ❌ TypeScript型チェック失敗

**原因:** 型エラーが存在する

**解決策:**
```bash
# ローカルで型チェック
npx tsc --noEmit

# エラーを修正してからコミット
```

---

### ❌ ユニットテスト失敗

**原因:** テストコードまたは実装にバグがある

**解決策:**
```bash
# ローカルでテスト実行
npm run test:unit

# ウォッチモードでデバッグ
npm run test:unit:watch
```

---

### ❌ E2Eテスト失敗

**原因:** UIの変更やブラウザ互換性の問題

**解決策:**
```bash
# ローカルでヘッドレスモード実行
npm run test:e2e:chromium

# ヘッドモードでデバッグ（ブラウザ表示）
npm run test:e2e:headed

# UIモードでインタラクティブにデバッグ
npm run test:e2e:ui
```

---

### ❌ ビルド失敗

**原因:** 依存関係の問題またはビルド設定エラー

**解決策:**
```bash
# 依存関係の再インストール
rm -rf node_modules package-lock.json
npm install

# ローカルでビルド検証
npm run build
```

---

### ❌ Codecovアップロード失敗

**原因:** `CODECOV_TOKEN`が設定されていない、またはリポジトリがプライベート

**解決策:**
1. GitHubリポジトリのSettings > Secrets > Actionsで`CODECOV_TOKEN`を確認
2. Codecovでリポジトリが正しく追加されているか確認
3. トークンを再生成してSecretを更新

---

### ❌ Lighthouse CI失敗

**原因:** プレビューサーバー起動の失敗またはタイムアウト

**解決策:**
```bash
# ローカルでプレビューサーバーをテスト
npm run build
npm run preview -- --port 3000

# 別のターミナルでLighthouse CI実行
npx @lhci/cli autorun
```

**ポート変更が必要な場合:**
- `.github/workflows/lighthouse.yml` の `--port 3000` を変更
- `lighthouserc.json` の `url` を変更

---

### ⚠️ カバレッジが目標に達しない

**現在のカバレッジ:** 56.86%
**目標:** 80%

**対策:**
1. `formatters.ts`の残り関数テストを追加:
   - `formatBytes()`
   - `formatPercentage()`
   - `getRelativeTime()`

2. 主要コンポーネントのテストを追加:
   - `ArticleCard.tsx`
   - `RepositoryCard.tsx`
   - `PRCard.tsx`
   - `LazyImage.tsx`

3. カスタムフックのテスト:
   - `usePerformanceMonitoring.ts`

**テスト作成コマンド:**
```bash
# ウォッチモードでテスト開発
npm run test:unit:watch

# カバレッジ確認
npm run test:coverage
open coverage/index.html  # macOS
```

---

## 次のステップ

### Phase 8候補タスク

1. **カバレッジ80%達成**
   - 未テストのユーティリティ関数をカバー
   - 主要コンポーネントのテスト追加

2. **追加のCI/CD最適化**
   - キャッシュ戦略の最適化（依存関係、ビルド成果物）
   - 並列実行の強化（マトリックス戦略）

3. **デプロイ自動化**
   - Vercel/Netlifyへの自動デプロイ
   - プレビュー環境の自動生成

4. **セキュリティスキャン**
   - Dependabot統合
   - CodeQL分析

---

## まとめ

✅ **Phase 7.2完了成果:**

| 項目 | 状態 | 詳細 |
|------|------|------|
| GitHub Actions CI/CD | ✅ | 4ジョブ + 統合確認 |
| Codecov統合 | ✅ | 自動カバレッジレポート |
| Lighthouse CI | ✅ | パフォーマンス継続監査 |
| ワークフロー数 | 3 | ci.yml, codecov.yml, lighthouse.yml |
| 自動化レベル | **完全** | プッシュ/PR時に全チェック実行 |

**品質保証レベル:** Enterprise Grade 🏆

これにより、コードの品質、パフォーマンス、アクセシビリティが継続的に保証されます。

---

**ドキュメント作成日:** 2025年11月8日
**Phase:** 7.2 - CI/CD統合完了
