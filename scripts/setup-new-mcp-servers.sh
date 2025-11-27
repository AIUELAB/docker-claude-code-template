#!/bin/bash

# ======================================================================
# Setup script for new MCP servers (2025 latest additions)
# ======================================================================

set -euo pipefail

# Colors for output
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN} Setting up New MCP Servers (2025)${NC}"
echo -e "${GREEN}========================================${NC}"

# Function to check if a command exists
command_exists() {
    command -v "$1" >/dev/null 2>&1
}

# Function to install npm package globally
install_npm_package() {
    local package=$1
    local name=$2
    
    echo -e "${YELLOW}Installing ${name}...${NC}"
    if npm list -g "$package" >/dev/null 2>&1; then
        echo -e "${GREEN}✓ ${name} already installed${NC}"
    else
        npm install -g "$package" || {
            echo -e "${RED}✗ Failed to install ${name}${NC}"
            return 1
        }
        echo -e "${GREEN}✓ ${name} installed successfully${NC}"
    fi
}

# Check prerequisites
echo -e "\n${YELLOW}Checking prerequisites...${NC}"
if ! command_exists npm; then
    echo -e "${RED}✗ npm is not installed. Please install Node.js first.${NC}"
    exit 1
fi

if ! command_exists npx; then
    echo -e "${RED}✗ npx is not installed. Please install Node.js first.${NC}"
    exit 1
fi

echo -e "${GREEN}✓ Prerequisites satisfied${NC}"

# Install new MCP servers
echo -e "\n${YELLOW}Installing new MCP servers...${NC}"

# Composio - Multi-service integration hub
echo -e "\n${YELLOW}1. Composio MCP Server${NC}"
echo "   - Connects to 100+ services (Gmail, Linear, Notion, Jira, etc.)"
echo "   - OAuth/API Key/JWT authentication management"
echo "   - Pre-built connectors for instant integration"
install_npm_package "@composio/mcp" "Composio MCP"

# Apidog - API development and testing
echo -e "\n${YELLOW}2. Apidog MCP Server${NC}"
echo "   - OpenAPI specification auto-loading"
echo "   - Endpoint data and schema instant access"
echo "   - API design to testing one-stop solution"
install_npm_package "apidog-mcp-server" "Apidog MCP"

# Notion - Knowledge base integration
echo -e "\n${YELLOW}3. Notion MCP Server${NC}"
echo "   - Document management and Wiki functionality"
echo "   - Database features for project management"
echo "   - Real-time collaboration"
install_npm_package "@notionhq/notion-mcp-server" "Notion MCP"

# Excel - Spreadsheet operations
echo -e "\n${YELLOW}4. Excel MCP Server${NC}"
echo "   - Data analysis and report generation"
echo "   - CSV import/export"
echo "   - Complex calculations and visualization"
install_npm_package "@negokaz/excel-mcp-server" "Excel MCP"

# Check for missing servers
echo -e "\n${YELLOW}Note: The following servers require remote configuration:${NC}"
echo "   - Linear (Issue tracking) - Configure as remote MCP server"
echo "   - Sentry (Error monitoring) - Configure as remote MCP server"
echo "   - These will be configured through the remote MCP setup"

# Environment variables setup
echo -e "\n${YELLOW}Setting up environment variables...${NC}"
ENV_FILE="../mcp-config/.env.mcp"
ENV_EXAMPLE="../mcp-config/.env.mcp.example"

if [ ! -f "$ENV_FILE" ]; then
    if [ -f "$ENV_EXAMPLE" ]; then
        cp "$ENV_EXAMPLE" "$ENV_FILE"
        echo -e "${GREEN}✓ Created .env.mcp from template${NC}"
    else
        echo -e "${RED}✗ .env.mcp.example not found${NC}"
    fi
else
    echo -e "${GREEN}✓ .env.mcp already exists${NC}"
fi

# Display required API keys
echo -e "\n${YELLOW}========================================${NC}"
echo -e "${YELLOW} Required API Keys Configuration${NC}"
echo -e "${YELLOW}========================================${NC}"
echo ""
echo "Please configure the following API keys in .env.mcp:"
echo ""
echo "1. COMPOSIO_API_KEY - Get from https://composio.dev/api-keys"
echo "2. APIDOG_API_KEY - Get from Apidog account settings"
echo "3. APIDOG_PROJECT_ID - Get from Apidog project settings"
echo "4. NOTION_API_KEY - Get from https://www.notion.so/my-integrations"
echo "5. LINEAR_API_KEY - Get from https://linear.app/settings/api"
echo "6. SENTRY_AUTH_TOKEN - Get from https://sentry.io/settings/account/api/auth-tokens/"
echo ""

# Configuration validation
echo -e "\n${YELLOW}Validating configuration...${NC}"
CONFIG_FILE="../mcp-config/claude_desktop_config.json"

if [ -f "$CONFIG_FILE" ]; then
    if grep -q '"composio"' "$CONFIG_FILE" && \
       grep -q '"apidog"' "$CONFIG_FILE" && \
       grep -q '"notion"' "$CONFIG_FILE" && \
       grep -q '"excel"' "$CONFIG_FILE"; then
        echo -e "${GREEN}✓ All new MCP servers are configured in claude_desktop_config.json${NC}"
    else
        echo -e "${RED}✗ Some MCP servers are missing from configuration${NC}"
    fi
else
    echo -e "${RED}✗ claude_desktop_config.json not found${NC}"
fi

echo -e "\n${GREEN}========================================${NC}"
echo -e "${GREEN} Setup Complete!${NC}"
echo -e "${GREEN}========================================${NC}"
echo ""
echo "Next steps:"
echo "1. Configure API keys in .env.mcp"
echo "2. Restart Claude Desktop application"
echo "3. Test the new MCP servers with /mcp command"
echo ""
echo "For remote MCP servers (Linear, Sentry), run:"
echo "  ./setup-remote-mcp.sh"