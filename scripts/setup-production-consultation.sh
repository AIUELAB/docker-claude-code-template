#!/bin/bash
#
# Claude Code + Codex MCP 協議システム 本番環境セットアップスクリプト
#
# このスクリプトは協議システムを本番環境で使用できるように
# セットアップします。

set -e

echo "============================================"
echo "🚀 協議システム本番環境セットアップ"
echo "============================================"

# カラー出力の定義
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# プロジェクトルート
PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJECT_ROOT"

# 1. Python環境のセットアップ
echo -e "\n${BLUE}📦 Python環境を準備中...${NC}"
if [ ! -d "venv" ]; then
    echo "仮想環境を作成します..."
    python3 -m venv venv
fi

source venv/bin/activate

# 必要なパッケージをインストール
echo -e "${BLUE}パッケージをインストール中...${NC}"
pip install -q --upgrade pip

# 本番環境用パッケージ
PACKAGES="fastapi uvicorn websockets aiofiles python-multipart jinja2"
for package in $PACKAGES; do
    pip install -q $package && echo -e "${GREEN}✓ $package${NC}" || echo -e "${RED}✗ $package${NC}"
done

# 2. ディレクトリ構造の作成
echo -e "\n${BLUE}📁 ディレクトリ構造を作成中...${NC}"
mkdir -p consultation_data
mkdir -p logs
mkdir -p templates
mkdir -p static

# 3. 設定ファイルの作成
echo -e "\n${BLUE}⚙️ 設定ファイルを作成中...${NC}"

# consultation_config.json
cat > consultation_config.json << 'EOF'
{
  "system": {
    "auto_consultation": true,
    "complexity_thresholds": {
      "risk_level": 0.4,
      "uncertainty": 2,
      "error_keywords": 2,
      "complexity": 5,
      "files": 5,
      "lines": 500
    },
    "cache": {
      "strategy": "adaptive",
      "max_size": 100,
      "ttl_hours": 24
    },
    "performance": {
      "max_concurrent": 5,
      "timeout_seconds": 60,
      "max_retries": 3
    }
  },
  "codex": {
    "profiles": {
      "safe": {
        "max_tokens": 2000,
        "temperature": 0.3
      },
      "default": {
        "max_tokens": 4000,
        "temperature": 0.5
      },
      "powerful": {
        "max_tokens": 8000,
        "temperature": 0.7
      }
    }
  },
  "dashboard": {
    "port": 8000,
    "host": "0.0.0.0",
    "enable_websocket": true,
    "max_log_entries": 100
  },
  "learning": {
    "enabled": true,
    "data_retention_days": 90,
    "min_samples_for_analysis": 10
  }
}
EOF

echo -e "${GREEN}✓ consultation_config.json 作成完了${NC}"

# 4. systemdサービスファイルの作成（Linux用）
if [[ "$OSTYPE" == "linux-gnu"* ]]; then
    echo -e "\n${BLUE}🔧 systemdサービスを作成中...${NC}"

    cat > consultation_system.service << EOF
[Unit]
Description=Claude Code + Codex MCP Consultation System
After=network.target

[Service]
Type=simple
User=$USER
WorkingDirectory=$PROJECT_ROOT
Environment="PATH=$PROJECT_ROOT/venv/bin:/usr/local/bin:/usr/bin:/bin"
ExecStart=$PROJECT_ROOT/venv/bin/python $PROJECT_ROOT/src/consultation_dashboard.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

    echo -e "${GREEN}✓ systemdサービスファイル作成完了${NC}"
    echo -e "${YELLOW}サービスをインストールするには:${NC}"
    echo "  sudo cp consultation_system.service /etc/systemd/system/"
    echo "  sudo systemctl daemon-reload"
    echo "  sudo systemctl enable consultation_system"
    echo "  sudo systemctl start consultation_system"
fi

# 5. 起動スクリプトの作成
echo -e "\n${BLUE}🚀 起動スクリプトを作成中...${NC}"

cat > start_consultation.sh << 'EOF'
#!/bin/bash

# 協議システムを起動
source venv/bin/activate

echo "🚀 協議システムを起動します..."

# ダッシュボードを起動
python src/consultation_dashboard.py &
DASHBOARD_PID=$!

echo "✅ ダッシュボード起動 (PID: $DASHBOARD_PID)"
echo "📊 http://localhost:8000 でアクセス可能"

# プロセスIDを保存
echo $DASHBOARD_PID > consultation.pid

echo ""
echo "停止するには: ./stop_consultation.sh"
EOF

chmod +x start_consultation.sh

# 停止スクリプト
cat > stop_consultation.sh << 'EOF'
#!/bin/bash

if [ -f consultation.pid ]; then
    PID=$(cat consultation.pid)
    echo "協議システムを停止します (PID: $PID)..."
    kill $PID 2>/dev/null
    rm consultation.pid
    echo "✅ 停止完了"
else
    echo "協議システムは実行されていません"
fi
EOF

chmod +x stop_consultation.sh

echo -e "${GREEN}✓ 起動/停止スクリプト作成完了${NC}"

# 6. 環境変数の確認
echo -e "\n${BLUE}🔑 環境変数を確認中...${NC}"

ENV_CHECK=true

# OpenAI API Key
if [ -n "$OPENAI_API_KEY" ] || grep -q "OPENAI_API_KEY" .env 2>/dev/null || grep -q "OPENAI_API_KEY" .env.mcp 2>/dev/null; then
    echo -e "${GREEN}✓ OPENAI_API_KEY 設定済み${NC}"
else
    echo -e "${YELLOW}⚠️ OPENAI_API_KEY が未設定${NC}"
    ENV_CHECK=false
fi

# Anthropic API Key (オプション)
if [ -n "$ANTHROPIC_API_KEY" ] || grep -q "ANTHROPIC_API_KEY" .env 2>/dev/null; then
    echo -e "${GREEN}✓ ANTHROPIC_API_KEY 設定済み${NC}"
else
    echo -e "${YELLOW}ℹ️ ANTHROPIC_API_KEY は未設定（オプション）${NC}"
fi

# 7. Codex MCPの確認
echo -e "\n${BLUE}🤖 Codex MCPサーバーを確認中...${NC}"

CODEX_PATH=""
if command -v codex &> /dev/null; then
    CODEX_PATH=$(which codex)
elif [ -x "$HOME/.local/bin/codex" ]; then
    CODEX_PATH="$HOME/.local/bin/codex"
elif [ -x "./mcp-servers/codex/codex" ]; then
    CODEX_PATH="./mcp-servers/codex/codex"
fi

if [ -n "$CODEX_PATH" ]; then
    echo -e "${GREEN}✓ Codex MCP 発見: $CODEX_PATH${NC}"

    # Codexのバージョン確認
    if $CODEX_PATH --version &>/dev/null; then
        VERSION=$($CODEX_PATH --version)
        echo -e "${GREEN}  バージョン: $VERSION${NC}"
    fi
else
    echo -e "${YELLOW}⚠️ Codex MCPが見つかりません${NC}"
    echo -e "${YELLOW}  インストール: npm install -g @openai/codex${NC}"
fi

# 8. ヘルスチェックスクリプト
echo -e "\n${BLUE}🏥 ヘルスチェックスクリプトを作成中...${NC}"

cat > health_check.sh << 'EOF'
#!/bin/bash

echo "🏥 協議システム ヘルスチェック"
echo "================================"

# Pythonモジュールのインポートチェック
echo -n "Python モジュール: "
python -c "
from src.claude_codex_consultation import ClaudeCodexConsultation
from src.claude_codex_live_integration import LiveConsultationSystem
from src.claude_code_auto_consultation import IntegratedConsultationSystem
print('✅ OK')
" 2>/dev/null || echo "❌ エラー"

# APIエンドポイントチェック（ダッシュボードが起動している場合）
if curl -s http://localhost:8000/api/metrics > /dev/null 2>&1; then
    echo "ダッシュボード: ✅ 稼働中"
else
    echo "ダッシュボード: ⚠️ 停止中"
fi

# Codex接続チェック
if command -v codex &> /dev/null; then
    echo "Codex MCP: ✅ 利用可能"
else
    echo "Codex MCP: ⚠️ 未インストール"
fi

# ディスク容量チェック
DISK_USAGE=$(df -h . | awk 'NR==2 {print $5}' | sed 's/%//')
if [ "$DISK_USAGE" -lt 90 ]; then
    echo "ディスク容量: ✅ 十分（使用率: ${DISK_USAGE}%）"
else
    echo "ディスク容量: ⚠️ 注意（使用率: ${DISK_USAGE}%）"
fi
EOF

chmod +x health_check.sh

echo -e "${GREEN}✓ ヘルスチェックスクリプト作成完了${NC}"

# 9. 最終確認
echo -e "\n${BLUE}📋 セットアップサマリー${NC}"
echo "============================================"

if [ "$ENV_CHECK" = true ] && [ -n "$CODEX_PATH" ]; then
    echo -e "${GREEN}✅ セットアップが正常に完了しました！${NC}"
    echo ""
    echo "使用方法:"
    echo "  起動: ./start_consultation.sh"
    echo "  停止: ./stop_consultation.sh"
    echo "  ヘルスチェック: ./health_check.sh"
    echo ""
    echo "ダッシュボード: http://localhost:8000"
else
    echo -e "${YELLOW}⚠️ 一部の設定が不完全です${NC}"
    [ "$ENV_CHECK" = false ] && echo "  - APIキーを設定してください"
    [ -z "$CODEX_PATH" ] && echo "  - Codex MCPをインストールしてください"
fi

echo ""
echo "============================================"
echo "詳細は README_CONSULTATION.md を参照してください"