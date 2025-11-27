# Code Conductor V2.0

**並列AIレビューシステム** with Arbiter判定、Apply/Rollback機構、システム統合

[![TypeScript](https://img.shields.io/badge/TypeScript-5.x-blue.svg)](https://www.typescriptlang.org/)
[![Node.js](https://img.shields.io/badge/Node.js-18+-green.svg)](https://nodejs.org/)
[![Tests](https://img.shields.io/badge/Tests-100%25-success.svg)](./package.json)
[![Production](https://img.shields.io/badge/Status-Production%20Ready-brightgreen.svg)](#)
[![License](https://img.shields.io/badge/License-MIT-yellow.svg)](./LICENSE)

> **Phase 9-10 完了** (2025-10-30): 並列AIレビュー完全動作、Apply/Rollbackシステム実証、統合テスト完了

---

## 概要

Code Conductorは、複数のAIプロバイダー（Anthropic Claude + OpenAI）による並列コードレビューと、
LLMベースのArbiter（仲裁者）による最終判定を行う、次世代コードレビューシステムです。

### 主要機能

- **並列AIレビュー**: Claude Sonnet 4.5 + GPT-4o + Gemini（オプション）が同時にコードをレビュー
- **Arbiter判定**: LLMベースのコンセンサス分析と信頼度評価（full/partial/none）、多数決による3レビューワー対応
- **Apply & Rollback**: dry-run/applyモード、自動バックアップ、Atomic Writes、ロールバック
- **Guardrail安全検証**: パス制限、変更量制限、危険パターン検出
- **システム統合**: KAIROS, PDCA, セッション記録システムとの連携（**デフォルトで有効**）
- **型安全**: 100% TypeScript、完全な型推論
- **テスト済み**: 81テスト、100%合格率
- **Production Ready**: 実戦投入可能、実ファイル変更実証済み

---

## アーキテクチャ

```
┌─────────────────────────────────────────────────────┐
│                  Code Conductor V2.0                 │
└─────────────────────────────────────────────────────┘
                         │
        ┌────────────────┼────────────────┬────────────┐
        ▼                ▼                ▼            ▼
   Reviewer-α       Reviewer-β       Reviewer-γ   Guardrail
  (Anthropic)        (OpenAI)        (Gemini)    (安全検証)
   Claude 4.5        GPT-4o          オプション
        │                │                │            │
        └────────────────┼────────────────┘            │
                         ▼                              │
                      Arbiter ◄─────────────────────────┘
                  (LLMベース判定)
                  多数決コンセンサス
                         │
        ┌────────────────┼────────────────┐
        ▼                ▼                ▼
   FileManager         Apply          Rollback
        │
        ▼
  Integrations
  ├─ KAIROS
  ├─ PDCA
  └─ Session
```

---

## クイックスタート

### インストール

```bash
npm install
```

### 基本的な使用法（dry-run）

```typescript
import { CodeConductor, DEFAULT_CONFIG } from "./index";
import { ensureApiKeysFromTxtFiles } from "./env";

async function main() {
  // APIキーを読み込み
  await ensureApiKeysFromTxtFiles();

  // 設定
  const config = {
    ...DEFAULT_CONFIG,
    mode: "dry-run", // ファイルを変更しない（デフォルト）
    targetGlobs: ["types.ts"],
    reviewers: {
      alpha: {
        model: "claude-sonnet-4-5", // 最新のClaude Sonnet 4.5
        apiKey: process.env.ANTHROPIC_API_KEY!,
        temperature: 0.3,
        maxTokens: 4000,
        timeout: 120000,
      },
      beta: {
        model: "gpt-4o-mini",
        apiKey: process.env.OPENAI_API_KEY!,
        temperature: 0.3,
        maxTokens: 4000,
        timeout: 120000,
      },
      // Gammaレビューワー（オプション）
      gamma: {
        model: "gemini-1.5-pro", // Gemini Pro
        apiKey: process.env.GOOGLE_API_KEY!, // または GEMINI_API_KEY
        temperature: 0.3,
        maxTokens: 4000,
        timeout: 120000,
      },
    },
  };

  // レビュー実行
  const conductor = new CodeConductor(config);
  const results = await conductor.run();

  // 結果を確認
  for (const result of results) {
    console.log(`File: ${result.filePath}`);
    console.log(`Status: ${result.status}`);
    console.log(`提案数: ${result.proposals.length}`);

    if (result.arbiterDecision) {
      console.log(`Arbiter判定: ${result.arbiterDecision.accepted ? "✅ 承認" : "❌ 却下"}`);
      console.log(`コンセンサス: ${result.arbiterDecision.consensusLevel}`);
      console.log(`信頼度: ${result.arbiterDecision.confidence.toFixed(2)}`);
    }
  }
}

main();
```

### Apply モードでの実行（ファイル変更）

```typescript
const config = {
  ...DEFAULT_CONFIG,
  mode: "apply", // ⚠️ 実際にファイルを変更
  targetGlobs: ["test-apply/sample.ts"],
  guards: {
    allowDirs: ["test-apply/**"], // 許可ディレクトリ
    maxChangedFiles: 10,
    maxChangedLines: 500,
  },
};

const conductor = new CodeConductor(config);
const results = await conductor.run();

// 適用結果を確認
console.log(`適用済み: ${results.filter(r => r.applied).length}`);
```

完全な例は `examples/basic-usage.ts` と `examples/apply-mode-test.ts` を参照してください。

---

## システム統合

### KAIROS統合

```typescript
import { KAIROSIntegration } from "./integrations/kairosIntegration";

const kairos = new KAIROSIntegration({
  enabled: true,
  autoRecordReviews: true,
  autoRecordApplies: true,
});

// レビュー記録
await kairos.recordReviewComplete(proposal);

// 統計取得
const stats = kairos.getStats();
```

### PDCA統合

```typescript
import { PDCAIntegration } from "./integrations/pdcaIntegration";

const pdca = new PDCAIntegration({
  enabled: true,
  autoValidate: true,
  blockOnViolation: false,
});

// ルール読み込み
await pdca.loadRules();

// 提案を検証
const result = await pdca.validateProposal(proposal);
```

### セッション記録統合

```typescript
import { SessionIntegration } from "./integrations/sessionIntegration";

const session = new SessionIntegration({
  enabled: true,
  autoSnapshot: true,
  snapshotInterval: 30, // 30分
});

// セッション開始
await session.recordSessionStart();

// アクティビティ記録
await session.recordActivity("Review started", { filePath });

// セッション終了
await session.recordSessionEnd({ totalFiles: 10 });
```

---

## Apply & Rollback

### dry-runモード（デフォルト）

```typescript
const engine = new ApplyEngine({ dryRun: true });
const result = await engine.apply(proposal);
// ファイルは変更されない
```

### applyモード

```typescript
const engine = new ApplyEngine({ dryRun: false, createBackups: true });
const result = await engine.apply(proposal);
// バックアップが作成され、ファイルが変更される
console.log(`Backup ID: ${result.backupId}`);
```

### ロールバック

```typescript
const rollback = new RollbackManager();

// 最新のバックアップからロールバック
await rollback.rollbackLatest(filePath);

// 特定のバックアップからロールバック
await rollback.rollback(backupId);

// タイムスタンプ指定ロールバック
await rollback.rollbackToTimestamp(filePath, "2025-10-30T10:00:00Z");
```

---

## テスト

```bash
# すべてのテスト実行
npm test

# 特定のテスト実行
npm test -- fileManager

# カバレッジ
npm test -- --coverage
```

### テスト統計

- **Test Suites**: 8 passed, 8 total
- **Tests**: 81 passed, 81 total
- **合格率**: 100%
- **カバレッジ**: Phase 9-10完了時点で全機能実証済み

---

## ディレクトリ構造

```
src/tools/code-conductor/
├── index.ts                 # エクスポート定義
├── conductor.ts             # メインオーケストレーター
├── types.ts                 # 型定義
├── config.ts                # 設定管理
├── bootstrap.ts             # エントリーポイント
├── reviewers/               # Phase 1: レビュー提供者
│   ├── reviewerAlpha.ts
│   └── reviewerBeta.ts
├── arbiter/                 # Phase 2: 判定システム
│   ├── arbiter.ts
│   ├── consensusAlgorithm.ts
│   └── confidenceScoring.ts
├── utils/                   # Phase 3 & 4: ユーティリティ
│   ├── diffUtils.ts
│   ├── riskUtils.ts
│   ├── retryUtils.ts
│   ├── performanceMonitor.ts
│   ├── fileManager.ts
│   ├── applyEngine.ts
│   └── rollbackManager.ts
├── integrations/            # Phase 5: システム統合
│   ├── kairosIntegration.ts
│   ├── pdcaIntegration.ts
│   └── sessionIntegration.ts
├── prompts/                 # プロンプトテンプレート
│   ├── reviewerPrompts.ts
│   └── arbiterPrompts.ts
├── guardrail/               # 安全検証
│   └── guardrail.ts
└── __tests__/               # テスト
    ├── utils/
    └── arbiter/
```

---

## トラブルシューティング

### Q: テストが失敗する

A: Node.js 18+とTypeScript 5.xがインストールされているか確認してください。

```bash
node --version  # v18以上
npm test
```

### Q: APIキーエラー

A: 環境変数が設定されているか確認してください。

```bash
export ANTHROPIC_API_KEY=sk-ant-...
export OPENAI_API_KEY=sk-...
```

### Q: dry-runで変更されない

A: これは正常な動作です。`mode: "apply"`に変更してください。

---

## ライセンス

MIT License

---

## パフォーマンス

Phase 10で実施したベンチマーク結果：

| 項目 | 測定値 |
|------|--------|
| 単一ファイル処理時間 | 50-90秒/ファイル |
| 並列レビュー効率 | 2レビューワー同時実行（直列より高速） |
| Apply処理 | 53秒（dry-run: 87秒） |
| 提案生成率 | 1-2提案/ファイル |
| 承認率 | ケース依存（Arbiter判定による） |

---

## 実証済み機能（Phase 9-10）

### Phase 9: 並列AIレビュー完全動作 ✅
- Claude Sonnet 4.5対応
- JSON解析エラー修正
- Alpha（Claude）+ Beta（OpenAI）並列実行
- Arbiter高度判定（コンセンサス分析、信頼度スコアリング）

### Phase 10: 統合テスト・Apply・ベンチマーク ✅
- **統合システムテスト**: KAIROS/PDCA/Session統合機能の動作確認
- **Applyモード実証**: 実際のファイル変更成功（`test-apply/sample.ts`にmultiply関数実装）
- **バックアップ・ロールバック**: 自動バックアップ作成、復元可能
- **パフォーマンス測定**: 1ファイルあたり50-90秒の処理時間を計測

詳細は [Phase 9-10完了レポート](./PHASE_9_10_COMPLETION_REPORT.md) を参照。

---

## 関連ドキュメント

- [Phase 9-10完了レポート](./PHASE_9_10_COMPLETION_REPORT.md) ⭐ NEW
- [ベンチマークレポート](./BENCHMARK_REPORT.md) ⭐ NEW - 並列度最適化の詳細分析
- [CLIドキュメント](./CLI.md) - コマンドラインツールの使い方
- [Phase 9完了レポート](./PHASE9_COMPLETE_REPORT.md)
- [基本使用例](./examples/basic-usage.ts)
- [Applyモードテスト](./examples/apply-mode-test.ts)
- [設計ドキュメント](../../docs/CODE_CONDUCTOR_DESIGN_V2.md)
- [実装ロードマップ](../../docs/CODE_CONDUCTOR_IMPLEMENTATION_ROADMAP.md)

---

## 次のステップ（推奨）

### 短期
- ✅ mainブランチにマージ（完了）
- ✅ v2.0.0タグ付け（完了）
- ✅ README.md更新（完了）
- ✅ 使用例追加（完了：integration-test, rollback-demo）
- ✅ クリーンアップ作業（完了：.gitignore作成）

### 中期
- ✅ 並列度の最適化（完了：並列度4を推奨）
- ✅ 統合機能のデフォルト有効化（完了）
- ✅ CLI改善（完了：`--mode`, `--concurrency`等のフラグ対応）

### 長期
- ✅ 追加レビューワー（Gemini統合完了）← **Phase 14**
- Web UI開発
- CI/CD統合（GitHub Actions対応）

---

**開発**: AIUELAB
**バージョン**: 2.0.0
**ステータス**: Production Ready ✅
**リリース日**: 2025-10-30
