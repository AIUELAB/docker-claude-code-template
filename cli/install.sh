#!/bin/bash
# Install AIUELAB Template CLI

set -e

SCRIPT_DIR="$(cd "$(dirname "$0")" && pwd)"
CLI_PATH="$SCRIPT_DIR/create-project.py"
INSTALL_PATH="/usr/local/bin/aiuelab"

echo "Installing AIUELAB Template CLI..."

# Check if already installed
if [ -L "$INSTALL_PATH" ]; then
    echo "Removing existing installation..."
    sudo rm "$INSTALL_PATH"
fi

# Create symlink
sudo ln -s "$CLI_PATH" "$INSTALL_PATH"

echo ""
echo "✅ Installation complete!"
echo ""
echo "Usage:"
echo "  aiuelab              # Interactive mode"
echo "  aiuelab list         # List templates"
echo "  aiuelab new nextjs my-app"
echo ""
