#!/bin/bash

# Initialize Project Configuration for SuperClaude
# プロジェクト設定の初期化スクリプト

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

# Colors
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m'

echo -e "${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${CYAN}                     SuperClaude Project Configuration                            ${NC}"
echo -e "${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"

# Check if configuration already exists
if [ -f "$PROJECT_ROOT/.superclaude.json" ]; then
    echo -e "\n${YELLOW}⚠ Project configuration already exists${NC}"
    read -p "Do you want to override it? (y/n): " override
    if [ "$override" != "y" ]; then
        echo -e "${YELLOW}Using existing configuration${NC}"
        python3 -c "
from src.superclaude_project_config import get_config_manager
import json
manager = get_config_manager()
summary = manager.get_project_summary('.')
print(json.dumps(summary, indent=2))
"
        exit 0
    fi
fi

# Interactive configuration
echo -e "\n${BLUE}Let's configure your project:${NC}"

# Project name
read -p "Project name [Claude Code Template MCP]: " project_name
project_name=${project_name:-"Claude Code Template MCP"}

# Default mode
echo -e "\n${YELLOW}Select default mode:${NC}"
echo "1) orchestration (Intelligent tool selection)"
echo "2) task_management (Hierarchical task organization)"
echo "3) token_efficiency (Compressed communication)"
echo "4) introspection (Meta-cognitive analysis)"
echo "5) brainstorming (Collaborative discovery)"
read -p "Choice [1]: " mode_choice
mode_choice=${mode_choice:-1}

case $mode_choice in
    1) default_mode="orchestration" ;;
    2) default_mode="task_management" ;;
    3) default_mode="token_efficiency" ;;
    4) default_mode="introspection" ;;
    5) default_mode="brainstorming" ;;
    *) default_mode="orchestration" ;;
esac

# Performance settings
echo -e "\n${YELLOW}Performance configuration:${NC}"
read -p "Enable caching? (y/n) [y]: " enable_cache
enable_cache=${enable_cache:-y}
cache_enabled=$( [ "$enable_cache" = "y" ] && echo "true" || echo "false" )

read -p "Enable connection pooling? (y/n) [y]: " enable_pool
enable_pool=${enable_pool:-y}
pooling_enabled=$( [ "$enable_pool" = "y" ] && echo "true" || echo "false" )

read -p "Max parallel tasks [10]: " max_parallel
max_parallel=${max_parallel:-10}

# Remote MCP servers
echo -e "\n${YELLOW}Remote MCP servers:${NC}"
echo "1) disabled (Local only)"
echo "2) minimal (Essential remote servers)"
echo "3) hybrid (Local + Remote)"
echo "4) full (All servers)"
read -p "Profile [3]: " mcp_profile
mcp_profile=${mcp_profile:-3}

case $mcp_profile in
    1) remote_profile="disabled" ;;
    2) remote_profile="minimal" ;;
    3) remote_profile="hybrid" ;;
    4) remote_profile="full" ;;
    *) remote_profile="hybrid" ;;
esac

# Auto features
echo -e "\n${YELLOW}Automation settings:${NC}"
read -p "Auto-format on save? (y/n) [y]: " auto_format
auto_format=${auto_format:-y}
auto_format_enabled=$( [ "$auto_format" = "y" ] && echo "true" || echo "false" )

read -p "Auto-test on change? (y/n) [n]: " auto_test
auto_test=${auto_test:-n}
auto_test_enabled=$( [ "$auto_test" = "y" ] && echo "true" || echo "false" )

# Create configuration
echo -e "\n${YELLOW}Creating configuration...${NC}"

cat > "$PROJECT_ROOT/.superclaude.json" <<EOF
{
  "project_name": "$project_name",
  "project_path": ".",
  
  "default_flags": [
    "--parallel",
    "--delegate=auto",
    "--validate"
  ],
  
  "default_mode": "$default_mode",
  
  "mode_preferences": {
    "orchestration": $([ "$default_mode" = "orchestration" ] && echo "true" || echo "false"),
    "task_management": $([ "$default_mode" = "task_management" ] && echo "true" || echo "false"),
    "token_efficiency": $([ "$default_mode" = "token_efficiency" ] && echo "true" || echo "false"),
    "introspection": $([ "$default_mode" = "introspection" ] && echo "true" || echo "false"),
    "brainstorming": $([ "$default_mode" = "brainstorming" ] && echo "true" || echo "false")
  },
  
  "enabled_mcp_servers": [
    "serena",
    "github",
    "context7",
    "brave-search",
    "playwright",
    "firecrawl",
    "ide"
  ],
  
  "disabled_mcp_servers": [
    "filesystem"
  ],
  
  "mcp_server_config": {
    "performance": {
      "cache_enabled": $cache_enabled,
      "connection_pooling": $pooling_enabled,
      "batch_processing": true
    }
  },
  
  "preferred_tools": {
    "search": "Grep",
    "edit": "MultiEdit",
    "read": "parallel_read",
    "test": "pytest",
    "format": "ruff"
  },
  
  "tool_shortcuts": {
    "test": "pytest tests/ -v",
    "format": "ruff format src/ tests/",
    "lint": "ruff check src/ tests/ --fix",
    "typecheck": "mypy src/",
    "cache-stats": "python -c 'from src.cache_manager import get_cache_manager; import asyncio; print(asyncio.run(get_cache_manager().get_stats()))'",
    "config-info": "python -c 'from src.superclaude_project_config import get_config_manager; import json; print(json.dumps(get_config_manager().get_project_summary(\".\"), indent=2))'"
  },
  
  "max_parallel_tasks": $max_parallel,
  "token_limit": 100000,
  "auto_token_efficiency": false,
  
  "auto_format": $auto_format_enabled,
  "auto_test": $auto_test_enabled,
  "auto_commit": false,
  
  "performance_optimization": {
    "cache_enabled": $cache_enabled,
    "cache_ttl": 3600,
    "batch_size": 10,
    "connection_pool_size": 10,
    "async_operations": true
  },
  
  "remote_mcp_servers": {
    "enabled": $([ "$remote_profile" != "disabled" ] && echo "true" || echo "false"),
    "profile": "$remote_profile",
    "auto_connect": false
  },
  
  "created_at": "$(date -u +"%Y-%m-%dT%H:%M:%SZ")",
  "updated_at": "$(date -u +"%Y-%m-%dT%H:%M:%SZ")",
  "version": "3.0.0"
}
EOF

echo -e "${GREEN}✓ Configuration created successfully${NC}"

# Apply configuration
echo -e "\n${YELLOW}Applying configuration...${NC}"
python3 -c "
from src.superclaude_project_config import get_config_manager
manager = get_config_manager()
config = manager.detect_project_config('.')
if config:
    active = manager.get_active_config('.')
    manager.apply_config(active)
    print('Configuration applied')
"

# Show summary
echo -e "\n${BLUE}Configuration Summary:${NC}"
python3 -c "
from src.superclaude_project_config import get_config_manager
import json
manager = get_config_manager()
summary = manager.get_project_summary('.')
print(json.dumps(summary, indent=2))
"

# Setup cache directory
if [ "$cache_enabled" = "true" ]; then
    echo -e "\n${YELLOW}Setting up cache directory...${NC}"
    mkdir -p "$PROJECT_ROOT/.claude_cache"
    echo -e "${GREEN}✓ Cache directory created${NC}"
fi

# Apply MCP profile if needed
if [ "$remote_profile" != "disabled" ]; then
    echo -e "\n${YELLOW}Would you like to configure remote MCP servers now? (y/n)${NC}"
    read -p "Configure remote servers: " configure_remote
    if [ "$configure_remote" = "y" ]; then
        "$SCRIPT_DIR/setup-remote-mcp.sh"
    fi
fi

echo -e "\n${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${GREEN}                  Project Configuration Complete!                                 ${NC}"
echo -e "${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"

echo -e "\n${CYAN}Quick commands:${NC}"
echo "• View config: cat .superclaude.json"
echo "• Update config: vim .superclaude.json"
echo "• Config info: python -c 'from src.superclaude_project_config import get_config_manager; import json; print(json.dumps(get_config_manager().get_project_summary(\".\"), indent=2))'"
echo "• Cache stats: python -c 'from src.cache_manager import get_cache_manager; import asyncio; print(asyncio.run(get_cache_manager().get_stats()))'"

echo -e "\n${BLUE}Configuration will be automatically loaded by Claude Code${NC}"