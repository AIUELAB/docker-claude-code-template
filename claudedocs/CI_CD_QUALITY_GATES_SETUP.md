# CI/CD Quality Gates 設定完了レポート

## 概要

GitHub ActionsベースのCI/CDパイプラインに、Ruffリンターとカバレッジゲートを統合しました。

## 実装内容

### 1. 新規ワークフロー: `.github/workflows/ci-quality-gates.yml`

#### トリガー条件
- **Push**: `main`, `develop` ブランチ
- **Pull Request**: `main`, `develop` ブランチへのPR

#### 品質ゲート構成

```yaml
環境変数:
  PYTHON_VERSION: "3.11"
  MIN_COVERAGE: 9      # 現在のカバレッジ
  TARGET_COVERAGE: 50  # 最終目標
```

### 2. Ruff品質チェック

#### 2.1 コードスタイルチェック
```bash
ruff format src tests --check --diff
```
- フォーマット違反を検出
- 差分を表示
- 失敗時はCI停止

#### 2.2 リントチェック（全ルール）
```bash
ruff check src tests --output-format=github --statistics --show-fixes
```
- すべてのRuffルールを適用
- GitHub アノテーション形式で出力
- 統計情報と修正提案を表示

#### 2.3 セキュリティルールチェック
```bash
ruff check src tests --select S --output-format=github
```
- Bandit互換のセキュリティルール（Sプレフィックス）
- S104 (hardcoded-bind-all-interfaces) など

#### 2.4 特定違反チェック
```bash
# RUF006: asyncio-dangling-task
ruff check src --select RUF006

# S104: hardcoded-bind-all-interfaces
ruff check src --select S104
```
- 修正済みの重要違反を継続監視

### 3. カバレッジゲート

#### 3.1 カバレッジ測定
```bash
pytest tests/ \
  --cov=src \
  --cov-report=xml \
  --cov-report=json \
  --cov-report=html \
  --cov-report=term
```

**出力フォーマット**:
- `coverage.xml` - Codecov用
- `coverage.json` - メトリクス抽出用
- `htmlcov/` - HTMLレポート
- ターミナル - CI出力

#### 3.2 最小カバレッジしきい値チェック
```bash
if [ "$CURRENT_COVERAGE" -lt "$MIN_COVERAGE" ]; then
  echo "❌ Coverage below minimum threshold"
  exit 1
fi
```

**動作**:
- 現在: 9% (MIN_COVERAGE)
- カバレッジが9%未満の場合、CIが失敗
- 段階的に50%まで引き上げ予定

#### 3.3 カバレッジ回帰チェック (PR限定)
```bash
# mainブランチとの差分比較
BASE_COV=$(カバレッジ取得 from main)
if [ "$CURRENT_COVERAGE" -lt "$BASE_COV" ]; then
  echo "⚠️ Coverage decreased"
fi
```

**動作**:
- PRのベースブランチ（通常main）でカバレッジ測定
- PRブランチのカバレッジと比較
- 減少している場合は警告（初期段階は失敗させない）

#### 3.4 カバレッジバッジ生成
```json
{
  "schemaVersion": 1,
  "label": "coverage",
  "message": "9%",
  "color": "red"  // 50%以上: green, 30-49%: yellow, 30%未満: red
}
```

### 4. レポート機能

#### 4.1 GitHub Step Summary
- ワークフロー完了時に自動生成
- カバレッジの進捗バー表示
- 次のステップを提案

例:
```
# Quality Gates Summary 📊

## 🔍 Code Quality (Ruff)
✅ All Ruff checks passed

## 📈 Test Coverage
- Current: **9%**
- Minimum: 9%
- Target: 50%
- Status: ✅ **PASSED**

Progress: ████░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░░ 9% / 50%

## 📝 Next Steps
- Add tests to increase coverage by 41%
- See `claudedocs/TEST_COVERAGE_50_PERCENT_PLAN.md` for detailed plan
```

#### 4.2 PR コメント
- PRに自動的にカバレッジレポートをコメント
- 表形式で見やすく表示
- ステータスと推奨アクションを提示

例:
```markdown
## ✅ Coverage Report

| Metric | Value |
|--------|-------|
| Current Coverage | **9%** |
| Minimum Required | 9% |
| Target | 50% |
| Status | ✅ PASSED |

📝 See `claudedocs/TEST_COVERAGE_50_PERCENT_PLAN.md` for improvement plan.
```

### 5. アーティファクトのアップロード

**保存内容**:
- `coverage.xml` - Codecov統合用
- `coverage.json` - メトリクス分析用
- `htmlcov/` - 詳細HTMLレポート
- `badges/coverage.json` - バッジ生成用

**保持期間**: GitHub Actions デフォルト（90日）

### 6. Codecov統合

```yaml
- uses: codecov/codecov-action@v4
  with:
    file: ./coverage.xml
    flags: unittests
    name: codecov-quality-gates
    fail_ci_if_error: false
    token: ${{ secrets.CODECOV_TOKEN }}
```

**設定が必要なシークレット**:
- `CODECOV_TOKEN` - Codecovの認証トークン（オプション、パブリックリポジトリでは不要）

## 使用方法

### ローカルでの検証

#### Ruffチェック
```bash
# フォーマットチェック
ruff format src tests --check

# リントチェック
ruff check src tests

# セキュリティルールのみ
ruff check src tests --select S

# 特定ルールのみ
ruff check src --select RUF006,S104
```

#### カバレッジチェック
```bash
# カバレッジ測定
pytest tests/ --cov=src --cov-report=term-missing

# HTMLレポート生成
pytest tests/ --cov=src --cov-report=html
open htmlcov/index.html

# しきい値チェック（9%以上）
pytest tests/ --cov=src --cov-fail-under=9
```

### CI/CDでの動作

1. **コード変更をコミット**
2. **PRを作成** → 自動的にワークフローが実行
3. **結果確認**:
   - GitHub Actions タブで詳細確認
   - PRにカバレッジレポートがコメントされる
   - Step Summaryで視覚的な進捗確認

## カバレッジ目標の段階的引き上げ

### フェーズ1: 基盤構築（現在）
- **目標**: 9% → 15%
- **期間**: 2週間
- **焦点**: CI/CD整備、基本テスト追加

### フェーズ2: 重要モジュール
- **目標**: 15% → 30%
- **期間**: 4週間
- **焦点**: unified_systems, consultation基本機能

### フェーズ3: 包括的カバレッジ
- **目標**: 30% → 50%
- **期間**: 4週間
- **焦点**: unified_mcp, KAIROS, RCA-Kaizen

### 目標達成後の更新

**MIN_COVERAGEの更新**:
```yaml
# .github/workflows/ci-quality-gates.yml
env:
  MIN_COVERAGE: 15  # フェーズ完了ごとに更新
  TARGET_COVERAGE: 50
```

## メンテナンス

### 定期的な確認項目

1. **週次**: カバレッジトレンド確認
2. **月次**: カバレッジ目標の見直し
3. **リリース前**: MIN_COVERAGE引き上げの検討

### トラブルシューティング

#### CIが失敗する場合

**Ruffエラー**:
```bash
# ローカルで修正
ruff check src tests --fix
ruff format src tests
```

**カバレッジ不足**:
```bash
# 不足箇所を確認
pytest tests/ --cov=src --cov-report=term-missing

# カバレッジ計画を参照
cat claudedocs/TEST_COVERAGE_50_PERCENT_PLAN.md
```

#### Codecovアップロード失敗
- `CODECOV_TOKEN` シークレットの確認
- Codecovサービスの状態確認
- `fail_ci_if_error: false` により、失敗してもCIは継続

## ベストプラクティス

### コミット前のチェック
```bash
# pre-commitフック設定済み
# 自動的にRuff + テストが実行される
```

### PR作成前のチェック
```bash
# ローカルでCI/CDと同じチェックを実行
ruff format src tests --check
ruff check src tests
pytest tests/ --cov=src --cov-fail-under=9
```

### カバレッジ向上のコツ
1. **小さく始める**: 1ファイルずつテスト追加
2. **高価値から**: ビジネスロジックを優先
3. **統合テストも活用**: 単体テストだけでなく統合テストも
4. **計画に従う**: `TEST_COVERAGE_50_PERCENT_PLAN.md` 参照

## 関連ドキュメント

- [テストカバレッジ50%達成計画](./TEST_COVERAGE_50_PERCENT_PLAN.md)
- [既存のCI/CDパイプライン](../.github/workflows/ci.yml)
- [Ruff公式ドキュメント](https://docs.astral.sh/ruff/)
- [pytest-cov](https://pytest-cov.readthedocs.io/)

---

**作成日**: 2025-10-12
**ステータス**: 運用開始
**次のアクション**: カバレッジ15%達成に向けたテスト作成
