#!/bin/bash
###############################################################################
# Tech Auto-Adopter Dashboard 起動スクリプト
###############################################################################

set -e

# プロジェクトルートに移動
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$PROJECT_ROOT"

echo "🚀 Starting Tech Auto-Adopter Dashboard..."
echo ""
echo "📍 Project Root: $PROJECT_ROOT"
echo ""

# 仮想環境の確認
if [ -d "venv" ]; then
    echo "✅ Virtual environment found"
    source venv/bin/activate
else
    echo "⚠️ Virtual environment not found. Creating..."
    python3 -m venv venv
    source venv/bin/activate
    pip install -r requirements.txt
fi

# 必要なパッケージの確認
echo ""
echo "📦 Checking required packages..."
python3 -c "import fastapi; import uvicorn" 2>/dev/null || {
    echo "⚠️ FastAPI/Uvicorn not found. Installing..."
    pip install fastapi uvicorn[standard]
}

# ダッシュボード起動
echo ""
echo "🌐 Starting dashboard server..."
echo "   - URL: http://localhost:8100"
echo "   - API Docs: http://localhost:8100/docs"
echo ""
echo "Press Ctrl+C to stop"
echo ""

# PIDファイルディレクトリ作成
mkdir -p .mcp_pids

# 環境変数の読み込み（APIキー）
if [ -f /Users/admin/Documents/key/anthropic_api_key.txt ]; then
    export ANTHROPIC_API_KEY=$(cat /Users/admin/Documents/key/anthropic_api_key.txt)
    echo "✅ ANTHROPIC_API_KEY loaded"
fi

if [ -f /Users/admin/Documents/key/OPENAI_API_KEY.txt ]; then
    export OPENAI_API_KEY=$(cat /Users/admin/Documents/key/OPENAI_API_KEY.txt)
    echo "✅ OPENAI_API_KEY loaded"
fi

# ダッシュボード起動（バックグラウンド）
nohup python3 -c "
from src.tech_auto_adopter.web.app import create_app
import uvicorn
import json
import os

# PIDファイル作成
pid = os.getpid()
pid_file = '.mcp_pids/tech_dashboard.json'
with open(pid_file, 'w') as f:
    json.dump({
        'pid': pid,
        'port': 8100,
        'status': 'running',
        'name': 'tech_dashboard'
    }, f, indent=2)

app = create_app()
uvicorn.run(app, host='0.0.0.0', port=8100, log_level='info')
" > logs/tech_dashboard.log 2>&1 &

# PID表示
DASHBOARD_PID=$!
echo "✅ Tech Dashboard started with PID: $DASHBOARD_PID"
echo "📊 Dashboard URL: http://localhost:8100"
echo "📝 Logs: logs/tech_dashboard.log"
