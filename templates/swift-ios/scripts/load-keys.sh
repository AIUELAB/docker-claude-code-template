#!/bin/bash
# Load API keys from /Users/admin/Documents/key/
# Usage: source ./scripts/load-keys.sh

KEY_DIR="/Users/admin/Documents/key"

echo "🔑 Loading API keys from $KEY_DIR"
echo ""

# GitHub Token
if [[ -f "$KEY_DIR/GITHUB_PAT_key.txt" ]]; then
    export GITHUB_TOKEN=$(cat "$KEY_DIR/GITHUB_PAT_key.txt" | tr -d '\n')
    echo "  ✅ GITHUB_TOKEN loaded"
else
    echo "  ⚠️ GITHUB_PAT_key.txt not found"
fi

# Brave Search API Key
if [[ -f "$KEY_DIR/Brave Search API Key.txt" ]]; then
    export BRAVE_API_KEY=$(cat "$KEY_DIR/Brave Search API Key.txt" | tr -d '\n')
    echo "  ✅ BRAVE_API_KEY loaded"
elif [[ -f "$KEY_DIR/Brave Search API Key 3.txt" ]]; then
    export BRAVE_API_KEY=$(cat "$KEY_DIR/Brave Search API Key 3.txt" | tr -d '\n')
    echo "  ✅ BRAVE_API_KEY loaded (from Key 3)"
else
    echo "  ⚠️ Brave Search API Key not found"
fi

# Supabase
if [[ -f "$KEY_DIR/supabase-001-final-hourglass-episode-database-url.txt" ]]; then
    export SUPABASE_URL=$(cat "$KEY_DIR/supabase-001-final-hourglass-episode-database-url.txt" | tr -d '\n')
    echo "  ✅ SUPABASE_URL loaded"
fi

if [[ -f "$KEY_DIR/supabase-001-final-hourglass-episode-database-service-role.txt" ]]; then
    export SUPABASE_SERVICE_ROLE_KEY=$(cat "$KEY_DIR/supabase-001-final-hourglass-episode-database-service-role.txt" | tr -d '\n')
    echo "  ✅ SUPABASE_SERVICE_ROLE_KEY loaded"
fi

if [[ -f "$KEY_DIR/supabase-001-final-hourglass-episode-database-api-key.txt" ]]; then
    export SUPABASE_ANON_KEY=$(cat "$KEY_DIR/supabase-001-final-hourglass-episode-database-api-key.txt" | tr -d '\n')
    echo "  ✅ SUPABASE_ANON_KEY loaded"
fi

# Anthropic API Key
if [[ -f "$KEY_DIR/anthropic_api_key.txt" ]]; then
    export ANTHROPIC_API_KEY=$(cat "$KEY_DIR/anthropic_api_key.txt" | tr -d '\n')
    echo "  ✅ ANTHROPIC_API_KEY loaded"
else
    echo "  ⚠️ anthropic_api_key.txt not found"
fi

# OpenAI API Key
if [[ -f "$KEY_DIR/OPENAI_API_KEY.txt" ]]; then
    export OPENAI_API_KEY=$(cat "$KEY_DIR/OPENAI_API_KEY.txt" | tr -d '\n')
    echo "  ✅ OPENAI_API_KEY loaded"
else
    echo "  ⚠️ OPENAI_API_KEY.txt not found"
fi

# Firecrawl API Key
if [[ -f "$KEY_DIR/Firecrawl API Key.txt" ]]; then
    export FIRECRAWL_API_KEY=$(cat "$KEY_DIR/Firecrawl API Key.txt" | tr -d '\n')
    echo "  ✅ FIRECRAWL_API_KEY loaded"
fi

# Figma API Key
if [[ -f "$KEY_DIR/Figma API Key.txt" ]]; then
    export FIGMA_API_KEY=$(cat "$KEY_DIR/Figma API Key.txt" | tr -d '\n')
    echo "  ✅ FIGMA_API_KEY loaded"
fi

echo ""
echo "✅ Key loading complete"
echo ""
echo "Loaded environment variables:"
echo "  GITHUB_TOKEN:            ${GITHUB_TOKEN:+set}"
echo "  BRAVE_API_KEY:           ${BRAVE_API_KEY:+set}"
echo "  SUPABASE_URL:            ${SUPABASE_URL:+set}"
echo "  SUPABASE_SERVICE_ROLE_KEY: ${SUPABASE_SERVICE_ROLE_KEY:+set}"
echo "  ANTHROPIC_API_KEY:       ${ANTHROPIC_API_KEY:+set}"
echo "  OPENAI_API_KEY:          ${OPENAI_API_KEY:+set}"
