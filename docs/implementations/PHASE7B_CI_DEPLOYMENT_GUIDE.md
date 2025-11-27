# Phase 7b CI/CD統合 - 展開ガイド

**作成日**: 2025-10-14
**フェーズ**: Phase 7b - CI/CD Integration
**実装者**: Claude Code (Sonnet 4.5)

## 📋 概要

6プロジェクト全体への統一CI/CD設定の展開ガイドです。Phase 6完了（P0+P1）を受けて、GitHub ActionsとPre-commitの統一化を実現します。

## 🎯 目的

- **統一性**: 全プロジェクトで同じ品質基準を適用
- **効率化**: CI/CDパイプラインの保守コストを削減
- **自動化**: CHANGELOG検証を含む包括的な品質チェック
- **スケーラビリティ**: 新規プロジェクトへの展開が容易

## 📊 現状分析

### 6プロジェクトの状態（Phase 7b-1調査結果）

| プロジェクト | pyproject.toml | Ruff | GitHub Actions | pre-commit | CHANGELOG.md |
|-------------|---------------|------|----------------|------------|--------------|
| 000-AIUELAB-Launch-Initiative | ✅ | ✅ | ✅ (複数) | ✅ | ✅ (Phase 6 P1) |
| 002-quick-measure-app | ✅ | ✅ | ✅ | ✅ | ✅ (Phase 6 P1) |
| Power5G | ✅ | ✅ | ✅ | ✅ | ✅ (Phase 6 P1) |
| 00-final-hourglass | ❌ | ❌ | ✅ | ❌ | ✅ (Phase 6 P1) |
| 001-final-hourglass | ✅ | ✅ | ✅ (16個) | ✅ | ✅ (Phase 6 P1) |
| 003-AnalyTube | ✅ | ✅ | ❌ | ❌ | ✅ (Phase 6 P1) |

**統計**:
- pyproject.toml: 5/6 (83%)
- Ruff統合: 5/6 (83%)
- GitHub Actions: 5/6 (83%)
- pre-commit: 4/6 (67%)
- CHANGELOG.md: 6/6 (100%, Phase 6 P1で完全達成)

## 📦 提供テンプレート

### 1. CI/CDワークフロー (`ci-unified.yml`)

**場所**: `templates/ci-unified.yml`

**特徴**:
- ✅ 6ジョブの包括的パイプライン
- ✅ コード品質チェック（Ruff format + Ruff lint + mypy）
- ✅ マトリックステスト（Python 3.11 & 3.12）
- ✅ セキュリティスキャン（Bandit + pip-audit + Safety + Gitleaks）
- ✅ CHANGELOG検証（Keep a Changelog形式 + Conventional Commits）
- ✅ ビルド検証（pyproject.toml対応）
- ✅ 結果サマリー（GitHub Step Summary）

**ベース**: 001-final-hourglass/ci.yml + security.yml

**ジョブ構成**:
1. **code-quality**: Ruff + mypy
2. **unit-tests**: pytest + coverage (Python 3.11, 3.12)
3. **security-scan**: Bandit + pip-audit + Safety + Gitleaks
4. **changelog-validation**: CHANGELOG.md形式検証 + Conventional Commits
5. **build**: pyproject.toml → dist/
6. **ci-summary**: 全ジョブの結果集約

### 2. Pre-commit設定 (`.pre-commit-config-unified.yaml`)

**場所**: `templates/.pre-commit-config-unified.yaml`

**特徴**:
- ✅ Ruff統一（lint + format）
- ✅ 型チェック（mypy）
- ✅ セキュリティ（Bandit + Gitleaks）
- ✅ シェルスクリプトチェック（shellcheck）
- ✅ Markdown/YAML/TOML整形
- ✅ GitHub Actionsワークフロー検証
- ✅ pre-commit.ci対応

**フック構成** (11カテゴリ):
1. Meta hooks
2. 一般ファイルチェック
3. Ruff (lint + format)
4. mypy型チェック
5. Banditセキュリティ
6. Gitleaksシークレット検出
7. shellcheckシェル検証
8. GitHub Actions検証
9. Markdownリンティング
10. YAML整形
11. TOML整形

## 🚀 展開手順

### ステップ1: 優先度別展開

**Phase 7b-5実装時の推奨順序**:

#### 優先度1: 003-AnalyTube（CI/CD未導入）
```bash
cd /Users/admin/Documents/AIUELAB/003-AnalyTube

# GitHub Actionsディレクトリ作成
mkdir -p .github/workflows

# テンプレートをコピー
cp /Users/admin/Documents/AIUELAB/004-aiuelab-project-grow-up/templates/ci-unified.yml \
   .github/workflows/ci.yml

cp /Users/admin/Documents/AIUELAB/004-aiuelab-project-grow-up/templates/.pre-commit-config-unified.yaml \
   .pre-commit-config.yaml

# pre-commitインストール
pip install pre-commit
pre-commit install
```

#### 優先度2: 00-final-hourglass（pre-commit未導入 + pyproject.toml未作成）
```bash
cd /Users/admin/Documents/AIUELAB/00-final-hourglass

# Phase 7a (P0) を先に実行: pyproject.toml作成 + Ruff統合
# その後、CI/CD統合を実施

# pre-commit設定をコピー
cp /Users/admin/Documents/AIUELAB/004-aiuelab-project-grow-up/templates/.pre-commit-config-unified.yaml \
   .pre-commit-config.yaml

# 既存のci.ymlを統一版で上書き（バックアップ推奨）
cp .github/workflows/ci.yml .github/workflows/ci.yml.backup
cp /Users/admin/Documents/AIUELAB/004-aiuelab-project-grow-up/templates/ci-unified.yml \
   .github/workflows/ci.yml

# pre-commitインストール
pip install pre-commit
pre-commit install
```

#### 優先度3: 既存4プロジェクト（更新）
```bash
# 各プロジェクトで以下を実行:
# - 000-AIUELAB-Launch-Initiative
# - 002-quick-measure-app
# - Power5G
# - 001-final-hourglass

cd /Users/admin/Documents/AIUELAB/{PROJECT_NAME}

# 既存設定をバックアップ
cp .github/workflows/ci.yml .github/workflows/ci.yml.backup 2>/dev/null || true
cp .pre-commit-config.yaml .pre-commit-config.yaml.backup 2>/dev/null || true

# 統一版で上書き（プロジェクト固有の設定は手動マージ）
cp /Users/admin/Documents/AIUELAB/004-aiuelab-project-grow-up/templates/ci-unified.yml \
   .github/workflows/ci.yml

cp /Users/admin/Documents/AIUELAB/004-aiuelab-project-grow-up/templates/.pre-commit-config-unified.yaml \
   .pre-commit-config.yaml

# pre-commit再インストール
pre-commit install
```

### ステップ2: プロジェクト固有のカスタマイズ

#### A. ファイルパスの調整

プロジェクトによってディレクトリ構成が異なる場合:

```yaml
# ci-unified.yml の修正例
- name: Run Ruff format check
  run: |
    # デフォルト: ruff format --check .
    # カスタム例: ruff format --check src/ app/ tests/
```

```yaml
# .pre-commit-config-unified.yaml の修正例
- repo: https://github.com/astral-sh/ruff-pre-commit
  hooks:
    - id: ruff
      # デフォルト: files: ^(src/|tests/|scripts/).*\.py$
      # カスタム例: files: ^(app/|lib/|tests/).*\.py$
```

#### B. Python バージョンの調整

```yaml
# ci-unified.yml
env:
  PYTHON_VERSION: '3.11'  # プロジェクトに応じて変更

jobs:
  unit-tests:
    strategy:
      matrix:
        python-version: ['3.11', '3.12']  # 必要に応じて調整
```

#### C. 除外ファイルの追加

```yaml
# .pre-commit-config.yaml の末尾に追加
exclude: |
  (?x)^(
    venv/|
    .venv/|
    node_modules/|
    .*\.min\.js|
    .*\.min\.css|
    # プロジェクト固有の除外パス
    legacy/|
    vendor/
  )$
```

### ステップ3: 動作確認

#### ローカルテスト

```bash
# pre-commitの動作確認
pre-commit run --all-files

# 特定のフックのみ実行
pre-commit run ruff --all-files
pre-commit run mypy --all-files
```

#### CI/CDテスト

```bash
# テスト用ブランチでプッシュ
git checkout -b test/ci-integration
git add .github/workflows/ci.yml .pre-commit-config.yaml
git commit -m "test(ci): 統一CI/CD設定のテスト"
git push origin test/ci-integration

# GitHub ActionsでCI実行を確認
# https://github.com/{org}/{repo}/actions
```

#### CHANGELOG検証テスト

```bash
# CHANGELOG.md が Keep a Changelog 形式か確認
grep -q "# Changelog" CHANGELOG.md && echo "✅ Header OK"
grep -q "## \[Unreleased\]" CHANGELOG.md && echo "✅ Unreleased section OK"

# Conventional Commits形式のコミット例
git commit -m "feat(ci): 統一CI/CDパイプラインを追加"
git commit -m "fix(deps): セキュリティ脆弱性を修正"
git commit -m "docs(readme): CI/CD統合の説明を追加"
```

## 📈 期待される効果

### 1. 品質向上
- ✅ 全プロジェクトで統一された品質基準
- ✅ コミット前の自動チェック（pre-commit）
- ✅ PR作成時の自動検証（GitHub Actions）
- ✅ CHANGELOG更新忘れの防止

### 2. 効率化
- ✅ CI/CD設定の一元管理
- ✅ 新規プロジェクトへの即座展開
- ✅ 保守コスト削減（1つのテンプレートで6プロジェクト対応）

### 3. 可視化
- ✅ GitHub Step Summaryによる結果集約
- ✅ セキュリティレポートのアーティファクト保存
- ✅ カバレッジレポート（Codecov統合）

### 4. セキュリティ
- ✅ 4種類のセキュリティスキャン（Bandit + pip-audit + Safety + Gitleaks）
- ✅ シークレット検出の自動化
- ✅ 依存関係の脆弱性チェック

## ⚠️ 注意事項

### 1. バックアップの重要性

既存の設定を上書きする前に必ずバックアップを取得:

```bash
# バックアップディレクトリ作成
mkdir -p .backup/phase7b-$(date +%Y%m%d)

# 既存設定をバックアップ
cp .github/workflows/ci.yml .backup/phase7b-$(date +%Y%m%d)/ 2>/dev/null || true
cp .pre-commit-config.yaml .backup/phase7b-$(date +%Y%m%d)/ 2>/dev/null || true
```

### 2. プロジェクト固有の設定

以下のプロジェクトは特別な設定が必要な可能性:

- **001-final-hourglass**: 16個のワークフローファイルがあるため、既存の高度な設定を維持
- **Power5G**: プロジェクト固有のビルドステップがある可能性
- **00-final-hourglass**: Phase 7a (P0) を先に実施する必要あり

### 3. pre-commit.ci の有効化

GitHub上でpre-commit.ciを有効化することで、CI環境でも自動修正が可能:

1. https://pre-commit.ci にアクセス
2. GitHubアカウントでログイン
3. 対象リポジトリを選択して有効化

### 4. シークレット管理

GitHub ActionsでCodecovなどの外部サービスを使用する場合:

```bash
# GitHub SecretsにCodecovトークンを追加
# Settings → Secrets and variables → Actions → New repository secret
# Name: CODECOV_TOKEN
# Value: (Codecovから取得したトークン)
```

## 📝 チェックリスト

各プロジェクトで以下を確認:

- [ ] `ci-unified.yml` をコピーして `.github/workflows/ci.yml` として保存
- [ ] `.pre-commit-config-unified.yaml` をコピーして `.pre-commit-config.yaml` として保存
- [ ] `pre-commit install` を実行してフックをインストール
- [ ] `pre-commit run --all-files` で全ファイルをチェック
- [ ] テストブランチでプッシュしてCI動作を確認
- [ ] CHANGELOG.md が Keep a Changelog 形式に準拠しているか確認
- [ ] pyproject.toml に Ruff 設定が含まれているか確認（Phase 6 P0）
- [ ] requirements.txt / requirements-dev.txt に必要な依存関係が含まれているか確認

## 🎯 Phase 7b-5 実装時のタスク

```bash
# 1. 優先度1: 003-AnalyTube（CI/CD未導入）
# - ci-unified.yml を .github/workflows/ci.yml としてコピー
# - .pre-commit-config-unified.yaml をコピー
# - pre-commit install

# 2. 優先度2: 00-final-hourglass（pre-commit未導入）
# - Phase 7a (P0) を先に実施（pyproject.toml + Ruff）
# - .pre-commit-config-unified.yaml をコピー
# - 既存ci.ymlをバックアップして統一版で上書き
# - pre-commit install

# 3. 優先度3: 既存4プロジェクト更新
# - 既存設定をバックアップ
# - 統一版で上書き（プロジェクト固有設定は手動マージ）
# - pre-commit install
# - テストブランチで動作確認
```

## 📚 参考資料

- [Keep a Changelog](https://keepachangelog.com/en/1.1.0/)
- [Conventional Commits](https://www.conventionalcommits.org/)
- [pre-commit Documentation](https://pre-commit.com/)
- [GitHub Actions Documentation](https://docs.github.com/en/actions)
- [Ruff Documentation](https://docs.astral.sh/ruff/)

## 🔄 更新履歴

- **2025-10-14**: Phase 7b-2 完了 - 統一テンプレート作成
- **2025-10-14**: Phase 7b-3 完了 - Pre-commit設定統一化
- **2025-10-14**: Phase 7b-4 完了 - CHANGELOG検証機構追加

---

**次のステップ**: Phase 7b-5 - 6プロジェクトへの展開実施
