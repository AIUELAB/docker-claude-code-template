#!/bin/bash
# Generate .env.mcp from key files
# Usage: ./scripts/generate-env-mcp.sh [project-name]

KEY_DIR="/Users/admin/Documents/key"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
OUTPUT_FILE="$PROJECT_ROOT/.env.mcp"

# Get project name from argument or directory name
PROJECT_NAME="${1:-$(basename "$PROJECT_ROOT")}"

echo "🔧 Generating .env.mcp from key files"
echo "Key directory: $KEY_DIR"
echo "Project name: $PROJECT_NAME"
echo "Output: $OUTPUT_FILE"
echo ""

# Start with header
cat > "$OUTPUT_FILE" << 'EOF'
# iOS Development MCP Environment Variables
# Auto-generated from /Users/admin/Documents/key/
# Generated at:
EOF

echo "# $(date)" >> "$OUTPUT_FILE"
echo "" >> "$OUTPUT_FILE"

# GitHub Token
echo "# GitHub Integration" >> "$OUTPUT_FILE"
if [[ -f "$KEY_DIR/GITHUB_PAT_key.txt" ]]; then
    GITHUB_TOKEN=$(cat "$KEY_DIR/GITHUB_PAT_key.txt" | tr -d '\n')
    echo "GITHUB_TOKEN=$GITHUB_TOKEN" >> "$OUTPUT_FILE"
    echo "  ✅ GITHUB_TOKEN"
else
    echo "# GITHUB_TOKEN=your_token_here" >> "$OUTPUT_FILE"
    echo "  ⚠️ GITHUB_TOKEN (not found)"
fi
echo "" >> "$OUTPUT_FILE"

# Brave Search
echo "# Brave Search" >> "$OUTPUT_FILE"
if [[ -f "$KEY_DIR/Brave Search API Key 3.txt" ]]; then
    BRAVE_API_KEY=$(cat "$KEY_DIR/Brave Search API Key 3.txt" | tr -d '\n')
    echo "BRAVE_API_KEY=$BRAVE_API_KEY" >> "$OUTPUT_FILE"
    echo "  ✅ BRAVE_API_KEY"
elif [[ -f "$KEY_DIR/Brave Search API Key.txt" ]]; then
    BRAVE_API_KEY=$(cat "$KEY_DIR/Brave Search API Key.txt" | tr -d '\n')
    echo "BRAVE_API_KEY=$BRAVE_API_KEY" >> "$OUTPUT_FILE"
    echo "  ✅ BRAVE_API_KEY"
else
    echo "# BRAVE_API_KEY=your_key_here" >> "$OUTPUT_FILE"
    echo "  ⚠️ BRAVE_API_KEY (not found)"
fi
echo "" >> "$OUTPUT_FILE"

# Supabase - INTENTIONALLY DISABLED BY DEFAULT
# Security: Templates should not auto-connect to any database
# Users must manually configure .env.mcp after copying this template
echo "# Supabase (手動設定が必要)" >> "$OUTPUT_FILE"
echo "# ⚠️ セキュリティのため、Supabaseキーは自動読み込みされません" >> "$OUTPUT_FILE"
echo "# 以下のコメントを解除して、あなたのプロジェクトの値を設定してください" >> "$OUTPUT_FILE"
echo "# SUPABASE_URL=https://your-project.supabase.co" >> "$OUTPUT_FILE"
echo "# SUPABASE_ANON_KEY=your_anon_key_here" >> "$OUTPUT_FILE"
echo "# SUPABASE_SERVICE_ROLE_KEY=your_service_role_key_here" >> "$OUTPUT_FILE"
echo "  ℹ️  Supabase: 手動設定が必要（セキュリティのため自動読み込み無効）"
echo "" >> "$OUTPUT_FILE"

# Anthropic
echo "# Anthropic (Claude)" >> "$OUTPUT_FILE"
if [[ -f "$KEY_DIR/anthropic_api_key.txt" ]]; then
    ANTHROPIC_API_KEY=$(cat "$KEY_DIR/anthropic_api_key.txt" | tr -d '\n')
    echo "ANTHROPIC_API_KEY=$ANTHROPIC_API_KEY" >> "$OUTPUT_FILE"
    echo "  ✅ ANTHROPIC_API_KEY"
else
    echo "# ANTHROPIC_API_KEY=your_key_here" >> "$OUTPUT_FILE"
    echo "  ⚠️ ANTHROPIC_API_KEY (not found)"
fi
echo "" >> "$OUTPUT_FILE"

# OpenAI
echo "# OpenAI" >> "$OUTPUT_FILE"
if [[ -f "$KEY_DIR/OPENAI_API_KEY.txt" ]]; then
    OPENAI_API_KEY=$(cat "$KEY_DIR/OPENAI_API_KEY.txt" | tr -d '\n')
    echo "OPENAI_API_KEY=$OPENAI_API_KEY" >> "$OUTPUT_FILE"
    echo "  ✅ OPENAI_API_KEY"
else
    echo "# OPENAI_API_KEY=your_key_here" >> "$OUTPUT_FILE"
    echo "  ⚠️ OPENAI_API_KEY (not found)"
fi
echo "" >> "$OUTPUT_FILE"

# Firecrawl
echo "# Firecrawl" >> "$OUTPUT_FILE"
if [[ -f "$KEY_DIR/Firecrawl API Key.txt" ]]; then
    FIRECRAWL_API_KEY=$(cat "$KEY_DIR/Firecrawl API Key.txt" | tr -d '\n')
    echo "FIRECRAWL_API_KEY=$FIRECRAWL_API_KEY" >> "$OUTPUT_FILE"
    echo "  ✅ FIRECRAWL_API_KEY"
else
    echo "# FIRECRAWL_API_KEY=your_key_here" >> "$OUTPUT_FILE"
fi
echo "" >> "$OUTPUT_FILE"

# XcodeBuild MCP settings
echo "# XcodeBuild MCP" >> "$OUTPUT_FILE"
echo "XCODEBUILDMCP_DYNAMIC_TOOLS=true" >> "$OUTPUT_FILE"
echo "" >> "$OUTPUT_FILE"

echo ""
echo "✅ Generated: $OUTPUT_FILE"
echo ""
echo "⚠️  Security Note: .env.mcp is in .gitignore and will not be committed"
