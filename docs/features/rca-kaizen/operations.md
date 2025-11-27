# RCA-Kaizen Loop 運用ガイド

## 概要

**RCA-Kaizen Loop（再発防止・自己改善サイクル）**は、失敗を単に修正するのではなく、根本原因の同定 → 恒久対策 → 多層検証 → 知識化/ガードレール化 → 監視までを一気通貫で回す運用ループです。

### 名称
- **日本語**: RCA-Kaizen Loop（再発防止・自己改善サイクル）
- **英語**: RCA-Kaizen Loop: Root-Cause Analysis & Continuous Improvement

## トリガー条件

以下の状況でRCA-Kaizen Loopを起動します：

### 自動トリガー
- ✅ P0/P1の重大なエラー検出
- ✅ 回帰テストの失敗
- ✅ CI/CDパイプラインの失敗
- ✅ 類似失敗パターンの再発

### 手動トリガー
- 📝 出力の誤り/バグ/期待不一致を指摘された時
- 📝 既知の不具合に対する再発兆候を検出した時
- 📝 品質基準を満たさない成果物の発見

## 6つのフェーズ

### フェーズA：事象捕捉（Capture）

失敗の基本情報を収集し、再現可能な形で記録します。

**実行コマンド**:
```bash
# Postmortem作成
bin/new-postmortem "<タイトル>" [--priority P0|P1|P2|P3] [--session-id <id>]

# 例
bin/new-postmortem "認証エラーの再発" --priority P1 --session-id abc123
```

**成果物**:
- `docs/postmortems/YYYYMMDD-HHMM_<slug>.md`
- 事象要約、再現手順、影響範囲、初期仮説

**チェックリスト**:
- [ ] 失敗要約を1段落で記述
- [ ] 最小再現ステップを列挙
- [ ] 影響範囲（モジュール、ユーザー、優先度）を判定
- [ ] 証跡（ログ、設定差分、関連コミット）を収集

---

### フェーズB：根本原因分析（RCA）

5 Whys、Fault Tree、既知事例照合を併用して根本原因を特定します。

**実行手順**:
1. Postmortemファイルを開く
2. **5 Whys**セクションを記入
3. **根本原因**（技術要因・運用要因）を分解
4. 仮説ごとに反証テストを作成

**成果物**:
- Postmortemへの根本原因・再発メカニズムの確定追記
- `tests/regressions/<issue-id>_*`（反証→再発テストの下書き）

**チェックリスト**:
- [ ] 5 Whysを完了
- [ ] 技術要因と運用要因を明確化
- [ ] 再発メカニズムを記述
- [ ] 反証テストを準備

---

### フェーズC：恒久対策の設計・実装（Fix）

短期/中期/恒久に分けて対策を実装します。

**実行コマンド**:
```bash
# 回帰テスト作成
bin/new-regression "<issue-id>" --symptom "<症状>" [--type pytest|unittest]

# 例
bin/new-regression "RCA-001" --symptom "authentication-error"
```

**実装内容**:
- コード修正
- 設定/スキーマ変更
- プロンプト境界条件の厳格化
- 回帰テストの並行整備

**ガードレール追加**:
```bash
# プロンプトルール追加
bin/update-prompts --rule "曖昧要求は仕様質問を先行" --category ErrorHandling
```

**成果物**:
- コード差分（PR/変更理由付き）
- `tests/regressions/` の新規テストとCI組込み
- `prompts/system.md` / `prompts/policies.md` へのルール追記

**チェックリスト**:
- [ ] 短期対策（応急処置）実装
- [ ] 中期対策（改善）計画
- [ ] 恒久対策（根本解決）設計
- [ ] 回帰テスト作成（最初は赤）
- [ ] プロンプト/ルール更新

---

### フェーズD：検証（Validate）

多層検証で修正の正確性と安全性を確認します。

**実行コマンド**:
```bash
# すべての検証を一括実行
bin/ci all

# 個別実行
bin/ci lint          # リント
bin/ci test          # ユニットテスト
bin/ci regression    # 回帰テスト
bin/ci integration   # 統合テスト
bin/ci coverage      # カバレッジ計測
```

**検証レイヤー**:
1. **ユニットテスト** - 個別機能の正確性
2. **回帰テスト** - 再発防止の確認
3. **統合テスト** - システム全体の動作
4. **E2Eテスト** - エンドツーエンドシナリオ

**受け入れチェックリスト**:
- [ ] 再現手順で再発しない
- [ ] 回帰テストが赤→緑化し、CIで常時監視化
- [ ] 副作用が許容範囲（記載あり）
- [ ] ドキュメント更新済（ユーザー影響・移行手順あり）
- [ ] リリースノート草案作成済

---

### フェーズE：知識化（Learn）

失敗パターンを組織の知識として蓄積します。

**実行手順**:
1. `docs/cases/<issue-id>.md` に事例カード作成
2. 失敗パターンデータベース更新
3. プロンプト規範に恒久反映

**事例カード構造**:
```markdown
# <Issue ID>: <症状>

**症状**: <簡潔な症状説明>
**原因**: <根本原因の要約>
**対策**: <恒久対策の要約>
**検知ルール**: <再発検知の条件>

## 詳細
- Postmortem: docs/postmortems/<file>
- 回帰テスト: tests/regressions/<file>
```

**成果物**:
- `docs/cases/` への事例カード
- `docs/cases/failure_patterns.json` の更新
- プロンプト最適化

**チェックリスト**:
- [ ] 事例カード作成
- [ ] 失敗パターンDB更新
- [ ] プロンプトルール反映
- [ ] 運用Runbook更新

---

### フェーズF：リリース＆監視（Release & Monitor）

変更をリリースし、再発監視を設定します。

**実行手順**:
1. バージョンタグ付け（`vX.Y.Z-rcN` → `vX.Y.Z`）
2. CHANGELOG.md更新
3. 監視アラート設定
4. クールダウンレビュー設定

**監視設定例**:
```yaml
# .github/workflows/rca-monitoring.yml
name: RCA Monitoring
on:
  schedule:
    - cron: '0 */6 * * *'  # 6時間ごと

jobs:
  check-regressions:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - name: Run regression tests
        run: bin/ci regression
```

**レビュースケジュール**:
- **72時間レビュー** - 短期安定性確認
- **30日追跡レビュー** - 中長期影響評価

**チェックリスト**:
- [ ] バージョンタグ作成
- [ ] CHANGELOG.md更新
- [ ] 監視アラート設定
- [ ] 72時間レビュー予定
- [ ] 30日追跡レビュー予定

---

## 運用ルール

### セッション管理
- 失敗当該セッションIDをPostmortemに必ず明記
- `.session/` ディレクトリにセッションログ保存

### STATUS.md更新
- `STATUS.md` に「事象→進捗→完了判定→残課題」を時系列追記
- 自動更新は `bin/new-postmortem` が実施

### コミット規約
```bash
# フォーマット
<type>(rca-<slug>): <description>

# 例
fix(rca-auth-error): 認証タイムアウトの修正
test(regression): RCA-001の回帰テスト追加
docs(postmortem): RCA-001のPostmortem作成
```

### プロンプト衛生
- `prompts/system.md` に「曖昧語NG・根拠併記・反例検討」を明文化
- 失敗時のプロンプトを必ず記録

---

## ツールチェーン

### 主要コマンド

```bash
# 1. 事象テンプレート生成
bin/new-postmortem "<title>" [--priority P0-P3] [--session-id <id>]

# 2. 回帰テスト雛形
bin/new-regression "<issue-id>" --symptom "<description>"

# 3. ルール反映
bin/update-prompts --rule "<rule>" [--file system|policies] [--category <category>]

# 4. 検証一括
bin/ci all
bin/ci quick        # リント + ユニットテストのみ
```

### ディレクトリ構造

```
.
├── bin/
│   ├── new-postmortem     # Postmortem作成
│   ├── new-regression     # 回帰テスト作成
│   ├── update-prompts     # プロンプト更新
│   └── ci                 # CI統合スクリプト
├── docs/
│   ├── postmortems/       # Postmortem文書
│   └── cases/             # 事例カード
├── tests/
│   └── regressions/       # 回帰テスト
├── prompts/
│   ├── system.md          # システムプロンプト
│   └── policies.md        # ポリシールール
├── templates/
│   └── rca/
│       └── postmortem_template.md
└── src/
    └── rca_kaizen/
        ├── failure_detector.py  # 失敗検出エンジン
        └── __init__.py
```

---

## CI/CD統合

### GitHub Actions

`.github/workflows/rca-kaizen.yml` が自動的に以下を実行:

1. **品質チェック** - リント、フォーマット、型チェック
2. **ユニットテスト** - カバレッジ計測付き
3. **回帰テスト** - 失敗時にRCA-Kaizen Loop起動を推奨
4. **統合テスト** - システム全体の動作検証
5. **セキュリティスキャン** - Trivy脆弱性スキャン
6. **Postmortemチェック** - 未完了のPostmortemを警告

### ローカル実行

```bash
# すべてのチェック
bin/ci all

# 高速チェック（開発中）
bin/ci quick

# 回帰テストのみ
bin/ci regression
```

---

## よくあるシナリオ

### シナリオ1: テスト失敗時

```bash
# 1. Postmortem作成
bin/new-postmortem "ユニットテスト失敗 - calculate関数" --priority P1

# 2. 原因分析（Postmortemファイルを編集）

# 3. 回帰テスト作成
bin/new-regression "RCA-001" --symptom "calculation-overflow"

# 4. 修正実装

# 5. 検証
bin/ci all

# 6. プロンプトルール追加
bin/update-prompts --rule "数値計算はオーバーフロー考慮" --category Safety
```

### シナリオ2: 本番エラー時

```bash
# 1. 緊急Postmortem作成
bin/new-postmortem "本番環境でAPI500エラー" --priority P0 --session-id prod-2025-01-15

# 2. 即座に応急処置（ロールバック等）

# 3. 根本原因分析

# 4. 恒久対策実装 + 回帰テスト
bin/new-regression "RCA-002" --symptom "api-timeout"

# 5. 検証 + ステージング確認
bin/ci all

# 6. 監視アラート追加（.github/workflows/）
```

### シナリオ3: 類似失敗の再発時

```bash
# 1. 既存Postmortemを検索
grep -r "類似の症状" docs/postmortems/

# 2. 新規Postmortem作成（関連を明記）
bin/new-postmortem "認証エラー再発" --priority P1

# 3. 既存の回帰テストが緑か確認
bin/ci regression

# 4. 新たな境界条件を追加
# tests/regressions/<existing-test>.py を編集

# 5. プロンプトルール強化
bin/update-prompts --rule "認証タイムアウトは常に10秒以上設定" --category Security
```

---

## ベストプラクティス

### ✅ Do（推奨）

- **即座にPostmortem作成** - 失敗を検知したら即座に記録
- **小さく頻繁にコミット** - 各フェーズでコミット
- **証拠ベース** - すべての主張に証拠（ログ、テスト）を添付
- **負例の蓄積** - 失敗パターンをデータベース化
- **プロンプト改善** - 失敗から学んでルールを強化

### ❌ Don't（非推奨）

- **症状だけ修正** - 根本原因を放置しない
- **テストスキップ** - 回帰テストは必須
- **ドキュメント省略** - 知識化を怠らない
- **単独作業** - レビューを省略しない
- **監視不足** - リリース後の監視を忘れない

---

## メトリクス

### 追跡すべき指標

- **MTTR** (Mean Time To Recovery) - 平均復旧時間
- **再発率** - 同一問題の再発頻度
- **カバレッジ** - 回帰テストのカバー範囲
- **解決時間** - Postmortem作成から解決までの時間
- **学習効果** - 類似失敗の減少率

### レポート生成

```bash
# 月次レポート
python3 scripts/generate_rca_report.py --month 2025-01

# 四半期レビュー
python3 scripts/generate_rca_report.py --quarter 2025-Q1
```

---

## トラブルシューティング

### Q: 回帰テストが常に緑（スキップ）になる

**A**: テストロジックが未実装です。
```bash
# tests/regressions/<test>.py を確認
grep -n "skip" tests/regressions/<test>.py

# TODO部分を実装
```

### Q: Postmortemが蓄積しすぎて管理が困難

**A**: アーカイブシステムを導入
```bash
# 完了したPostmortemをアーカイブ
mkdir -p docs/postmortems/archive/2025
mv docs/postmortems/20250101-*.md docs/postmortems/archive/2025/
```

### Q: CI/CDが遅すぎる

**A**: 並列化とキャッシュを活用
```yaml
# .github/workflows/rca-kaizen.yml
- uses: actions/cache@v4
  with:
    path: ~/.cache/pip
    key: ${{ runner.os }}-pip-${{ hashFiles('requirements.txt') }}
```

---

## 関連リソース

- [Postmortemテンプレート](../templates/rca/postmortem_template.md)
- [回帰テストガイド](../tests/regressions/README.md)
- [プロンプトルール](../prompts/system.md)
- [事例データベース](../docs/cases/)

---

**最終更新**: 2025-01-15
**バージョン**: 1.0.0
**メンテナ**: Claude Code RCA-Kaizen Team
