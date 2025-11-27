#!/bin/bash

# Required parameters:
# @raycast.schemaVersion 1
# @raycast.title Claude Session Manager
# @raycast.mode fullOutput

# Optional parameters:
# @raycast.icon 💾
# @raycast.packageName Claude Code Tools
# @raycast.argument1 { "type": "dropdown", "placeholder": "Action", "data": [{"title": "List", "value": "list"}, {"title": "Save", "value": "save"}, {"title": "Load", "value": "load"}, {"title": "Clean", "value": "clean"}] }
# @raycast.argument2 { "type": "text", "placeholder": "Session name (optional)", "optional": true }

# Documentation:
# @raycast.description Manage Claude Code sessions
# @raycast.author Claude Code Team
# @raycast.authorURL https://github.com/anthropics/claude-code

ACTION="$1"
SESSION_NAME="$2"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
MAIN_SCRIPT_DIR="$(dirname "$(dirname "$SCRIPT_DIR")")"

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
RED='\033[0;31m'
NC='\033[0m'

echo "💾 Claude Session Manager"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

# Activate virtual environment
if [ -d "$MAIN_SCRIPT_DIR/venv" ]; then
    source "$MAIN_SCRIPT_DIR/venv/bin/activate"
fi

case "$ACTION" in
    "list")
        echo -e "\n${BLUE}📋 Available Sessions:${NC}"
        python3 -c "
import sys
import json
from pathlib import Path
sys.path.append('$MAIN_SCRIPT_DIR')
from src.session_manager import SessionManager

manager = SessionManager()
sessions = manager.list_sessions_sync()

if sessions:
    for session in sessions:
        status = '🟢' if session.get('active') else '⚪'
        size = session.get('size', 0) / 1024
        print(f\"  {status} {session['name']:<20} {size:.1f}KB  {session.get('created', 'unknown')}\")
else:
    print('  No sessions found')
"
        ;;
        
    "save")
        if [ -z "$SESSION_NAME" ]; then
            SESSION_NAME="session_$(date +%Y%m%d_%H%M%S)"
        fi
        
        echo -e "\n${YELLOW}💾 Saving session: $SESSION_NAME${NC}"
        python3 -c "
import asyncio
import sys
sys.path.append('$MAIN_SCRIPT_DIR')
from src.session_manager import SessionManager

async def save():
    manager = SessionManager()
    result = await manager.save_session('$SESSION_NAME')
    if result:
        print('✅ Session saved successfully')
        print(f\"   Path: {result['path']}\")
        print(f\"   Size: {result['size']/1024:.1f}KB\")
    else:
        print('❌ Failed to save session')

asyncio.run(save())
"
        ;;
        
    "load")
        if [ -z "$SESSION_NAME" ]; then
            echo -e "${RED}❌ Session name required for loading${NC}"
            exit 1
        fi
        
        echo -e "\n${YELLOW}📂 Loading session: $SESSION_NAME${NC}"
        python3 -c "
import asyncio
import sys
sys.path.append('$MAIN_SCRIPT_DIR')
from src.session_manager import SessionManager

async def load():
    manager = SessionManager()
    result = await manager.load_session('$SESSION_NAME')
    if result:
        print('✅ Session loaded successfully')
        print(f\"   Cache entries: {result.get('cache_entries', 0)}\")
        print(f\"   Settings restored: {result.get('settings_restored', False)}\")
    else:
        print('❌ Failed to load session')

asyncio.run(load())
"
        ;;
        
    "clean")
        echo -e "\n${YELLOW}🧹 Cleaning old sessions...${NC}"
        python3 -c "
import asyncio
import sys
from datetime import datetime, timedelta
sys.path.append('$MAIN_SCRIPT_DIR')
from src.session_manager import SessionManager

async def clean():
    manager = SessionManager()
    # Clean sessions older than 7 days
    cutoff = datetime.now() - timedelta(days=7)
    
    sessions = manager.list_sessions_sync()
    cleaned = 0
    
    for session in sessions:
        try:
            created = datetime.fromisoformat(session.get('created', ''))
            if created < cutoff:
                await manager.delete_session(session['name'])
                cleaned += 1
                print(f\"   Deleted: {session['name']}\")
        except:
            pass
    
    print(f\"\\n✅ Cleaned {cleaned} old sessions\")

asyncio.run(clean())
"
        ;;
        
    *)
        echo -e "${RED}Unknown action: $ACTION${NC}"
        exit 1
        ;;
esac

echo -e "\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

# Show current status
echo -e "\n${CYAN}Current Status:${NC}"
python3 -c "
import sys
from pathlib import Path
sys.path.append('$MAIN_SCRIPT_DIR')
from src.cache_manager import get_cache_manager

cache = get_cache_manager()
stats = cache.get_stats()
print(f\"  Cache: {stats['memory_size']}/{stats['memory_max_size']} entries\")
print(f\"  Hit Rate: {stats['hit_rate']}\")
"