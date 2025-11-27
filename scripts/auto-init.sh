#!/bin/bash

# Auto-initialization script for Claude Code with SuperClaude Framework
# SuperClaudeフレームワーク統合自動起動・設定スクリプト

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

echo -e "${CYAN}🚀 Claude Code Auto-Initialization with SuperClaude Framework${NC}"

# SuperClaudeフレームワークチェック
if [ -d "$PROJECT_ROOT/.claude" ]; then
    echo -e "${MAGENTA}✨ SuperClaude Framework detected${NC}"
    export SUPERCLAUDE_ENABLED=true
fi

# 1. プロジェクト設定の自動検出
if [ -f "$PROJECT_ROOT/.superclaude.json" ]; then
    echo -e "${GREEN}✓ Project configuration detected${NC}"
    
    # Extract settings
    PROFILE=$(jq -r '.remote_mcp_servers.profile // "hybrid"' "$PROJECT_ROOT/.superclaude.json")
    CACHE_ENABLED=$(jq -r '.performance_optimization.cache_enabled // true' "$PROJECT_ROOT/.superclaude.json")
    MAX_PARALLEL=$(jq -r '.max_parallel_tasks // 10' "$PROJECT_ROOT/.superclaude.json")
    AUTO_FORMAT=$(jq -r '.auto_format // true' "$PROJECT_ROOT/.superclaude.json")
    
    echo -e "${BLUE}  Profile: $PROFILE${NC}"
    echo -e "${BLUE}  Cache: $CACHE_ENABLED${NC}"
    echo -e "${BLUE}  Parallel Tasks: $MAX_PARALLEL${NC}"
else
    echo -e "${YELLOW}⚠ No project configuration found, using defaults${NC}"
    
    # Create default configuration
    cat > "$PROJECT_ROOT/.superclaude.json" <<EOF
{
  "project_name": "$(basename "$PROJECT_ROOT")",
  "project_path": ".",
  "default_mode": "orchestration",
  "enabled_mcp_servers": ["serena", "github"],
  "performance_optimization": {
    "cache_enabled": true,
    "connection_pooling": true,
    "async_operations": true
  },
  "remote_mcp_servers": {
    "profile": "hybrid"
  },
  "max_parallel_tasks": 10,
  "auto_format": true,
  "version": "3.0.0"
}
EOF
    PROFILE="hybrid"
    CACHE_ENABLED=true
    MAX_PARALLEL=10
    echo -e "${GREEN}✓ Created default configuration${NC}"
fi

# 2. プロジェクトタイプの自動検出
detect_project_type() {
    if [ -f "$PROJECT_ROOT/package.json" ]; then
        echo "node"
    elif [ -f "$PROJECT_ROOT/pyproject.toml" ] || [ -f "$PROJECT_ROOT/setup.py" ]; then
        echo "python"
    elif [ -f "$PROJECT_ROOT/Cargo.toml" ]; then
        echo "rust"
    elif [ -f "$PROJECT_ROOT/go.mod" ]; then
        echo "go"
    else
        echo "generic"
    fi
}

PROJECT_TYPE=$(detect_project_type)
echo -e "${BLUE}📦 Project type: $PROJECT_TYPE${NC}"

# 3. プロジェクトサイズの分析
FILE_COUNT=$(find "$PROJECT_ROOT" -type f -name "*.py" -o -name "*.js" -o -name "*.ts" -o -name "*.rs" 2>/dev/null | wc -l)
echo -e "${BLUE}📊 Project size: $FILE_COUNT source files${NC}"

# 4. パフォーマンスモードの自動設定
if [ $FILE_COUNT -gt 1000 ]; then
    PERFORMANCE_MODE="ultra"
    echo -e "${YELLOW}⚡ Ultra performance mode enabled (large project)${NC}"
elif [ $FILE_COUNT -gt 100 ]; then
    PERFORMANCE_MODE="fast"
    echo -e "${GREEN}⚡ Fast mode enabled${NC}"
else
    PERFORMANCE_MODE="standard"
    echo -e "${BLUE}⚡ Standard mode${NC}"
fi

# 5. 環境変数の設定
export CLAUDE_PROJECT_ROOT="$PROJECT_ROOT"
export CLAUDE_PROJECT_TYPE="$PROJECT_TYPE"
export CLAUDE_PERFORMANCE_MODE="$PERFORMANCE_MODE"
export CLAUDE_CACHE_ENABLED="$CACHE_ENABLED"
export CLAUDE_MAX_PARALLEL_TASKS="$MAX_PARALLEL"
export CLAUDE_AUTO_FORMAT="$AUTO_FORMAT"
export PYTHONPATH="$PROJECT_ROOT/src:$PYTHONPATH"

# 6. キャッシュディレクトリの準備
if [ "$CACHE_ENABLED" = "true" ]; then
    mkdir -p "$PROJECT_ROOT/.claude_cache"
    echo -e "${GREEN}✓ Cache directory ready${NC}"
fi

# 7. セッションの復元
if [ -d "$PROJECT_ROOT/.sessions" ] && [ -f "$PROJECT_ROOT/.sessions/last_session.json" ]; then
    echo -e "${CYAN}♻️ Restoring last session...${NC}"
    python3 -c "
from src.session_manager import SessionManager
import asyncio

async def restore():
    manager = SessionManager()
    session = await manager.load_last_session()
    if session:
        print('  Session restored:', session.session_id)
        return True
    return False

asyncio.run(restore())
" 2>/dev/null || echo -e "${YELLOW}  No previous session to restore${NC}"
fi

# 8. MCPサーバーの段階的起動
echo -e "\n${CYAN}🔧 Starting MCP servers...${NC}"

# Phase 1: Essential servers (Serena)
if [[ " ${PROFILE} " =~ " hybrid " ]] || [[ " ${PROFILE} " =~ " full " ]] || [[ " ${PROFILE} " =~ " standard " ]]; then
    echo -e "${BLUE}  Phase 1: Starting Serena...${NC}"
    
    # Check if Serena needs to be started
    if ! pgrep -f "serena" > /dev/null; then
        # Start Serena in background
        echo -e "${BLUE}  Starting Serena MCP server...${NC}"
        nohup uvx --from git+https://github.com/oraios/serena serena-mcp-server --project "$PROJECT_ROOT" > /dev/null 2>&1 &
        sleep 3
        if pgrep -f "serena" > /dev/null; then
            echo -e "${GREEN}  ✓ Serena started successfully${NC}"
        else
            echo -e "${YELLOW}  ⚠ Serena may require Claude restart to activate${NC}"
        fi
    else
        echo -e "${GREEN}  ✓ Serena is running${NC}"
    fi
fi

# Phase 2: Important servers (GitHub, Memory) - Background
if [[ " ${PROFILE} " =~ " hybrid " ]] || [[ " ${PROFILE} " =~ " full " ]]; then
    (
        sleep 2
        echo -e "${BLUE}  Phase 2: Loading GitHub, Memory...${NC}"
        # Additional MCP server starts would go here
    ) &
fi

# 9. パフォーマンス最適化の適用
echo -e "\n${CYAN}⚡ Applying performance optimizations...${NC}"

python3 -c "
import asyncio
from src.performance_optimizer import get_memory_cache, get_connection_pool
from src.cache_manager import get_cache_manager

async def optimize():
    # Pre-warm cache
    cache = get_cache_manager()
    
    # Set performance mode
    mode = '$PERFORMANCE_MODE'
    if mode == 'ultra':
        cache.memory_max_size = 500
        pool = get_connection_pool()
        pool.max_connections = 20
        print('  ✓ Ultra performance mode activated')
    elif mode == 'fast':
        cache.memory_max_size = 200
        print('  ✓ Fast mode activated')
    else:
        print('  ✓ Standard mode activated')
    
    # Pre-warm common patterns
    common_keys = [
        ('project_type', '$PROJECT_TYPE'),
        ('project_root', '$PROJECT_ROOT'),
        ('performance_mode', mode)
    ]
    await cache.warmup(common_keys)
    
    stats = cache.get_stats()
    print(f'  Cache: {stats[\"memory_size\"]}/{stats[\"memory_max_size\"]} items')

asyncio.run(optimize())
" 2>/dev/null || echo -e "${YELLOW}  Performance optimization skipped${NC}"

# 10. プロジェクト固有の設定適用
echo -e "\n${CYAN}🔧 Applying project configuration...${NC}"

python3 -c "
from src.superclaude_project_config import get_config_manager

manager = get_config_manager()
config = manager.detect_project_config('$PROJECT_ROOT')
if config:
    active = manager.get_active_config('$PROJECT_ROOT')
    manager.apply_config(active)
    print('  ✓ Project configuration applied')
    
    # Show shortcuts
    if config.tool_shortcuts:
        print('  Available shortcuts:')
        for name, cmd in list(config.tool_shortcuts.items())[:5]:
            print(f'    • {name}: {cmd[:50]}...' if len(cmd) > 50 else f'    • {name}: {cmd}')
" 2>/dev/null || echo -e "${YELLOW}  Configuration application skipped${NC}"

# 11. 起動完了通知
echo -e "\n${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${GREEN}✨ Claude Code Ready!${NC}"
echo -e "${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"

echo -e "\n${CYAN}Status:${NC}"
echo -e "  📦 Project: $(basename "$PROJECT_ROOT") ($PROJECT_TYPE)"
echo -e "  ⚡ Performance: $PERFORMANCE_MODE mode"
echo -e "  🔧 MCP Profile: $PROFILE"
echo -e "  💾 Cache: $CACHE_ENABLED"
echo -e "  🔄 Parallel Tasks: $MAX_PARALLEL"

if [ "$FILE_COUNT" -gt 1000 ]; then
    echo -e "\n${YELLOW}💡 Tip: Large project detected. Consider using:${NC}"
    echo -e "  • --uc flag for ultra-compressed output"
    echo -e "  • --delegate for parallel processing"
fi

# Create marker file for VS Code integration
echo "{\"initialized\": true, \"timestamp\": \"$(date -u +"%Y-%m-%dT%H:%M:%SZ")\", \"mode\": \"$PERFORMANCE_MODE\"}" > "$PROJECT_ROOT/.claude_initialized"

# 12. AI協調分析システムの自動起動（有効化されている場合）
if [ -f "$PROJECT_ROOT/.claude_ai_consultation_enabled" ]; then
    echo -e "\n${MAGENTA}🤝 AI Collaborative Analysis System${NC}"
    echo -e "${BLUE}  Starting Claude Code + Codex MCP consultation system...${NC}"

    # Check if already running
    if ! lsof -i :8001 > /dev/null 2>&1; then
        cd "$PROJECT_ROOT"
        ./scripts/start_unified_mcp.sh > /dev/null 2>&1 &

        # Wait for startup
        for i in {1..5}; do
            if curl -s http://localhost:8001/health > /dev/null 2>&1; then
                echo -e "${GREEN}  ✓ AI consultation system started${NC}"
                echo -e "${BLUE}  • API: http://localhost:8001${NC}"
                echo -e "${BLUE}  • All tasks will be automatically consulted with Codex MCP${NC}"
                break
            fi
            sleep 1
        done
    else
        echo -e "${GREEN}  ✓ AI consultation system already running${NC}"
    fi
fi

exit 0