#!/bin/bash

echo "=== Codex MCP Server Test ==="
echo

# Check if Codex is installed
if ! command -v codex &> /dev/null; then
    echo "❌ Codex is not installed"
    exit 1
fi

echo "✅ Codex is installed: $(codex --version)"
echo

# Check if API key is configured
if [ ! -f ~/.codex/config.toml ]; then
    echo "❌ Codex configuration file not found"
    exit 1
fi

echo "✅ Codex configuration file exists"
echo

# List MCP servers configured in Codex
echo "📋 Configured MCP servers in Codex:"
codex mcp list
echo

# Test basic MCP server functionality
echo "🔧 Testing Codex MCP server..."
echo '{"jsonrpc": "2.0", "method": "initialize", "params": {"protocolVersion": "1.0.0", "capabilities": {}}, "id": 1}' | codex mcp serve 2>&1 | head -5
echo

echo "✅ Codex MCP server setup complete!"
echo
echo "To use Codex MCP server in Claude:"
echo "1. Restart Claude Desktop application"
echo "2. The 'codex' server should appear in available MCP servers"
echo "3. You can then use Codex tools to run AI-powered coding sessions"