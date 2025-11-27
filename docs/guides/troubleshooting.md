# トラブルシューティングガイド

**対象**: Claude Code Template MCP v2.0+
**最終更新**: 2025年10月12日

---

## 📖 目次

1. [MCPサーバー関連](#mcpサーバー関連)
2. [APIキーエラー](#apiキーエラー)
3. [Python環境エラー](#python環境エラー)
4. [依存関係エラー](#依存関係エラー)
5. [Docker関連](#docker関連)
6. [OpenAI統合関連](#openai統合関連)
7. [KAIROS関連](#kairos関連)
8. [パフォーマンス問題](#パフォーマンス問題)
9. [よくある質問（FAQ)](#よくある質問faq)

---

## MCPサーバー関連

### 問題1: MCPサーバーが動作しない

#### 症状

```
Error: MCP server 'github' failed to connect
```

---

#### 原因

1. Node.jsバージョンが古い（18未満）
2. MCPサーバーがインストールされていない
3. Claude Desktopの設定が正しくない

---

#### 解決策

**ステップ1: Node.jsバージョン確認**

```bash
# バージョン確認（18以上必要）
node --version
# v20.10.0 ✅

# 古い場合は更新
brew upgrade node  # macOS
# または nodenv/nvm使用
```

---

**ステップ2: MCPサーバー再インストール**

```bash
# 基本MCPサーバー
cd mcp-config
bash setup-mcp.sh

# 追加MCPサーバー
bash setup-additional-mcp.sh
```

---

**ステップ3: Claude Desktop設定確認**

```bash
# macOS
cat ~/Library/Application\ Support/Claude/claude_desktop_config.json

# 設定をコピー（念のためバックアップ後）
cp ~/Library/Application\ Support/Claude/claude_desktop_config.json \
   ~/Library/Application\ Support/Claude/claude_desktop_config.json.backup

cp mcp-config/claude_desktop_config.json \
   ~/Library/Application\ Support/Claude/
```

---

**ステップ4: Claude Desktop再起動**

1. Claude Desktopを完全終了
2. 再起動
3. `/mcp`コマンドでサーバー一覧確認

---

### 問題2: Serena MCPが起動しない

#### 症状

```
Error: Serena MCP server failed to start
uvx: command not found
```

---

#### 原因

- `uv`がインストールされていない
- Serenaのリポジトリにアクセスできない

---

#### 解決策

**オプション1: uvをインストール（推奨）**

```bash
# macOS/Linux
curl -LsSf https://astral.sh/uv/install.sh | sh

# または Homebrew
brew install uv

# uvxコマンドが使えることを確認
uvx --version
```

---

**オプション2: ローカルインストールに切り替え**

```bash
# Serenaをローカルにクローン
git clone https://github.com/oraios/serena ~/serena
cd ~/serena
pip install -e .

# claude_desktop_config.jsonを編集
# "command": "uvx" → "command": "python"
# "args": ["--from", "git+https://github.com/oraios/serena", "serena-mcp-server"]
#      → ["~/serena/src/serena_mcp_server.py"]
```

---

### 問題3: Smitheryサーバーがインストールできない

#### 症状

```
Error: Failed to install MCP server from Smithery
```

---

#### 原因

- SMITHERY_API_KEYが設定されていない
- インターネット接続が不安定

---

#### 解決策

**ステップ1: APIキー設定確認**

```bash
# 環境変数確認
echo $SMITHERY_API_KEY

# .env.mcpに設定
echo 'SMITHERY_API_KEY=sm_xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx' >> .env.mcp
source .env.mcp
```

---

**ステップ2: Smithery CLIで直接インストール**

```bash
# Smithery CLIでインストール
npx @smithery/cli install [server-name] --client claude

# 例: obsidian MCPサーバー
npx @smithery/cli install obsidian --client claude
```

---

## APIキーエラー

### 問題4: GitHub Token認証エラー

#### 症状

```
Error: Bad credentials (401)
```

---

#### 原因

- GitHub Tokenが無効または期限切れ
- 環境変数が設定されていない

---

#### 解決策

**ステップ1: トークンの確認**

```bash
# 環境変数を確認
echo $GITHUB_TOKEN

# .env.mcpを確認
cat .env.mcp | grep GITHUB_TOKEN
```

---

**ステップ2: トークンの動作確認**

```bash
# GitHub APIで確認
curl -H "Authorization: token $GITHUB_TOKEN" \
  https://api.github.com/user

# 正常な場合はユーザー情報が表示される
```

---

**ステップ3: 新しいトークンを生成**

1. <https://github.com/settings/tokens> にアクセス
2. 古いトークンを削除
3. 新しいトークンを生成（scopes: repo, workflow, read:org）
4. `.env.mcp`を更新

```bash
# .env.mcpを更新
vi .env.mcp
# GITHUB_TOKEN=ghp_NEW_TOKEN_HERE

# 再読み込み
source .env.mcp
```

---

### 問題5: OpenAI API Key エラー

#### 症状

```
openai.error.AuthenticationError: Incorrect API key provided
```

---

#### 原因

- APIキーが間違っている
- APIキーが期限切れ
- 使用量制限に達している

---

#### 解決策

**ステップ1: APIキーの確認**

```bash
# 環境変数を確認
echo $OPENAI_API_KEY

# 正しい形式: sk-proj-xxxxxxxxxxxxxxxxxxxxxxxxxxxxxxxx
```

---

**ステップ2: OpenAI Platformで確認**

1. <https://platform.openai.com/api-keys> にアクセス
2. キーが有効か確認
3. 使用量制限を確認（Billing → Usage）

---

**ステップ3: 新しいキーを生成**

1. **Create new secret key** をクリック
2. キー名を入力
3. `.env.mcp`を更新

```bash
echo 'OPENAI_API_KEY=sk-proj-NEW_KEY_HERE' >> .env.mcp
source .env.mcp
```

---

## Python環境エラー

### 問題6: ModuleNotFoundError

#### 症状

```
ModuleNotFoundError: No module named 'fastapi'
```

---

#### 原因

- 依存関係がインストールされていない
- 間違った仮想環境を使用している

---

#### 解決策

**ステップ1: 仮想環境を確認**

```bash
# 仮想環境が有効か確認
which python
# /path/to/project/venv/bin/python ✅

# 有効でない場合は有効化
source venv/bin/activate
```

---

**ステップ2: 依存関係を再インストール**

```bash
# requirements.txtから再インストール
pip install -r requirements.txt

# 開発用依存関係も
pip install -r requirements-dev.txt
```

---

**ステップ3: 仮想環境を再作成（最終手段）**

```bash
# 古い仮想環境を削除
deactivate
rm -rf venv

# 新しい仮想環境を作成
python3 -m venv venv
source venv/bin/activate

# 依存関係をインストール
pip install --upgrade pip
pip install -r requirements.txt
```

---

### 問題7: Python バージョンエラー

#### 症状

```
SyntaxError: invalid syntax (Python 3.9 required, but 3.8 is being used)
```

---

#### 原因

- Pythonバージョンが古い（3.11未満）

---

#### 解決策

**ステップ1: Pythonバージョン確認**

```bash
python3 --version
# Python 3.11.7 ✅
```

---

**ステップ2: Pythonを更新**

```bash
# macOS (Homebrew)
brew install python@3.11

# または pyenv使用
pyenv install 3.11.7
pyenv global 3.11.7
```

---

**ステップ3: 新しいバージョンで仮想環境を作成**

```bash
python3.11 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

---

## 依存関係エラー

### 問題8: 依存関係の競合

#### 症状

```
ERROR: Cannot install package-a and package-b because these package versions have conflicting dependencies.
```

---

#### 原因

- パッケージ間で依存関係が競合している

---

#### 解決策

**ステップ1: 依存関係ツリーを確認**

```bash
pip install pipdeptree
pipdeptree
```

---

**ステップ2: 競合パッケージを特定**

```bash
# 競合を表示
pipdeptree --warn conflict
```

---

**ステップ3: requirements.txtを修正**

```bash
# バージョンを明示的に指定
vi requirements.txt

# 例: httpx のバージョンを固定
httpx==0.27.0
```

---

**ステップ4: 依存関係を再インストール**

```bash
pip uninstall package-a package-b -y
pip install -r requirements.txt
```

---

### 問題9: pip-audit の脆弱性警告

#### 症状

```
Found 5 known vulnerabilities in 3 packages
```

---

#### 原因

- 依存関係に既知の脆弱性がある

---

#### 解決策

**ステップ1: 脆弱性の詳細を確認**

```bash
pip-audit --desc
```

---

**ステップ2: パッケージを更新**

```bash
# 特定のパッケージを更新
pip install --upgrade vulnerable-package

# 全パッケージを更新（慎重に）
pip install --upgrade -r requirements.txt
```

---

**ステップ3: requirements.txtを更新**

```bash
# 現在のバージョンを保存
pip freeze > requirements.txt
```

---

## Docker関連

### 問題10: Dockerビルドエラー

#### 症状

```
ERROR: failed to solve: process "/bin/sh -c pip install -r requirements.txt" did not complete successfully
```

---

#### 原因

- Dockerイメージ内で依存関係のインストールに失敗

---

#### 解決策

**ステップ1: キャッシュをクリア**

```bash
# キャッシュなしでビルド
docker build --no-cache -t claude-code-mcp:latest .
```

---

**ステップ2: Dockerfileを確認**

```dockerfile
# Pythonバージョンを確認
FROM python:3.11-slim

# 依存関係インストール前にpipを更新
RUN pip install --upgrade pip
```

---

**ステップ3: ローカルで依存関係をテスト**

```bash
# ローカルで同じ環境を再現
docker run -it --rm python:3.11-slim bash
pip install -r requirements.txt
```

---

### 問題11: Docker Composeが起動しない

#### 症状

```
ERROR: for claude-code-mcp  Cannot start service app: driver failed programming external connectivity
```

---

#### 原因

- ポートが既に使用されている

---

#### 解決策

**ステップ1: ポート使用状況を確認**

```bash
# ポート8000を使用しているプロセスを確認
lsof -i :8000

# 必要であれば停止
kill -9 <PID>
```

---

**ステップ2: docker-compose.ymlでポートを変更**

```yaml
services:
  app:
    ports:
      - "8080:8000"  # 8000 → 8080 に変更
```

---

## OpenAI統合関連

### 問題12: ダッシュボードが起動しない

#### 症状

```
ModuleNotFoundError: No module named 'streamlit'
```

---

#### 原因

- ダッシュボード依存関係がインストールされていない

---

#### 解決策

```bash
# ダッシュボード依存関係をインストール
pip install -r requirements-dashboard.txt

# ダッシュボードを起動
./bin/openai-cost-dashboard
```

---

### 問題13: コスト追跡が動作しない

#### 症状

```
sqlite3.OperationalError: no such table: usage_records
```

---

#### 原因

- データベースが初期化されていない

---

#### 解決策

```bash
# データベースを初期化
python -c "from src.openai_cost_tracker import OpenAICostTracker; OpenAICostTracker().initialize_database()"

# テストデータを生成
python scripts/test_openai_cost_system.py
```

---

### 問題14: GraphQL APIが動作しない

#### 症状

```
TypeError: 'NoneType' object is not callable
```

---

#### 原因

- Strawberry GraphQLの設定エラー

---

#### 解決策

```bash
# Strawberry GraphQLを再インストール
pip uninstall strawberry-graphql -y
pip install strawberry-graphql[fastapi]

# サーバーを再起動
./bin/openai-graphql
```

---

## KAIROS関連

### 問題15: KAIROSダッシュボードが表示されない

#### 症状

```
streamlit.errors.StreamlitCommandException: port 8502 is already in use
```

---

#### 原因

- ポート8502が使用されている

---

#### 解決策

**オプション1: 既存プロセスを停止**

```bash
# ポート8502を使用しているプロセスを確認
lsof -i :8502

# 停止
kill -9 <PID>

# ダッシュボードを再起動
./bin/kairos-dashboard
```

---

**オプション2: 別のポートを使用**

```bash
# ポートを指定して起動
./bin/kairos-dashboard --port 8503
```

---

### 問題16: セッションが保存されない

#### 症状

```
Warning: Serena MCP not available, using local storage
```

---

#### 原因

- Serena MCPが起動していない

---

#### 解決策

```bash
# Serena MCPの状態を確認
# Claude Codeで '/mcp' を入力

# Serena MCPを再起動
# claude_desktop_config.json でSerenaを有効化
# Claude Desktopを再起動
```

---

## パフォーマンス問題

### 問題17: 起動が遅い

#### 症状

- プロジェクトの起動に30秒以上かかる

---

#### 原因

- すべてのMCPサーバーが起動している
- 大量の依存関係

---

#### 解決策

**オプション1: プロファイルを切り替え**

```bash
# standardプロファイルに切り替え（軽量版）
./scripts/switch-profile.sh standard

# 次回起動時から有効
./scripts/unified_claude_startup.sh
```

---

**オプション2: 不要なMCPサーバーを無効化**

```bash
# claude_desktop_config.json で不要なサーバーをコメントアウト
vi ~/Library/Application\ Support/Claude/claude_desktop_config.json

# 例: playwrightを無効化
# "playwright": {
#   "disabled": true
# }
```

---

### 問題18: メモリ不足

#### 症状

```
MemoryError: Unable to allocate memory
```

---

#### 原因

- advancedプロファイルで多くのサービスが起動している

---

#### 解決策

```bash
# standardプロファイルに切り替え
./scripts/switch-profile.sh standard

# システムモニタでメモリ使用量を確認
# macOS
Activity Monitor → Memory

# Linux
free -h
```

---

## よくある質問（FAQ）

### Q1: Claude Desktopが認識しない

**A**: 設定ファイルのパスを確認してください

```bash
# macOS
ls ~/Library/Application\ Support/Claude/claude_desktop_config.json

# 存在しない場合はコピー
cp mcp-config/claude_desktop_config.json \
   ~/Library/Application\ Support/Claude/
```

---

### Q2: MCPサーバーが一部だけ動作する

**A**: claude_desktop_config.jsonのJSON構文エラーを確認

```bash
# JSON構文チェック
python -m json.tool ~/Library/Application\ Support/Claude/claude_desktop_config.json

# エラーがあれば修正
```

---

### Q3: APIレート制限エラー

**A**: レート制限を超えています。待機するか、APIキーをアップグレード

```bash
# GitHub API: 5,000 requests/hour (認証済み)
# Brave Search: 2,000 requests/month (無料プラン)
# OpenAI API: RPM/TPM制限（プランによる）
```

---

### Q4: 環境変数が反映されない

**A**: ターミナルを再起動するか、環境変数を再読み込み

```bash
# 再読み込み
source .env.mcp

# または
export $(cat .env.mcp | xargs)
```

---

### Q5: Dockerコンテナ内でAPIキーが使えない

**A**: Docker実行時に環境変数を渡す

```bash
docker run -it --rm \
  -e OPENAI_API_KEY=$OPENAI_API_KEY \
  -e GITHUB_TOKEN=$GITHUB_TOKEN \
  claude-code-mcp:latest
```

---

### Q6: テストが失敗する

**A**: 依存関係とAPIキーを確認

```bash
# 依存関係を再インストール
pip install -r requirements-dev.txt

# APIキーを設定
source .env.mcp

# テストを再実行
pytest tests/ -v
```

---

### Q7: ログを確認したい

**A**: 各サービスのログファイルを確認

```bash
# MCPサーバーログ（Claude Desktop）
# macOS: ~/Library/Logs/Claude/mcp*.log

# OpenAI統合ログ
cat .openai_cost/alerts/alerts.log

# KAIROSログ
cat .kairos/SESSION_LOG.md
```

---

### Q8: プロジェクトをリセットしたい

**A**: クリーンインストール手順

```bash
# 仮想環境を削除
rm -rf venv

# キャッシュを削除
rm -rf __pycache__ .pytest_cache .mypy_cache

# データベースを削除（注意: データが失われます）
rm -rf .openai_cost/usage.db
rm -rf .kairos/

# 再セットアップ
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

---

### Q9: サポートが必要

**A**: 以下のリソースを利用

1. **GitHub Issues**: <https://github.com/your-username/claude-code-template-mcp/issues>
2. **ドキュメント**: `docs/` ディレクトリ
3. **MCP公式**: <https://modelcontextprotocol.io/>
4. **Claude Code Docs**: <https://docs.anthropic.com/claude-code>

---

### Q10: このガイドに載っていない問題

**A**: 以下の手順で調査

1. **ログを確認**: エラーメッセージから原因を特定
2. **環境を確認**: Python/Node.js/依存関係のバージョン
3. **再現手順を記録**: 同じエラーが再現するか確認
4. **Issue作成**: 詳細な情報を添えてGitHub Issueを作成

---

## 関連ドキュメント

- [README.md](../README.md) - プロジェクト概要
- [DEVELOPMENT_GUIDE.md](DEVELOPMENT_GUIDE.md) - 開発ガイド
- [API_KEYS_GUIDE.md](API_KEYS_GUIDE.md) - APIキー取得方法
- [CLAUDE.md](../CLAUDE.md) - AI向け指示書

---

**最終更新**: 2025年10月12日
**バージョン**: 1.0.0
