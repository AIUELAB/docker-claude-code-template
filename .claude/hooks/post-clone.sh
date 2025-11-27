#!/bin/bash
# Claude Code プロジェクトクローン後フック
# このスクリプトはプロジェクトをクローン/フォークした後に自動実行されます

set -e  # エラー時に停止

PROJECT_ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$PROJECT_ROOT"

echo "🎉 AIUELABプロジェクトへようこそ！"
echo ""
echo "📦 初期セットアップを開始します..."
echo ""

# 1. Python仮想環境の確認と作成
if [ ! -d "venv" ]; then
    echo "🐍 Python仮想環境を作成中..."
    python3 -m venv venv
    source venv/bin/activate
    pip install --upgrade pip
    pip install -r requirements.txt
    echo "✅ Python環境セットアップ完了"
else
    echo "✅ Python仮想環境は既に存在します"
    source venv/bin/activate
fi

echo ""

# 2. 必要なディレクトリ作成
echo "📁 必要なディレクトリを作成中..."
mkdir -p .session
mkdir -p .rca_kaizen
mkdir -p .pdca
mkdir -p .tech_cache
mkdir -p .mcp_pids
mkdir -p logs
mkdir -p bin
echo "✅ ディレクトリ作成完了"

echo ""

# 3. KAIROS CLI確認
if [ -x ./bin/kairos ]; then
    echo "✅ KAIROS CLI準備完了"
else
    echo "⚠️ KAIROS CLIが見つかりません - スキップします"
fi

echo ""

# 4. 環境変数ファイルの確認
if [ ! -f .env ]; then
    if [ -f .env.example ]; then
        echo "📝 .envファイルを作成中..."
        cp .env.example .env
        echo "⚠️  .envファイルを編集してAPIキーを設定してください"
    else
        echo "⚠️  .env.exampleが見つかりません"
    fi
else
    echo "✅ .envファイルは既に存在します"
fi

echo ""

# 5. 統合MCP管理システムの初期化
echo "🔧 統合MCP管理システムを初期化中..."
python3 scripts/mcp-unified-manager.py status || true

echo ""
echo "✨ 初期セットアップが完了しました！"
echo ""
echo "📚 次のステップ："
echo "  1. .envファイルを編集してAPIキーを設定"
echo "  2. python3 scripts/mcp-unified-manager.py start  - システム起動"
echo "  3. ./bin/kairos version                          - KAIROS CLI確認"
echo ""
echo "💡 ドキュメント: CLAUDE.md を参照してください"
echo ""
