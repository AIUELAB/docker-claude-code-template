#!/bin/bash
# Switch MCP Profile
# Usage: ./scripts/switch-mcp-profile.sh [minimal|standard|full]

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
PROFILE="${1:-standard}"

echo "🔄 Switching MCP Profile"
echo "========================"

# Validate profile
case "$PROFILE" in
    minimal|standard|full)
        ;;
    *)
        echo "❌ Invalid profile: $PROFILE"
        echo "Available profiles: minimal, standard, full"
        exit 1
        ;;
esac

# Check if profile exists
if [[ ! -f "$PROJECT_ROOT/mcp-config/profiles/$PROFILE.json" ]]; then
    echo "❌ Profile file not found: mcp-config/profiles/$PROFILE.json"
    exit 1
fi

# Copy profile to Claude settings
mkdir -p "$PROJECT_ROOT/.claude"
cp "$PROJECT_ROOT/mcp-config/profiles/$PROFILE.json" "$PROJECT_ROOT/.claude/mcp-config.json"

echo "✅ Switched to: $PROFILE"
echo ""
echo "Token Usage Estimates:"
case "$PROFILE" in
    minimal)
        echo "  ~800 tokens (XcodeBuildMCP only)"
        echo ""
        echo "Enabled MCPs:"
        echo "  - XcodeBuildMCP"
        ;;
    standard)
        echo "  ~2,600 tokens"
        echo ""
        echo "Enabled MCPs:"
        echo "  - XcodeBuildMCP"
        echo "  - GitHub"
        echo "  - Context7"
        ;;
    full)
        echo "  ~4,500 tokens"
        echo ""
        echo "Enabled MCPs:"
        echo "  - XcodeBuildMCP"
        echo "  - GitHub"
        echo "  - Context7"
        echo "  - Supabase"
        echo "  - Brave Search"
        echo "  - Fetch"
        ;;
esac

echo ""
echo "⚠️  Restart Claude Code to apply changes"
