#!/bin/bash
# MCP Setup Script for iOS Development
# Usage: ./mcp-config/setup-mcp.sh [profile]
# Profiles: minimal, standard (default), full

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
PROFILE="${1:-standard}"

echo "🔧 iOS MCP Setup Script"
echo "========================"
echo "Profile: $PROFILE"
echo ""

# Check if profile exists
if [[ ! -f "$SCRIPT_DIR/profiles/$PROFILE.json" ]]; then
    echo "❌ Error: Profile '$PROFILE' not found"
    echo "Available profiles: minimal, standard, full"
    exit 1
fi

# Check for .env.mcp
if [[ ! -f "$PROJECT_ROOT/.env.mcp" ]]; then
    echo "⚠️  Warning: .env.mcp not found"
    echo "Creating from template..."
    cp "$PROJECT_ROOT/.env.mcp.example" "$PROJECT_ROOT/.env.mcp"
    echo "📝 Please edit .env.mcp and add your API keys"
    echo ""
fi

# Check Node.js
if ! command -v node &> /dev/null; then
    echo "❌ Error: Node.js is required"
    echo "Install from: https://nodejs.org/"
    exit 1
fi

# Check Xcode
if ! command -v xcodebuild &> /dev/null; then
    echo "❌ Error: Xcode is required"
    echo "Install from: App Store"
    exit 1
fi

echo "📦 Installing MCP servers..."
echo ""

# Read profile and install MCPs
if [[ "$PROFILE" == "minimal" ]]; then
    echo "Installing XcodeBuildMCP..."
    npm install -g @anthropic/xcodebuild-mcp 2>/dev/null || npx -y @anthropic/xcodebuild-mcp --version

elif [[ "$PROFILE" == "standard" ]]; then
    echo "Installing XcodeBuildMCP..."
    npm install -g @anthropic/xcodebuild-mcp 2>/dev/null || npx -y @anthropic/xcodebuild-mcp --version
    echo "Installing GitHub MCP..."
    npm install -g @modelcontextprotocol/server-github 2>/dev/null || npx -y @modelcontextprotocol/server-github --version
    echo "Installing Context7 MCP..."
    npm install -g @context7/mcp-server 2>/dev/null || npx -y @context7/mcp-server --version

elif [[ "$PROFILE" == "full" ]]; then
    echo "Installing XcodeBuildMCP..."
    npm install -g @anthropic/xcodebuild-mcp 2>/dev/null || npx -y @anthropic/xcodebuild-mcp --version
    echo "Installing GitHub MCP..."
    npm install -g @modelcontextprotocol/server-github 2>/dev/null || npx -y @modelcontextprotocol/server-github --version
    echo "Installing Context7 MCP..."
    npm install -g @context7/mcp-server 2>/dev/null || npx -y @context7/mcp-server --version
    echo "Installing Supabase MCP..."
    npm install -g @modelcontextprotocol/server-supabase 2>/dev/null || npx -y @modelcontextprotocol/server-supabase --version
    echo "Installing Brave Search MCP..."
    npm install -g @modelcontextprotocol/server-brave-search 2>/dev/null || npx -y @modelcontextprotocol/server-brave-search --version
    echo "Installing Fetch MCP..."
    pip install mcp-server-fetch 2>/dev/null || uvx mcp-server-fetch --version
fi

# Copy profile to Claude settings
mkdir -p "$PROJECT_ROOT/.claude"
cp "$SCRIPT_DIR/profiles/$PROFILE.json" "$PROJECT_ROOT/.claude/mcp-config.json"

echo ""
echo "✅ MCP Setup Complete!"
echo ""
echo "Profile: $PROFILE"
echo "Config: .claude/mcp-config.json"
echo ""
echo "Token Usage Estimates:"
case "$PROFILE" in
    minimal)
        echo "  ~800 tokens (XcodeBuildMCP only)"
        ;;
    standard)
        echo "  ~2,600 tokens (XcodeBuildMCP + GitHub + Context7)"
        ;;
    full)
        echo "  ~4,500 tokens (All MCPs including Supabase)"
        ;;
esac
echo ""
echo "📖 Next steps:"
echo "  1. Edit .env.mcp with your API keys"
echo "  2. Restart Claude Code"
echo "  3. Run: /mcp to verify MCP status"
