#!/bin/bash

# ===============================================
# 🔒 Secure Claude Code Startup Hook
# ===============================================
# Enhanced startup hook with comprehensive security checks
# Integrates fast mode security system for safe auto-configuration

# Color definitions
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# Script directory
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_DIR="$(dirname "$SCRIPT_DIR")"

# Startup time
echo "[$(date '+%Y-%m-%d %H:%M:%S')] 🔒 Secure startup hook initiated" | tee -a startup_hook_secure.log

# ===============================================
# 🛡️ Security Checks
# ===============================================
echo -e "${CYAN}🛡️ Running security checks...${NC}"

# Check if Python and required modules are available
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}❌ Python3 not found, cannot perform security checks${NC}"
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] ❌ Python3 not found" >> startup_hook_secure.log
    exit 1
fi

# Check if fast_mode_security module exists
if [ ! -d "$PROJECT_DIR/src/fast_mode_security" ]; then
    echo -e "${YELLOW}⚠️ Fast mode security module not found, using basic checks${NC}"
    SECURITY_MODULE_AVAILABLE=false
else
    SECURITY_MODULE_AVAILABLE=true
fi

# ===============================================
# 🔍 Environment Detection
# ===============================================
echo -e "${CYAN}🔍 Detecting environment...${NC}"

if [ "$SECURITY_MODULE_AVAILABLE" = true ]; then
    # Use advanced environment detection
    ENV_CHECK=$(python3 -c "
import sys
sys.path.insert(0, '$PROJECT_DIR/src')
from fast_mode_security.environment_detector import EnvironmentDetector

detector = EnvironmentDetector()
env, confidence = detector.detect_environment()
should_enable, reason = detector.should_enable_fast_mode()

print(f'{env.env_name}|{confidence:.2f}|{should_enable}|{reason}')
" 2>/dev/null)
    
    if [ $? -eq 0 ]; then
        IFS='|' read -r ENVIRONMENT CONFIDENCE SHOULD_ENABLE REASON <<< "$ENV_CHECK"
        echo -e "${GREEN}✅ Environment: $ENVIRONMENT (confidence: ${CONFIDENCE})${NC}"
        echo "[$(date '+%Y-%m-%d %H:%M:%S')] Environment: $ENVIRONMENT, Confidence: $CONFIDENCE" >> startup_hook_secure.log
    else
        # Fallback to basic detection
        ENVIRONMENT="unknown"
        SHOULD_ENABLE="false"
        REASON="Failed to detect environment"
        echo -e "${YELLOW}⚠️ Failed advanced detection, using fallback${NC}"
    fi
else
    # Basic environment detection
    if [[ "$PWD" == *"/var/www"* ]] || [[ "$HOSTNAME" == *"prod"* ]]; then
        ENVIRONMENT="production"
        SHOULD_ENABLE="false"
        REASON="Production environment detected"
    elif [[ "$PWD" == *"/Users/"* ]] || [[ "$PWD" == *"/home/"* ]]; then
        ENVIRONMENT="development"
        SHOULD_ENABLE="true"
        REASON="Development environment detected"
    else
        ENVIRONMENT="unknown"
        SHOULD_ENABLE="false"
        REASON="Unknown environment, defaulting to safe mode"
    fi
fi

# ===============================================
# 🚦 Fast Mode Decision
# ===============================================
echo -e "${CYAN}🚦 Fast mode decision...${NC}"

# Check for override file
OVERRIDE_FILE="$HOME/.claude/fast_mode_override"
if [ -f "$OVERRIDE_FILE" ]; then
    OVERRIDE=$(cat "$OVERRIDE_FILE")
    if [ "$OVERRIDE" = "FORCE_DISABLE" ]; then
        SHOULD_ENABLE="false"
        REASON="Fast mode forcefully disabled by override"
        echo -e "${RED}⛔ Fast mode override: DISABLED${NC}"
    elif [ "$OVERRIDE" = "FORCE_ENABLE" ]; then
        SHOULD_ENABLE="true"
        REASON="Fast mode forcefully enabled by override (use with caution)"
        echo -e "${YELLOW}⚠️ Fast mode override: ENABLED (caution)${NC}"
    fi
fi

# Apply decision
if [ "$SHOULD_ENABLE" = "true" ]; then
    echo -e "${GREEN}✅ Enabling fast mode${NC}"
    echo "  Reason: $REASON"
    
    # Set environment variable
    export CLAUDE_SKIP_ALL_PERMISSIONS=true
    
    # Create status file
    mkdir -p ~/.claude
    echo "🟢 AUTO-ACCEPT" > ~/.claude/auto-mode-status
    
    # Log the enablement
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] ✅ Fast mode ENABLED: $REASON" >> startup_hook_secure.log
    
    # Initialize fast mode controller if available
    if [ "$SECURITY_MODULE_AVAILABLE" = true ]; then
        python3 -c "
import sys
sys.path.insert(0, '$PROJECT_DIR/src')
from fast_mode_security.fast_mode_controller import FastModeController

controller = FastModeController()
print('🔒 Fast mode security controller initialized')
" 2>/dev/null
    fi
    
    # Play success sound
    if [ -f "$SCRIPT_DIR/play-approval-sound.sh" ]; then
        "$SCRIPT_DIR/play-approval-sound.sh" &
    elif [ "$(uname)" = "Darwin" ]; then
        afplay /System/Library/Sounds/Glass.aiff 2>/dev/null &
    fi
    
else
    echo -e "${YELLOW}🔒 Fast mode DISABLED for safety${NC}"
    echo "  Reason: $REASON"
    
    # Remove environment variable
    unset CLAUDE_SKIP_ALL_PERMISSIONS
    
    # Update status file
    mkdir -p ~/.claude
    echo "🔴 DISABLED" > ~/.claude/auto-mode-status
    
    # Log the disablement
    echo "[$(date '+%Y-%m-%d %H:%M:%S')] 🔒 Fast mode DISABLED: $REASON" >> startup_hook_secure.log
    
    # Play warning sound
    if [ "$(uname)" = "Darwin" ]; then
        afplay /System/Library/Sounds/Basso.aiff 2>/dev/null &
    fi
fi

# ===============================================
# 📊 Status Report
# ===============================================
echo ""
echo -e "${CYAN}═══════════════════════════════════════════════════${NC}"
echo -e "${CYAN}      🔒 Fast Mode Security Status Report          ${NC}"
echo -e "${CYAN}═══════════════════════════════════════════════════${NC}"
echo ""
echo "  Environment:    $ENVIRONMENT"
echo "  Fast Mode:      $([ "$SHOULD_ENABLE" = "true" ] && echo "✅ ENABLED" || echo "🔒 DISABLED")"
echo "  Security:       $([ "$SECURITY_MODULE_AVAILABLE" = true ] && echo "✅ Advanced" || echo "⚠️ Basic")"
echo "  Timestamp:      $(date '+%Y-%m-%d %H:%M:%S')"
echo ""

# Show recommendations
echo -e "${YELLOW}💡 Recommendations:${NC}"
if [ "$ENVIRONMENT" = "production" ]; then
    echo "  ⛔ NEVER enable fast mode in production"
    echo "  🔐 All operations require explicit approval"
    echo "  📝 Comprehensive audit logging is active"
elif [ "$ENVIRONMENT" = "development" ] || [ "$ENVIRONMENT" = "local" ]; then
    echo "  ✅ Fast mode is generally safe in development"
    echo "  💾 Regular backups are still recommended"
    echo "  👀 Review audit logs periodically"
else
    echo "  ⚠️ Unknown environment detected"
    echo "  🔒 Fast mode disabled for safety"
    echo "  🔍 Manual environment configuration recommended"
fi

echo ""
echo -e "${CYAN}═══════════════════════════════════════════════════${NC}"
echo ""

# ===============================================
# 🎯 Additional Services (if fast mode enabled)
# ===============================================
if [ "$SHOULD_ENABLE" = "true" ]; then
    # SuperClaude commands (if exists)
    if [ -f "$SCRIPT_DIR/superclaude-startup-commands.sh" ]; then
        echo -e "${CYAN}🚀 Activating SuperClaude Ultra Think mode...${NC}"
        source "$SCRIPT_DIR/superclaude-startup-commands.sh"
    fi
    
    # Serena MCP Server (if exists)
    if [ -f "$SCRIPT_DIR/start_serena_server.py" ]; then
        echo -e "${CYAN}🔌 Starting Serena MCP server...${NC}"
        python3 "$SCRIPT_DIR/start_serena_server.py" &
        SERENA_PID=$!
        sleep 3
        
        if ps -p $SERENA_PID > /dev/null; then
            echo -e "${GREEN}✅ Serena MCP server started (PID: $SERENA_PID)${NC}"
        fi
    fi
    
    # Ultra Think sync (if exists and in correct directory)
    if [ -f "/Users/admin/Documents/AIUELAB/001-final-hourglass/auto_startup_sync_optimized.py" ]; then
        echo -e "${CYAN}🔄 Starting Ultra Think database sync...${NC}"
        (
            cd /Users/admin/Documents/AIUELAB/001-final-hourglass
            python auto_startup_sync_optimized.py &
        )
    fi
fi

# ===============================================
# 📝 Audit Log Summary
# ===============================================
if [ "$SECURITY_MODULE_AVAILABLE" = true ]; then
    # Show recent security events if any
    python3 -c "
import sys
sys.path.insert(0, '$PROJECT_DIR/src')
from fast_mode_security.audit_logger import AuditLogger

logger = AuditLogger()
stats = logger.get_statistics()

if stats['total_events'] > 0:
    print('\n📝 Recent Security Events:')
    print(f\"  Total Events: {stats['total_events']}\")
    print(f\"  Blocked: {stats['blocked_operations']}\")
    print(f\"  Security Events: {stats['security_events']}\")
    
logger.close()
" 2>/dev/null
fi

# ===============================================
# 🔧 Quick Commands
# ===============================================
echo ""
echo -e "${YELLOW}🔧 Quick Commands:${NC}"
echo "  • Check status:  python -m src.fast_mode_security.fast_mode_controller status"
echo "  • Enable:        python -m src.fast_mode_security.fast_mode_controller enable"
echo "  • Disable:       python -m src.fast_mode_security.fast_mode_controller disable"
echo "  • View logs:     tail -f startup_hook_secure.log"
echo ""

# Completion
echo -e "${GREEN}✅ Secure startup hook completed${NC}"
echo "[$(date '+%Y-%m-%d %H:%M:%S')] ✅ Secure startup completed" >> startup_hook_secure.log

exit 0