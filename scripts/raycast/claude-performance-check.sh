#!/bin/bash

# Required parameters:
# @raycast.schemaVersion 1
# @raycast.title Claude Performance Check
# @raycast.mode fullOutput

# Optional parameters:
# @raycast.icon ⚡
# @raycast.packageName Claude Code Tools

# Documentation:
# @raycast.description Check Claude Code performance metrics and optimization status
# @raycast.author Claude Code Team
# @raycast.authorURL https://github.com/anthropics/claude-code

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
MAIN_SCRIPT_DIR="$(dirname "$(dirname "$SCRIPT_DIR")")"

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m'

echo "⚡ Claude Performance Check"
echo "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

# Activate virtual environment
if [ -d "$MAIN_SCRIPT_DIR/venv" ]; then
    source "$MAIN_SCRIPT_DIR/venv/bin/activate"
fi

# Run performance check
python3 -c "
import asyncio
import sys
import psutil
import json
sys.path.append('$MAIN_SCRIPT_DIR')

from src.auto_performance_tuner import get_performance_tuner
from src.cache_manager import get_cache_manager

async def check_performance():
    # Get performance tuner
    tuner = get_performance_tuner()
    
    # Get current performance report
    report = tuner.get_performance_report()
    
    print(f\"\\n🎯 Performance Mode: {report['mode'].upper()}\")
    print(f\"   Startup Time: {report['startup_time']}\")
    
    # Cache statistics
    cache = report['cache']
    print(f\"\\n📊 Cache Statistics:\")
    print(f\"   Size: {cache['size']}/{cache['max_size']}\")
    print(f\"   Hit Rate: {cache['hit_rate']}\")
    print(f\"   Hits: {cache['hits']} | Misses: {cache['misses']}\")
    
    # Memory usage
    print(f\"\\n💾 Memory Usage: {report['memory_usage']}\")
    
    # System resources
    cpu_percent = psutil.cpu_percent(interval=1)
    memory = psutil.virtual_memory()
    
    print(f\"\\n🖥️  System Resources:\")
    print(f\"   CPU: {cpu_percent}%\")
    print(f\"   RAM: {memory.percent}% ({memory.used/1024/1024/1024:.1f}GB / {memory.total/1024/1024/1024:.1f}GB)\")
    
    # Run benchmark
    print(f\"\\n⚡ Running Quick Benchmark...\")
    benchmark = await tuner.benchmark()
    
    print(f\"\\n📈 Benchmark Results:\")
    print(f\"   Cache Ops/sec: {benchmark['cache_ops_per_sec']:.0f}\")
    print(f\"   Memory Alloc: {benchmark['memory_alloc_time']*1000:.2f}ms\")
    print(f\"   File I/O: {benchmark['file_io_time']*1000:.2f}ms\")
    
    # Recommendations
    print(f\"\\n💡 Recommendations:\")
    if cache['hit_rate'].rstrip('%').replace('.', '').isdigit():
        hit_rate = float(cache['hit_rate'].rstrip('%'))
        if hit_rate < 50:
            print(f\"   ⚠️  Low cache hit rate - consider warming cache\")
    
    if cpu_percent > 80:
        print(f\"   ⚠️  High CPU usage - reduce parallel operations\")
    
    if memory.percent > 80:
        print(f\"   ⚠️  High memory usage - clear cache or restart\")
    
    if report['mode'] == 'standard' and benchmark['cache_ops_per_sec'] < 1000:
        print(f\"   💡 Consider switching to 'fast' or 'ultra' mode\")
    
    if not any([hit_rate < 50 if 'hit_rate' in locals() else False, 
                cpu_percent > 80, 
                memory.percent > 80]):
        print(f\"   ✅ System running optimally!\")

asyncio.run(check_performance())
" || echo -e "${RED}Performance check failed${NC}"

echo -e "\n━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

# Quick actions
echo -e "\n${CYAN}Quick Actions:${NC}"
echo "  • Clear cache: cmd+shift+p → 'Claude: Clear Cache'"
echo "  • Switch mode: Edit .superclaude.json → performance_mode"
echo "  • Restart: Restart VS Code/Cursor"