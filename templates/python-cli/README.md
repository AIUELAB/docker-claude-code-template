# Python CLI Template

Python CLIアプリケーションのテンプレートです。

---

## 🤖 Claude Codeで開発効率10倍！

このテンプレートは **Claude Code** と組み合わせると最強です。

### Claude Codeとは？

AIアシスタントがターミナルで対話形式で開発をサポートしてくれるCLIツールです。
「○○を作りたい」と言うだけで、コードを書いてくれます。

### 📥 Claude Codeの導入（3ステップ）

**Step 1: インストール**

```bash
# macOS/Linux/WSL
curl -fsSL https://claude.ai/install.sh | bash

# Windows PowerShell
irm https://claude.ai/install.ps1 | iex

# Homebrew (macOS)
brew install --cask claude-code
```

**Step 2: 確認**

```bash
claude doctor
```

**Step 3: このプロジェクトで起動**

```bash
cd /path/to/this-project
claude
```

### 🚀 セットアップ（Claude Code使用）

Claude Codeに話しかけるだけ：

```
セットアップして
```

または `/setup` コマンドを実行

**これだけで以下が自動実行されます：**
- 仮想環境の作成
- 依存関係のインストール
- プロジェクト名のカスタマイズ
- 動作確認

---

## 📖 手動セットアップ（Claude Codeを使わない場合）

### 前提条件

- Python 3.11以上
- pip または uv（推奨）

**Pythonバージョン確認:**
```bash
python3 --version
```

### 特徴

- **Click** - コマンドライン引数の処理
- **Rich** - 色付きの美しい出力
- **pytest** - テストフレームワーク
- **Ruff** - 高速なリンター/フォーマッター

### クイックスタート

```bash
# 1. セットアップ
./scripts/setup.sh --dev

# 2. 仮想環境を有効化
source venv/bin/activate

# 3. CLIを実行
my-cli --help
my-cli hello
my-cli info
```

---

## 📁 ディレクトリ構造

```
python-cli/
├── src/
│   ├── __init__.py    # パッケージ初期化
│   ├── cli.py         # CLIエントリーポイント
│   └── main.py        # メイン処理
├── tests/
│   └── test_cli.py    # テスト
├── scripts/
│   └── setup.sh       # セットアップスクリプト
├── .claude/
│   └── commands/      # Claude Code用コマンド
├── pyproject.toml     # プロジェクト設定
├── CLAUDE.md          # Claude Code用指示書
└── README.md          # このファイル
```

---

## 🛠️ 開発コマンド

```bash
# テスト実行
pytest

# リント
ruff check src tests

# フォーマット
ruff format src tests
```

---

## 🎨 カスタマイズ

1. `pyproject.toml` でプロジェクト名を変更
2. `src/cli.py` にコマンドを追加
3. `tests/` にテストを追加

---

## ❓ 困ったら

Claude Codeに聞いてみてください：
- 「○○の機能を追加したい」
- 「エラーが出た」
- 「このコードの意味を教えて」

**初心者の質問大歓迎です！**

---

## ライセンス

MIT
