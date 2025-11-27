#!/bin/bash

# Quick Start Script for Claude Code
# ワンコマンドで即座に開始

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
MAGENTA='\033[0;35m'
NC='\033[0m'

echo -e "${MAGENTA}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${MAGENTA}                    🚀 Claude Code Quick Start 🚀                                ${NC}"
echo -e "${MAGENTA}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"

# Step 1: Setup Python environment
echo -e "\n${CYAN}Step 1: Setting up Python environment...${NC}"
if [ ! -d "$PROJECT_ROOT/venv" ]; then
    python3 -m venv venv
    echo -e "${GREEN}✓ Virtual environment created${NC}"
else
    echo -e "${GREEN}✓ Virtual environment exists${NC}"
fi

source "$PROJECT_ROOT/venv/bin/activate"
pip install -q -r requirements.txt
echo -e "${GREEN}✓ Dependencies installed${NC}"

# Step 2: Initialize project configuration
echo -e "\n${CYAN}Step 2: Initializing project configuration...${NC}"
if [ ! -f "$PROJECT_ROOT/.superclaude.json" ]; then
    # Create default config silently
    python3 -c "
from src.superclaude_project_config import get_config_manager
manager = get_config_manager()
config = manager.create_project_config('.')
print('✓ Project configuration created')
" 2>/dev/null || echo -e "${YELLOW}⚠ Using basic configuration${NC}"
else
    echo -e "${GREEN}✓ Project configuration exists${NC}"
fi

# Step 3: AI協調分析システムの起動（最優先）
echo -e "\n${CYAN}Step 3: Starting AI Collaborative Analysis System...${NC}"
if [ ! -f "$PROJECT_ROOT/.claude_ai_consultation_enabled" ]; then
    # AI協調分析システムを有効化
    cat > "$PROJECT_ROOT/.claude_ai_consultation_enabled" << 'EOF'
# AI協調分析システム 有効化フラグ
# このファイルが存在する場合、システム起動時に自動的にAI協調分析システムが起動されます

ENABLED=true
API_PORT=8001
AUTO_START=true
CREATED_AT=$(date -u +"%Y-%m-%dT%H:%M:%SZ")
EOF
    echo -e "${GREEN}✓ AI consultation system enabled${NC}"
fi

# AI協調分析システムを起動（統合MCPマネージャー使用）
echo -e "${MAGENTA}🤝 Starting Unified MCP Management System...${NC}"
if ! lsof -i :8001 > /dev/null 2>&1; then
    # 統合MCPマネージャーで起動
    "$SCRIPT_DIR/start_unified_mcp.sh" > /dev/null 2>&1 &

    # 起動を待機
    for i in {1..10}; do
        if curl -s http://localhost:8001/health > /dev/null 2>&1; then
            echo -e "${GREEN}✓ Unified MCP system started on port 8001${NC}"
            echo -e "${BLUE}  All MCP services are now managed centrally${NC}"
            break
        fi
        sleep 1
    done
else
    echo -e "${GREEN}✓ MCP services already running${NC}"
fi

# Step 3.5: Setup MCP servers and start Serena
echo -e "\n${CYAN}Step 3.5: Setting up MCP servers and starting Serena...${NC}"
if [ ! -f "$PROJECT_ROOT/.env.mcp" ]; then
    cp "$PROJECT_ROOT/mcp-config/.env.mcp.example" "$PROJECT_ROOT/.env.mcp" 2>/dev/null || true
    echo -e "${YELLOW}⚠ Created .env.mcp - Add your API keys${NC}"
else
    echo -e "${GREEN}✓ MCP configuration exists${NC}"
fi

# Start Serena MCP server (essential for code operations)
echo -e "${BLUE}Starting Serena MCP server...${NC}"
if ! pgrep -f "serena" > /dev/null; then
    # Try to start Serena using uvx
    if command -v uvx >/dev/null 2>&1; then
        nohup uvx --from git+https://github.com/oraios/serena serena-mcp-server --project "$PROJECT_ROOT" > /dev/null 2>&1 &
        sleep 3
        if pgrep -f "serena" > /dev/null; then
            echo -e "${GREEN}✓ Serena MCP server started successfully${NC}"
        else
            echo -e "${YELLOW}⚠ Serena requires Claude restart to fully activate${NC}"
        fi
    else
        echo -e "${YELLOW}⚠ uvx not found - Install with: pip install uv${NC}"
    fi
else
    echo -e "${GREEN}✓ Serena MCP server is already running${NC}"
fi

# Step 4: Auto-initialize
echo -e "\n${CYAN}Step 4: Auto-initializing Claude Code...${NC}"
"$SCRIPT_DIR/auto-init.sh"

# Step 5: Performance benchmark
echo -e "\n${CYAN}Step 5: Running performance benchmark...${NC}"
python3 -c "
import asyncio
from src.auto_performance_tuner import get_performance_tuner

async def quick_bench():
    tuner = get_performance_tuner()
    await tuner.auto_tune()
    report = tuner.get_performance_report()
    
    print(f'  Mode: {report[\"mode\"]}')
    print(f'  Cache: {report[\"cache\"][\"hit_rate\"]}')
    print(f'  Memory: {report[\"memory_usage\"]}')
    return report

asyncio.run(quick_bench())
" 2>/dev/null || echo -e "${YELLOW}⚠ Performance tuning skipped${NC}"

# Step 6: Create VS Code tasks
echo -e "\n${CYAN}Step 6: Setting up IDE integration...${NC}"
if [ -d "$PROJECT_ROOT/.vscode" ]; then
    echo -e "${GREEN}✓ VS Code integration configured${NC}"
else
    echo -e "${YELLOW}⚠ VS Code not detected${NC}"
fi

# Step 7: Final checks
echo -e "\n${CYAN}Step 7: Running final checks...${NC}"

# Check Serena
if command -v serena >/dev/null 2>&1; then
    echo -e "${GREEN}✓ Serena MCP server available${NC}"
else
    echo -e "${YELLOW}⚠ Serena not installed - Install for best performance${NC}"
    echo -e "  Run: npm install -g @modelcontextprotocol/server-serena"
fi

# Check GitHub CLI
if command -v gh >/dev/null 2>&1; then
    echo -e "${GREEN}✓ GitHub CLI available${NC}"
else
    echo -e "${YELLOW}⚠ GitHub CLI not installed${NC}"
    echo -e "  Run: brew install gh  # macOS"
fi

# Success message
echo -e "\n${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${GREEN}                    ✨ Claude Code is Ready! ✨                                  ${NC}"
echo -e "${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"

echo -e "\n${CYAN}Quick Commands:${NC}"
echo -e "  ${BLUE}Test:${NC}     pytest tests/ -v"
echo -e "  ${BLUE}Format:${NC}   ruff format src/ tests/"
echo -e "  ${BLUE}Cache:${NC}    python -c 'from src.cache_manager import get_cache_manager; import asyncio; print(asyncio.run(get_cache_manager().get_stats()))'"
echo -e "  ${BLUE}Config:${NC}   cat .superclaude.json"

echo -e "\n${CYAN}Next Steps:${NC}"
echo -e "  1. ${YELLOW}Add API keys:${NC} vim .env.mcp"
echo -e "  2. ${YELLOW}Restart Claude:${NC} For Serena to activate"
echo -e "  3. ${YELLOW}Start coding:${NC} Open Claude Code and begin!"

# Create success marker
echo "{\"quick_start\": true, \"timestamp\": \"$(date -u +"%Y-%m-%dT%H:%M:%SZ")\"}" > "$PROJECT_ROOT/.claude_ready"

exit 0