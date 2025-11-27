#!/bin/bash

# Required parameters:
# @raycast.schemaVersion 1
# @raycast.title Claude Quick Review
# @raycast.mode fullOutput

# Optional parameters:
# @raycast.icon 🔍
# @raycast.packageName Claude Code Tools
# @raycast.argument1 { "type": "text", "placeholder": "File or directory path", "optional": true }

# Documentation:
# @raycast.description Quick code review using Claude Code's review system
# @raycast.author Claude Code Team
# @raycast.authorURL https://github.com/anthropics/claude-code

PROJECT_ROOT="${1:-$(pwd)}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
MAIN_SCRIPT_DIR="$(dirname "$(dirname "$SCRIPT_DIR")")"

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m'

echo "🔍 Claude Quick Review"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

# Activate virtual environment if exists
if [ -d "$MAIN_SCRIPT_DIR/venv" ]; then
    source "$MAIN_SCRIPT_DIR/venv/bin/activate"
fi

# Run code review
if [ -f "$PROJECT_ROOT" ]; then
    echo -e "${YELLOW}Reviewing file: $PROJECT_ROOT${NC}"
    python3 -c "
import asyncio
import sys
sys.path.append('$MAIN_SCRIPT_DIR/src')
from automation.n8n_automation import get_n8n_automation

async def review():
    automation = get_n8n_automation()
    with open('$PROJECT_ROOT', 'r') as f:
        content = f.read()
    result = await automation.code_review_automation('$PROJECT_ROOT', content)
    
    if 'suggestions' in result:
        print(f\"\\n🎯 Severity: {result.get('severity', 'info')}\")
        print(\"\\n📝 Suggestions:\")
        for i, suggestion in enumerate(result['suggestions'], 1):
            print(f\"  {i}. {suggestion}\")
        if result.get('auto_fix_available'):
            print(\"\\n✨ Auto-fix available! Run with --fix flag\")
    else:
        print(\"✅ No issues found!\")

asyncio.run(review())
" 2>/dev/null || echo -e "${RED}Review failed. Ensure environment is set up.${NC}"

elif [ -d "$PROJECT_ROOT" ]; then
    echo -e "${YELLOW}Reviewing directory: $PROJECT_ROOT${NC}"
    
    # Find all code files
    file_count=$(find "$PROJECT_ROOT" -type f \( -name "*.py" -o -name "*.js" -o -name "*.ts" \) | wc -l)
    echo -e "Found ${GREEN}$file_count${NC} files to review"
    
    # Review each file
    find "$PROJECT_ROOT" -type f \( -name "*.py" -o -name "*.js" -o -name "*.ts" \) -print0 | while IFS= read -r -d '' file; do
        echo -e "\n📄 ${file#$PROJECT_ROOT/}"
        python3 -c "
import asyncio
import sys
sys.path.append('$MAIN_SCRIPT_DIR/src')
from automation.n8n_automation import get_n8n_automation

async def review():
    automation = get_n8n_automation()
    with open('$file', 'r') as f:
        content = f.read()
    result = await automation.code_review_automation('$file', content)
    if 'suggestions' in result and result['suggestions']:
        for suggestion in result['suggestions'][:3]:  # Show top 3
            print(f\"  • {suggestion}\")
    else:
        print(\"  ✓ Clean\")

asyncio.run(review())
" 2>/dev/null || echo "  ⚠️  Skipped"
    done
else
    echo -e "${RED}Invalid path: $PROJECT_ROOT${NC}"
    exit 1
fi

echo -e "\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo "✨ Review complete!"