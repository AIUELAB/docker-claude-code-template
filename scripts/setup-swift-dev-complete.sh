#!/bin/bash

echo "🚀 Swift開発環境完全セットアップ"
echo "================================"

# カラー出力用の設定
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# エラーハンドリング
set -e
trap 'echo -e "${RED}エラーが発生しました。セットアップを中止します。${NC}"' ERR

# 基本ツールのインストール
echo -e "${YELLOW}📦 基本ツールをインストール中...${NC}"

# Homebrew確認
if ! command -v brew &> /dev/null; then
    echo -e "${RED}Homebrewがインストールされていません。${NC}"
    echo "以下のコマンドでインストールしてください:"
    echo '/bin/bash -c "$(curl -fsSL https://raw.githubusercontent.com/Homebrew/install/HEAD/install.sh)"'
    exit 1
fi

# 基本ツール（既存）
echo "▶ Xcode関連ツール"
brew install xcode-build-server || true
brew install xcbeautify || true
brew install swiftformat || true
brew install swiftlint || true
brew install fastlane || true

# 追加ツール（新規）
echo -e "${YELLOW}📊 解析・品質管理ツールをインストール中...${NC}"
brew tap peripheryapp/periphery || true
brew install periphery || true
brew install sonar-scanner || true
brew install dependency-check || true
brew install tuist || true
brew install xcodes || true  # Xcode バージョン管理

# npm MCPサーバー
echo -e "${YELLOW}🔧 MCPサーバーをインストール中...${NC}"

# Node.js確認
if ! command -v npm &> /dev/null; then
    echo -e "${RED}npmがインストールされていません。${NC}"
    echo "Node.jsをインストールしてください: brew install node"
    exit 1
fi

# MCPサーバーのグローバルインストール
npm install -g xcodebuild-mcp || true
npm install -g simctl-mcp || true
npm install -g @modelcontextprotocol/swift-sdk || true

# カスタムMCPサーバー（存在しない場合はスキップ）
echo -e "${YELLOW}📱 カスタムMCPサーバーを確認中...${NC}"
npm list -g swift-package-index-mcp 2>/dev/null || echo "⚠️  swift-package-index-mcp は未実装です（カスタム実装が必要）"
npm list -g tuist-mcp 2>/dev/null || echo "⚠️  tuist-mcp は未実装です（カスタム実装が必要）"
npm list -g swift-metrics-mcp 2>/dev/null || echo "⚠️  swift-metrics-mcp は未実装です（カスタム実装が必要）"
npm list -g figma-mcp 2>/dev/null || echo "⚠️  figma-mcp は未実装です（カスタム実装が必要）"
npm list -g sketch-mcp 2>/dev/null || echo "⚠️  sketch-mcp は未実装です（カスタム実装が必要）"
npm list -g browserstack-mcp 2>/dev/null || echo "⚠️  browserstack-mcp は未実装です（カスタム実装が必要）"
npm list -g expo-mcp 2>/dev/null || echo "⚠️  expo-mcp は未実装です（カスタム実装が必要）"

# Python ツール
echo -e "${YELLOW}🐍 Pythonツールをインストール中...${NC}"

# Python確認
if ! command -v python3 &> /dev/null; then
    echo -e "${RED}Python3がインストールされていません。${NC}"
    echo "Python3をインストールしてください: brew install python3"
    exit 1
fi

# 仮想環境の確認と有効化
if [ -d "venv" ]; then
    source venv/bin/activate
fi

# Pythonパッケージのインストール
pip install mkdocs-material 2>/dev/null || echo "⚠️  mkdocs-swift は存在しません。mkdocs-materialを使用"
pip install xctest-parser 2>/dev/null || echo "⚠️  xctest-parser のインストールをスキップ"

# Dockerの確認（MobSF用）
echo -e "${YELLOW}🐳 Docker環境を確認中...${NC}"
if command -v docker &> /dev/null; then
    echo -e "${GREEN}✅ Dockerがインストールされています${NC}"
    echo "MobSFを使用する場合は以下のコマンドを実行:"
    echo "docker pull opensecurity/mobile-security-framework-mobsf"
else
    echo -e "${YELLOW}⚠️  Dockerがインストールされていません。MobSFを使用する場合はDockerが必要です${NC}"
fi

# VS Code/Cursor拡張機能のインストールスクリプト作成
echo -e "${YELLOW}📝 VS Code/Cursor拡張機能インストールスクリプトを作成中...${NC}"
cat > scripts/install-swift-extensions.sh << 'EOF'
#!/bin/bash

# VS Code/Cursor拡張機能のインストール
echo "🎨 Swift開発用拡張機能をインストール中..."

# Cursorコマンドの確認
if command -v cursor &> /dev/null; then
    CMD="cursor"
elif command -v code &> /dev/null; then
    CMD="code"
else
    echo "VS CodeまたはCursorがインストールされていません"
    exit 1
fi

# Swift開発必須拡張機能
$CMD --install-extension sweetpad.sweetpad --force
$CMD --install-extension sswg.swift-lang --force
$CMD --install-extension vknabel.vscode-swiftformat --force
$CMD --install-extension vknabel.vscode-swiftlint --force

echo "✅ 拡張機能のインストール完了"
EOF

chmod +x scripts/install-swift-extensions.sh

# 完了メッセージ
echo ""
echo -e "${GREEN}========================================${NC}"
echo -e "${GREEN}✅ Swift開発環境のセットアップが完了しました！${NC}"
echo -e "${GREEN}========================================${NC}"
echo ""
echo "次のステップ:"
echo "1. VS Code/Cursor拡張機能をインストール: ./scripts/install-swift-extensions.sh"
echo "2. 環境変数を設定: cp .env.mcp.swift.template .env.mcp"
echo "3. MCPサーバー設定を更新: 設定ファイルを確認してください"
echo ""
echo -e "${YELLOW}⚠️  注意: 一部のMCPサーバーはカスタム実装が必要です${NC}"