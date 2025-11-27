#!/bin/bash

# Setup Additional MCP Servers Script
# 既存のAPIキーを活用した追加MCPサーバーのセットアップ

set -e

echo "🚀 Setting up additional MCP servers..."

# カラー出力用
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# 環境変数ファイルのパス
ENV_FILE=".env.mcp"
KEY_DIR="/Users/admin/Documents/key"

# 1. News API
if [ -f "$KEY_DIR/news_api.txt" ]; then
    echo -e "${GREEN}✅ News API key found${NC}"
    NEWS_API_KEY=$(cat "$KEY_DIR/news_api.txt")
    echo "NEWS_API_KEY=$NEWS_API_KEY" >> $ENV_FILE
fi

# 2. Twitter/X API
if [ -f "$KEY_DIR/X API Key.txt" ]; then
    echo -e "${GREEN}✅ Twitter/X API keys found${NC}"
    echo "TWITTER_API_KEY=$(cat "$KEY_DIR/X API Key.txt")" >> $ENV_FILE
    echo "TWITTER_API_SECRET=$(cat "$KEY_DIR/X API Key Secret.txt")" >> $ENV_FILE
    echo "TWITTER_ACCESS_TOKEN=$(cat "$KEY_DIR/X-Access Token.txt")" >> $ENV_FILE
    echo "TWITTER_ACCESS_SECRET=$(cat "$KEY_DIR/X-Access Token Secret.txt")" >> $ENV_FILE
    echo "TWITTER_BEARER_TOKEN=$(cat "$KEY_DIR/X-Bearer Token.txt")" >> $ENV_FILE
fi

# 3. Discord Bot
if [ -f "$KEY_DIR/Discord Bot Token.txt" ]; then
    echo -e "${GREEN}✅ Discord Bot token found${NC}"
    DISCORD_TOKEN=$(cat "$KEY_DIR/Discord Bot Token.txt")
    echo "DISCORD_BOT_TOKEN=$DISCORD_TOKEN" >> $ENV_FILE
fi

# 4. YouTube API
if [ -f "$KEY_DIR/youtube-analyzer-api-key.txt" ]; then
    echo -e "${GREEN}✅ YouTube API key found${NC}"
    YOUTUBE_KEY=$(cat "$KEY_DIR/youtube-analyzer-api-key.txt")
    echo "YOUTUBE_API_KEY=$YOUTUBE_KEY" >> $ENV_FILE
fi

# 5. Gemini API
if [ -f "$KEY_DIR/gemini-api-key.txt" ]; then
    echo -e "${GREEN}✅ Gemini API key found${NC}"
    GEMINI_KEY=$(cat "$KEY_DIR/gemini-api-key.txt")
    echo "GEMINI_API_KEY=$GEMINI_KEY" >> $ENV_FILE
fi

# 6. SerpAPI
if [ -f "$KEY_DIR/serpapi_API.txt" ]; then
    echo -e "${GREEN}✅ SerpAPI key found${NC}"
    SERPAPI_KEY=$(cat "$KEY_DIR/serpapi_API.txt")
    echo "SERPAPI_API_KEY=$SERPAPI_KEY" >> $ENV_FILE
fi

# 7. n8n
if [ -f "$KEY_DIR/n8n-key.txt" ]; then
    echo -e "${GREEN}✅ n8n API key found${NC}"
    # n8n-key.txtから必要な情報を抽出
    echo "# n8n configuration added - check n8n-key.txt for details" >> $ENV_FILE
fi

# 8. Qiita
if [ -f "$KEY_DIR/Qiita Access Token.txt" ]; then
    echo -e "${GREEN}✅ Qiita access token found${NC}"
    QIITA_TOKEN=$(cat "$KEY_DIR/Qiita Access Token.txt")
    echo "QIITA_ACCESS_TOKEN=$QIITA_TOKEN" >> $ENV_FILE
fi

# 9. Firecrawl (既存キーの確認)
if [ -f "$KEY_DIR/Firecrawl API Key.txt" ]; then
    echo -e "${GREEN}✅ Firecrawl API key found${NC}"
    FIRECRAWL_KEY=$(cat "$KEY_DIR/Firecrawl API Key.txt")
    grep -q "FIRECRAWL_API_KEY" $ENV_FILE || echo "FIRECRAWL_API_KEY=$FIRECRAWL_KEY" >> $ENV_FILE
fi

# 10. OpenAI (既存キーの確認)
if [ -f "$KEY_DIR/openai_key.txt" ]; then
    echo -e "${GREEN}✅ OpenAI API key found${NC}"
    OPENAI_KEY=$(cat "$KEY_DIR/openai_key.txt")
    grep -q "OPENAI_API_KEY" $ENV_FILE || echo "OPENAI_API_KEY=$OPENAI_KEY" >> $ENV_FILE
fi

# 11. Anthropic (既存キーの確認)
if [ -f "$KEY_DIR/anthropic_api_key.txt" ]; then
    echo -e "${GREEN}✅ Anthropic API key found${NC}"
    ANTHROPIC_KEY=$(cat "$KEY_DIR/anthropic_api_key.txt")
    grep -q "ANTHROPIC_API_KEY" $ENV_FILE || echo "ANTHROPIC_API_KEY=$ANTHROPIC_KEY" >> $ENV_FILE
fi

# MCPサーバーのインストール提案
echo ""
echo "📦 Installing recommended MCP servers..."
echo ""

# Magic MCP (21st.dev)
echo -e "${YELLOW}Installing Magic MCP for UI generation...${NC}"
npm list -g @21st-dev/magic-mcp >/dev/null 2>&1 || npm install -g @21st-dev/magic-mcp

# News MCP (if API key exists)
if [ -f "$KEY_DIR/news_api.txt" ]; then
    echo -e "${YELLOW}Installing News MCP server...${NC}"
    npm list -g @modelcontextprotocol/server-news >/dev/null 2>&1 || npm install -g @modelcontextprotocol/server-news
fi

# YouTube MCP (if API key exists)
if [ -f "$KEY_DIR/youtube-analyzer-api-key.txt" ]; then
    echo -e "${YELLOW}Installing YouTube MCP server...${NC}"
    npm list -g @modelcontextprotocol/server-youtube >/dev/null 2>&1 || npm install -g @modelcontextprotocol/server-youtube
fi

echo ""
echo -e "${GREEN}✅ Additional MCP servers setup complete!${NC}"
echo ""
echo "Next steps:"
echo "1. Update mcp-config/claude_desktop_config.json with new servers"
echo "2. Restart Claude Desktop to apply changes"
echo "3. Test new MCP servers with /mcp command"