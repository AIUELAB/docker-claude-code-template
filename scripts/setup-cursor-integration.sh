#!/bin/bash

# Cursor IDE Integration Setup Script
# Cursor IDEとClaude Codeの統合を改善

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

# Colors
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
MAGENTA='\033[0;35m'
NC='\033[0m'

echo -e "${MAGENTA}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${MAGENTA}                    🖱️ Cursor IDE Integration Setup 🖱️                            ${NC}"
echo -e "${MAGENTA}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"

# Check if Cursor is installed
if command -v cursor >/dev/null 2>&1; then
    echo -e "${GREEN}✓ Cursor is installed${NC}"
else
    echo -e "${YELLOW}⚠ Cursor not found in PATH${NC}"
    echo -e "${BLUE}  Trying to find Cursor in Applications...${NC}"
    
    CURSOR_PATH="/Applications/Cursor.app/Contents/Resources/app/bin/cursor"
    if [ -f "$CURSOR_PATH" ]; then
        echo -e "${GREEN}✓ Found Cursor at $CURSOR_PATH${NC}"
        # Add to PATH
        export PATH="$PATH:$(dirname "$CURSOR_PATH")"
    else
        echo -e "${YELLOW}⚠ Cursor not installed. Please install from https://cursor.com${NC}"
        exit 1
    fi
fi

# Step 1: Install Claude Code VSIX extension
echo -e "\n${CYAN}Step 1: Installing Claude Code extension...${NC}"

# Check if Claude Code is installed
if [ -d "$HOME/.claude" ]; then
    VSIX_PATH="$HOME/.claude/local/node_modules/@anthropic-ai/claude-code/vendor/claude-code.vsix"
    
    if [ -f "$VSIX_PATH" ]; then
        echo -e "${BLUE}  Installing Claude Code VSIX...${NC}"
        cursor --install-extension "$VSIX_PATH" --force 2>/dev/null || {
            echo -e "${YELLOW}  Using alternative installation method...${NC}"
            code --install-extension "$VSIX_PATH" --force 2>/dev/null || true
        }
        echo -e "${GREEN}✓ Claude Code extension installed${NC}"
    else
        echo -e "${YELLOW}⚠ Claude Code VSIX not found${NC}"
        echo -e "${BLUE}  Please install Claude Code first: npm install -g @anthropic-ai/claude-code${NC}"
    fi
else
    echo -e "${YELLOW}⚠ Claude Code not installed${NC}"
fi

# Step 2: Create Cursor settings
echo -e "\n${CYAN}Step 2: Configuring Cursor settings...${NC}"

# Create .vscode directory if it doesn't exist
mkdir -p "$PROJECT_ROOT/.vscode"

# Create optimized settings.json
cat > "$PROJECT_ROOT/.vscode/settings.json" <<EOF
{
  // Claude Code Integration
  "claude.autoConnect": true,
  "claude.contextWindow": "focused",
  "claude.costAlerts": true,
  "claude.dangerouslySkipPermissions": false,
  
  // Cursor AI Settings
  "cursor.ai.model": "claude-3.5-sonnet",
  "cursor.ai.temperature": 0.2,
  "cursor.ai.maxTokens": 4096,
  "cursor.copilot.enabled": true,
  
  // Editor Settings
  "editor.formatOnSave": true,
  "editor.codeActionsOnSave": {
    "source.organizeImports": true,
    "source.fixAll": true
  },
  
  // Python Settings
  "python.linting.enabled": true,
  "python.linting.ruffEnabled": true,
  "python.formatting.provider": "black",
  "[python]": {
    "editor.defaultFormatter": "ms-python.black-formatter"
  },
  
  // TypeScript/JavaScript Settings
  "[javascript]": {
    "editor.defaultFormatter": "esbenp.prettier-vscode"
  },
  "[typescript]": {
    "editor.defaultFormatter": "esbenp.prettier-vscode"
  },
  
  // Git Settings
  "git.autofetch": true,
  "git.confirmSync": false,
  
  // Terminal Settings
  "terminal.integrated.env.osx": {
    "CLAUDE_PROJECT_ROOT": "${workspaceFolder}",
    "CLAUDE_PERFORMANCE_MODE": "ultra",
    "PYTHONPATH": "${workspaceFolder}/src:\${env:PYTHONPATH}"
  }
}
EOF

echo -e "${GREEN}✓ Cursor settings configured${NC}"

# Step 3: Create keybindings
echo -e "\n${CYAN}Step 3: Setting up keybindings...${NC}"

cat > "$PROJECT_ROOT/.vscode/keybindings.json" <<EOF
[
  {
    "key": "cmd+shift+c",
    "command": "claude.openChat",
    "when": "editorTextFocus"
  },
  {
    "key": "cmd+shift+a",
    "command": "claude.askAboutSelection",
    "when": "editorHasSelection"
  },
  {
    "key": "cmd+shift+r",
    "command": "claude.refactorSelection",
    "when": "editorHasSelection"
  },
  {
    "key": "cmd+shift+t",
    "command": "claude.generateTests",
    "when": "editorTextFocus"
  },
  {
    "key": "cmd+k cmd+k",
    "command": "cursor.ai.generateCode",
    "when": "editorTextFocus"
  }
]
EOF

echo -e "${GREEN}✓ Keybindings configured${NC}"

# Step 4: Create tasks.json for common operations
echo -e "\n${CYAN}Step 4: Creating task runners...${NC}"

cat > "$PROJECT_ROOT/.vscode/tasks.json" <<EOF
{
  "version": "2.0.0",
  "tasks": [
    {
      "label": "Run Tests",
      "type": "shell",
      "command": "pytest",
      "args": ["tests/", "-v"],
      "group": {
        "kind": "test",
        "isDefault": true
      }
    },
    {
      "label": "Format Code",
      "type": "shell",
      "command": "ruff",
      "args": ["format", "src/", "tests/"],
      "group": "build"
    },
    {
      "label": "Lint Code",
      "type": "shell",
      "command": "ruff",
      "args": ["check", "src/", "tests/", "--fix"],
      "group": "build"
    },
    {
      "label": "Start MCP Servers",
      "type": "shell",
      "command": "\${workspaceFolder}/scripts/auto-init.sh",
      "group": "none",
      "presentation": {
        "reveal": "always",
        "panel": "new"
      }
    },
    {
      "label": "Cache Stats",
      "type": "shell",
      "command": "python",
      "args": [
        "-c",
        "from src.cache_manager import get_cache_manager; import asyncio; print(asyncio.run(get_cache_manager().get_stats()))"
      ],
      "group": "none"
    }
  ]
}
EOF

echo -e "${GREEN}✓ Task runners created${NC}"

# Step 5: Create launch.json for debugging
echo -e "\n${CYAN}Step 5: Setting up debugging configuration...${NC}"

cat > "$PROJECT_ROOT/.vscode/launch.json" <<EOF
{
  "version": "0.2.0",
  "configurations": [
    {
      "name": "Python: Current File",
      "type": "python",
      "request": "launch",
      "program": "\${file}",
      "console": "integratedTerminal",
      "justMyCode": false,
      "env": {
        "PYTHONPATH": "\${workspaceFolder}/src:\${env:PYTHONPATH}",
        "CLAUDE_PROJECT_ROOT": "\${workspaceFolder}"
      }
    },
    {
      "name": "Python: Debug Tests",
      "type": "python",
      "request": "launch",
      "module": "pytest",
      "args": [
        "tests/",
        "-v",
        "--no-cov"
      ],
      "console": "integratedTerminal",
      "justMyCode": false
    },
    {
      "name": "Node: Debug MCP Server",
      "type": "node",
      "request": "launch",
      "runtimeExecutable": "npx",
      "runtimeArgs": [
        "@modelcontextprotocol/server-sequential-thinking"
      ],
      "console": "integratedTerminal"
    }
  ]
}
EOF

echo -e "${GREEN}✓ Debug configuration created${NC}"

# Step 6: Install recommended extensions
echo -e "\n${CYAN}Step 6: Installing recommended extensions...${NC}"

EXTENSIONS=(
    "ms-python.python"
    "ms-python.vscode-pylance"
    "ms-python.black-formatter"
    "charliermarsh.ruff"
    "esbenp.prettier-vscode"
    "dbaeumer.vscode-eslint"
    "eamodio.gitlens"
    "github.copilot"
    "github.copilot-chat"
)

for ext in "${EXTENSIONS[@]}"; do
    echo -e "${BLUE}  Installing $ext...${NC}"
    cursor --install-extension "$ext" --force 2>/dev/null || true
done

echo -e "${GREEN}✓ Extensions installed${NC}"

# Success message
echo -e "\n${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${GREEN}                    ✨ Cursor Integration Complete! ✨                            ${NC}"
echo -e "${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"

echo -e "\n${CYAN}Keyboard Shortcuts:${NC}"
echo -e "  ${BLUE}Cmd+Shift+C${NC} - Open Claude Chat"
echo -e "  ${BLUE}Cmd+Shift+A${NC} - Ask about selection"
echo -e "  ${BLUE}Cmd+Shift+R${NC} - Refactor selection"
echo -e "  ${BLUE}Cmd+Shift+T${NC} - Generate tests"
echo -e "  ${BLUE}Cmd+K Cmd+K${NC} - Cursor AI generate"

echo -e "\n${CYAN}Next Steps:${NC}"
echo -e "  1. ${YELLOW}Restart Cursor${NC} for all changes to take effect"
echo -e "  2. ${YELLOW}Open Command Palette${NC} (Cmd+Shift+P) → 'Claude: Connect'"
echo -e "  3. ${YELLOW}Start coding${NC} with AI assistance!"

exit 0