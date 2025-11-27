#!/bin/bash
# iOS App Template Setup Script
# Usage: ./scripts/setup.sh [app-name]

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
APP_NAME="${1:-MyApp}"

echo "🍎 iOS App Template Setup"
echo "========================="
echo "App Name: $APP_NAME"
echo ""

# Check prerequisites
echo "📋 Checking prerequisites..."

# Node.js
if ! command -v node &> /dev/null; then
    echo "❌ Node.js is required. Install from: https://nodejs.org/"
    exit 1
fi
echo "  ✅ Node.js $(node --version)"

# Xcode
if ! command -v xcodebuild &> /dev/null; then
    echo "❌ Xcode is required. Install from App Store."
    exit 1
fi
XCODE_VERSION=$(xcodebuild -version | head -1)
echo "  ✅ $XCODE_VERSION"

# Xcode Command Line Tools
if ! xcode-select -p &> /dev/null; then
    echo "⚠️  Installing Xcode Command Line Tools..."
    xcode-select --install
fi
echo "  ✅ Xcode Command Line Tools"

# SwiftLint (optional but recommended)
if command -v swiftlint &> /dev/null; then
    echo "  ✅ SwiftLint $(swiftlint version)"
else
    echo "  ⚠️ SwiftLint not found. Installing..."
    brew install swiftlint 2>/dev/null || echo "  ℹ️ Install manually: brew install swiftlint"
fi

echo ""

# Setup MCP
echo "🔧 Setting up MCP servers..."
bash "$PROJECT_ROOT/mcp-config/setup-mcp.sh" standard

echo ""

# Generate .env.mcp from key files
echo "🔑 Setting up API keys..."
if [[ -d "/Users/admin/Documents/key" ]]; then
    bash "$SCRIPT_DIR/generate-env-mcp.sh"
else
    echo "  ⚠️ Key directory not found: /Users/admin/Documents/key"
    if [[ ! -f "$PROJECT_ROOT/.env.mcp" ]]; then
        echo "  📝 Creating .env.mcp from template..."
        cp "$PROJECT_ROOT/.env.mcp.example" "$PROJECT_ROOT/.env.mcp"
        echo "  ⚠️ Please edit .env.mcp and add your API keys"
    fi
fi

echo ""

# Generate Xcode project
echo "🔨 Generating Xcode project..."
bash "$SCRIPT_DIR/generate-project.sh" "$APP_NAME"

echo ""
echo "✅ Setup Complete!"
echo ""
echo "📖 Next Steps:"
echo "  1. Edit .env.mcp and configure your API keys"
echo "     - GitHub token (required)"
echo "     - Supabase keys (if using backend)"
echo "  2. Open Xcode: open App/$APP_NAME.xcodeproj"
echo "  3. Select your development team in Signing & Capabilities"
echo "  4. Or use Claude Code: claude"
echo ""
echo "🎯 Quick Start Commands:"
echo "  /build        - Build the project"
echo "  /run-tests    - Run unit tests"
echo "  /add-screen   - Add a new screen"
echo "  /lint         - Run SwiftLint"
echo ""
echo "📚 Documentation:"
echo "  - CLAUDE.md   - Claude Code instructions"
echo "  - docs/       - Additional documentation"
