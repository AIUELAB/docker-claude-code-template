# 開発ガイド

**対象**: Claude Code Template MCP v2.0+
**最終更新**: 2025年10月12日

---

## 📖 目次

1. [開発環境セットアップ](#開発環境セットアップ)
2. [開発コマンド](#開発コマンド)
3. [コーディング規約](#コーディング規約)
4. [テスト](#テスト)
5. [ビルドとデプロイ](#ビルドとデプロイ)
6. [CI/CD](#cicd)
7. [ベストプラクティス](#ベストプラクティス)

---

## 開発環境セットアップ

### 必要な環境

- **Python**: 3.11以上
- **Node.js**: 18以上
- **Git**: 2.30以上
- **Docker** (オプション): 最新版
- **Make**: GNU Make 4.0以上

---

### 初期セットアップ

#### 1. リポジトリのクローン

```bash
git clone https://github.com/your-username/claude-code-template-mcp.git
cd claude-code-template-mcp
```

---

#### 2. Python仮想環境の作成

```bash
# 仮想環境作成
python3 -m venv venv

# 仮想環境有効化（macOS/Linux）
source venv/bin/activate

# 仮想環境有効化（Windows）
venv\Scripts\activate
```

---

#### 3. 依存関係のインストール

```bash
# 本番用依存関係
pip install -r requirements.txt

# 開発用依存関係（テスト・リント等）
pip install -r requirements-dev.txt

# ダッシュボード依存関係（オプション）
pip install -r requirements-dashboard.txt

# Ollama依存関係（オプション - Python 3.11推奨）
pip install -r requirements-ollama.txt
```

---

#### 4. Pre-commitフックのセットアップ

```bash
# Pre-commitをインストール
pip install pre-commit

# フックをインストール
pre-commit install

# 全ファイルで実行（初回のみ）
pre-commit run --all-files
```

---

#### 5. 環境変数の設定

```bash
# .envファイルを作成
cp .env.example .env

# 必要なAPIキーを設定
vi .env
```

**主要な環境変数**:
- `OPENAI_API_KEY`: OpenAI API認証用
- `GITHUB_TOKEN`: GitHub API認証用
- `BRAVE_API_KEY`: Brave Search API認証用
- `FIRECRAWL_API_KEY`: Firecrawl API認証用

詳細: [APIキーガイド](API_KEYS_GUIDE.md)

---

## 開発コマンド

### Makefile Commands（推奨）

#### 初期セットアップ

```bash
# 仮想環境作成 + 依存関係インストール + Pre-commitセットアップ
make setup
```

---

#### コード品質チェック

```bash
# コードフォーマット（Ruff）
make format

# リントチェック（Ruff）
make lint

# 型チェック（mypy）
make type-check

# すべてのチェックを実行
make all
```

---

#### テスト

```bash
# ユニットテスト実行
make test

# カバレッジ測定
make coverage

# カバレッジレポート表示（HTML）
make coverage-html
```

---

#### MCPサーバー管理

```bash
# MCP設定を検証
make validate-mcp

# APIキーをロード
make load-keys
```

---

#### クリーンアップ

```bash
# キャッシュ・一時ファイルを削除
make clean

# 仮想環境も含めて完全削除
make clean-all
```

---

#### ヘルプ

```bash
# 利用可能なコマンドを表示
make help
```

---

### 手動コマンド

#### コードフォーマット（Ruff）

```bash
# ソースコードとテストをフォーマット
ruff format src/ tests/

# 特定のファイルのみ
ruff format src/main.py
```

---

#### リント（Ruff）

```bash
# リントチェック
ruff check src/ tests/

# 自動修正可能な問題を修正
ruff check src/ tests/ --fix

# 特定のルールのみチェック
ruff check src/ --select E,F,W
```

---

#### テスト（pytest）

```bash
# 全テスト実行
pytest tests/

# 詳細出力
pytest tests/ -v

# 特定のテストファイル
pytest tests/test_main.py

# 特定のテスト関数
pytest tests/test_main.py::test_function_name

# カバレッジ測定
pytest tests/ --cov=src --cov-report=html

# 並列実行（高速化）
pytest tests/ -n auto
```

---

#### 型チェック（mypy）

```bash
# 型チェック実行
mypy src/

# 厳格モード
mypy src/ --strict

# 特定のファイルのみ
mypy src/main.py
```

---

#### セキュリティチェック

```bash
# Bandit（セキュリティ脆弱性検出）
bandit -r src/

# pip-audit（依存関係の脆弱性）
pip-audit

# Safety（依存関係の脆弱性）
safety check
```

---

#### ドキュメント生成（MkDocs）

```bash
# ローカルサーバー起動（ライブリロード）
mkdocs serve

# ビルド
mkdocs build

# デプロイ（GitHub Pages）
mkdocs gh-deploy
```

---

## コーディング規約

### Python

#### スタイルガイド

- **PEP 8準拠**: Pythonの公式スタイルガイドに従う
- **Ruffでフォーマット**: Black互換のフォーマット
- **行長**: 100文字まで（Ruff設定）

---

#### 命名規則

| 対象 | 規則 | 例 |
|------|------|-----|
| 関数 | snake_case | `calculate_sum()` |
| 変数 | snake_case | `user_name` |
| 定数 | UPPER_SNAKE_CASE | `MAX_RETRIES` |
| クラス | PascalCase | `UserManager` |
| プライベート | 先頭にアンダースコア | `_internal_method()` |
| モジュール | snake_case | `config_manager.py` |

---

#### 型ヒント

**すべての関数に型ヒントを追加**:

```python
# 良い例
def calculate_sum(a: int, b: int) -> int:
    return a + b

# 悪い例
def calculate_sum(a, b):
    return a + b
```

**複雑な型の場合**:

```python
from typing import List, Dict, Optional, Union

def process_data(
    items: List[Dict[str, Union[str, int]]],
    config: Optional[Dict[str, str]] = None
) -> Dict[str, List[str]]:
    # 実装
    pass
```

---

#### Docstrings（Google Style）

**すべての公開関数・クラスにDocstringsを追加**:

```python
def calculate_average(numbers: List[float]) -> float:
    """数値リストの平均を計算します。

    Args:
        numbers: 平均を計算する数値のリスト

    Returns:
        計算された平均値

    Raises:
        ValueError: リストが空の場合

    Examples:
        >>> calculate_average([1.0, 2.0, 3.0])
        2.0
    """
    if not numbers:
        raise ValueError("リストが空です")
    return sum(numbers) / len(numbers)
```

---

#### エラーハンドリング

```python
# 良い例：具体的な例外を捕捉
try:
    result = process_data(data)
except ValueError as e:
    logger.error(f"データ処理エラー: {e}")
    raise
except KeyError as e:
    logger.error(f"キーが見つかりません: {e}")
    return None

# 悪い例：すべての例外を捕捉
try:
    result = process_data(data)
except:
    pass  # エラーを無視
```

---

### ファイル構成

#### プロジェクト構造

```
src/
├── __init__.py
├── main.py                 # エントリーポイント
├── config.py               # 設定管理
├── models/                 # データモデル
│   ├── __init__.py
│   └── user.py
├── services/               # ビジネスロジック
│   ├── __init__.py
│   └── user_service.py
├── utils/                  # ユーティリティ
│   ├── __init__.py
│   └── helpers.py
└── api/                    # API関連
    ├── __init__.py
    └── routes.py
```

---

#### インポート順序

```python
# 1. 標準ライブラリ
import os
import sys
from typing import List

# 2. サードパーティライブラリ
import requests
from fastapi import FastAPI

# 3. ローカルモジュール
from src.config import get_config
from src.models.user import User
```

---

## テスト

### テストの種類

#### 1. ユニットテスト

個別の関数・クラスをテスト:

```python
# tests/test_utils.py
import pytest
from src.utils.helpers import calculate_sum

def test_calculate_sum():
    assert calculate_sum(1, 2) == 3
    assert calculate_sum(-1, 1) == 0
    assert calculate_sum(0, 0) == 0

def test_calculate_sum_type_error():
    with pytest.raises(TypeError):
        calculate_sum("a", "b")
```

---

#### 2. 統合テスト

複数のコンポーネントを統合してテスト:

```python
# tests/integration/test_api.py
import pytest
from fastapi.testclient import TestClient
from src.main import app

@pytest.fixture
def client():
    return TestClient(app)

def test_health_endpoint(client):
    response = client.get("/health")
    assert response.status_code == 200
    assert response.json() == {"status": "healthy"}
```

---

#### 3. E2Eテスト

エンドツーエンドのシナリオをテスト:

```python
# tests/e2e/test_user_flow.py
def test_user_registration_flow(client):
    # ユーザー登録
    response = client.post("/users", json={"name": "test"})
    assert response.status_code == 201
    user_id = response.json()["id"]

    # ユーザー取得
    response = client.get(f"/users/{user_id}")
    assert response.status_code == 200
    assert response.json()["name"] == "test"
```

---

### テストカバレッジ目標

| 種類 | 目標カバレッジ |
|------|---------------|
| ユニットテスト | 80%以上 |
| 統合テスト | 60%以上 |
| 全体 | 70%以上 |

---

### テストのベストプラクティス

1. **AAA パターン**: Arrange（準備）、Act（実行）、Assert（検証）
2. **1テスト1検証**: 1つのテストで1つのことのみを検証
3. **テスト名の明確化**: `test_<対象>_<条件>_<期待結果>`
4. **Fixtureの活用**: 共通の準備処理をFixtureに
5. **モックの使用**: 外部依存を排除

---

## ビルドとデプロイ

### Docker

#### ローカルビルド

```bash
# Dockerイメージのビルド
docker build -t claude-code-mcp:latest .

# コンテナの実行
docker run -it --rm \
  -v $(pwd):/app \
  -e OPENAI_API_KEY=$OPENAI_API_KEY \
  claude-code-mcp:latest

# Docker Compose使用
docker-compose up -d
```

---

#### 本番デプロイ（マルチステージビルド）

```bash
# 本番用イメージのビルド
docker build -f Dockerfile.production -t claude-code-mcp:prod .

# コンテナレジストリにプッシュ
docker tag claude-code-mcp:prod registry.example.com/claude-code-mcp:prod
docker push registry.example.com/claude-code-mcp:prod
```

---

### CI/CD

#### GitHub Actions

プロジェクトには以下のワークフローが設定されています:

1. **CI Pipeline** (`.github/workflows/ci.yml`)
   - リント・テスト・型チェック
   - カバレッジ測定
   - Docker ビルド

2. **CodeQL** (`.github/workflows/codeql.yml`)
   - セキュリティ脆弱性スキャン

3. **Gitleaks** (`.github/workflows/gitleaks.yml`)
   - シークレット検出

4. **SBOM** (`.github/workflows/sbom.yml`)
   - 依存関係のリスト生成
   - 脆弱性スキャン

---

#### ワークフローのトリガー

```yaml
on:
  push:
    branches: [main, develop]
  pull_request:
    branches: [main, develop]
```

---

## ベストプラクティス

### コミットメッセージ

#### Conventional Commits形式

```
<type>(<scope>): <subject>

<body>

<footer>
```

**Type**:
- `feat`: 新機能
- `fix`: バグ修正
- `docs`: ドキュメント
- `style`: フォーマット
- `refactor`: リファクタリング
- `test`: テスト追加
- `chore`: ビルド・ツール関連

**例**:
```
feat(api): OpenAI API統合を追加

- GPT-5 Pro対応
- コスト追跡機能
- ダッシュボード実装

Closes #123
```

---

### ブランチ戦略

#### Git Flow

```
main          # 本番環境
  ↑
develop       # 開発環境
  ↑
feature/*     # 機能開発
  ↑
hotfix/*      # 緊急修正
```

**ブランチ命名規則**:
- `feature/add-openai-integration`
- `fix/memory-leak-issue`
- `docs/update-readme`
- `hotfix/critical-security-fix`

---

### コードレビュー

#### チェックリスト

- [ ] コードがPEP 8に準拠している
- [ ] 型ヒントが追加されている
- [ ] Docstringsが記載されている
- [ ] テストが追加されている
- [ ] テストが成功している
- [ ] セキュリティ問題がない
- [ ] パフォーマンス問題がない
- [ ] ドキュメントが更新されている

---

### デバッグ

#### ログ設定

```python
import logging

# ロガーの設定
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)

logger = logging.getLogger(__name__)

# 使用例
logger.info("処理を開始しました")
logger.warning("警告: リトライします")
logger.error("エラーが発生しました", exc_info=True)
```

---

#### デバッガーの使用

```python
# pdb使用
import pdb; pdb.set_trace()

# ipdb使用（推奨 - カラーハイライト付き）
import ipdb; ipdb.set_trace()

# breakpoint()使用（Python 3.7+）
breakpoint()
```

---

### パフォーマンス最適化

#### プロファイリング

```bash
# cProfile使用
python -m cProfile -o profile.stats src/main.py

# プロファイル結果の表示
python -m pstats profile.stats
```

```python
# line_profiler使用
pip install line_profiler

# @profileデコレータを追加
@profile
def expensive_function():
    # 実装
    pass

# 実行
kernprof -l -v src/main.py
```

---

### セキュリティ

#### シークレット管理

```bash
# シークレット検出
./scripts/check_no_secrets.py

# .gitignoreに追加
echo ".env" >> .gitignore
echo "*.key" >> .gitignore
```

---

#### 依存関係の脆弱性スキャン

```bash
# pip-audit
pip-audit

# Safety
safety check

# Snyk（オプション）
snyk test
```

---

## 関連ドキュメント

- [README.md](../README.md) - プロジェクト概要
- [API_KEYS_GUIDE.md](API_KEYS_GUIDE.md) - APIキー取得方法
- [TROUBLESHOOTING_GUIDE.md](TROUBLESHOOTING_GUIDE.md) - トラブルシューティング
- [CLAUDE.md](../CLAUDE.md) - AI向け指示書

---

**最終更新**: 2025年10月12日
**バージョン**: 1.0.0
