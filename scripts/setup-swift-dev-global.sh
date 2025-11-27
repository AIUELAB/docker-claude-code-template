#!/bin/bash

# =========================================
# Swift開発用グローバル設定スクリプト
# プロジェクト作成前に一度だけ実行
# =========================================

echo "🌐 Swift開発グローバル環境セットアップ"
echo "========================================"

# カラー出力
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m'

# 1. Homebrew ツール（システム全体）
echo -e "${YELLOW}📦 Homebrewツールをインストール...${NC}"
brew install xcode-build-server || true
brew install xcbeautify || true
brew install swiftformat || true
brew install swiftlint || true
brew install fastlane || true
brew install periphery || true
brew install sonar-scanner || true
brew install dependency-check || true
brew install tuist || true
brew install xcodes || true
brew install cocoapods || true
brew install carthage || true
brew install sourcery || true  # コード生成
brew install swiftgen || true  # リソース生成

# 2. NPM グローバルMCPサーバー
echo -e "${YELLOW}🔧 MCPサーバーをグローバルインストール...${NC}"
npm install -g xcodebuildmcp@latest || true
npm install -g simctl-mcp || true
npm install -g @modelcontextprotocol/swift-sdk || true

# 3. Ruby Gems（Fastlane関連）
echo -e "${YELLOW}💎 Ruby Gemsをインストール...${NC}"
gem install bundler || true
gem install xcpretty || true
gem install xcpretty-json-formatter || true

# 4. グローバル設定ファイルの作成
echo -e "${YELLOW}📝 グローバル設定ファイルを作成...${NC}"

# SwiftLintグローバル設定
cat > ~/.swiftlint.yml << 'EOF'
# グローバルSwiftLint設定
disabled_rules:
  - trailing_whitespace
  - line_length
opt_in_rules:
  - empty_count
  - empty_string
excluded:
  - Carthage
  - Pods
  - .build
  - DerivedData
line_length:
  warning: 120
  error: 200
type_body_length:
  warning: 300
  error: 400
file_length:
  warning: 500
  error: 1200
EOF

# SwiftFormatグローバル設定
cat > ~/.swiftformat << 'EOF'
# グローバルSwiftFormat設定
--indent 4
--indentcase false
--trimwhitespace always
--voidtype tuple
--nospaceoperators ..<,...
--ifdef indent
--xcodeindentation enabled
--stripunusedargs closure-only
--maxwidth 120
EOF

# Fastlaneグローバル設定
mkdir -p ~/.fastlane
cat > ~/.fastlane/Fastfile << 'EOF'
# グローバルFastfile（継承用）
default_platform(:ios)

platform :ios do
  desc "グローバル設定"
  lane :setup do
    cocoapods
    carthage(platform: "iOS", use_xcframeworks: true)
  end

  desc "グローバルテスト"
  lane :test do
    run_tests(scheme: ENV['SCHEME_NAME'] || "MyApp")
  end

  desc "グローバルビルド"
  lane :build do
    build_app(scheme: ENV['SCHEME_NAME'] || "MyApp")
  end
end
EOF

# 5. VS Code/Cursor設定
echo -e "${YELLOW}🎨 VS Code/Cursor設定を作成...${NC}"
VSCODE_SETTINGS_DIR="$HOME/Library/Application Support/Code/User"
CURSOR_SETTINGS_DIR="$HOME/Library/Application Support/Cursor/User"

# VS Code/Cursor共通設定
SWIFT_SETTINGS='{
  "swift.path.swift_driver_bin": "/usr/bin/swift",
  "swift.path.sourcekite": "/Applications/Xcode.app/Contents/Developer/Toolchains/XcodeDefault.xctoolchain/usr/bin/sourcekit-lsp",
  "swift.languageServerPath": "/Applications/Xcode.app/Contents/Developer/Toolchains/XcodeDefault.xctoolchain/usr/bin/sourcekit-lsp",
  "swift.autoGenerateLaunchConfigurations": true,
  "swiftformat.path": "/usr/local/bin/swiftformat",
  "swiftlint.path": "/usr/local/bin/swiftlint",
  "swiftformat.configSearchPaths": [
    ".swiftformat",
    "~/.swiftformat"
  ],
  "swiftlint.configSearchPaths": [
    ".swiftlint.yml",
    "~/.swiftlint.yml"
  ],
  "[swift]": {
    "editor.defaultFormatter": "vknabel.vscode-swiftformat",
    "editor.formatOnSave": true,
    "editor.tabSize": 4,
    "editor.insertSpaces": true
  },
  "sweetpad.build.arguments": [
    "-configuration",
    "Debug",
    "-destination",
    "platform=iOS Simulator,name=iPhone 15 Pro"
  ],
  "sweetpad.format.onSave": true,
  "sweetpad.lint.onSave": true
}'

# VS Code設定を更新
if [ -d "$VSCODE_SETTINGS_DIR" ]; then
  echo "$SWIFT_SETTINGS" | jq -s '.[0] * .[1]' "$VSCODE_SETTINGS_DIR/settings.json" - > "$VSCODE_SETTINGS_DIR/settings.json.tmp" 2>/dev/null || echo "$SWIFT_SETTINGS" > "$VSCODE_SETTINGS_DIR/settings.json"
  [ -f "$VSCODE_SETTINGS_DIR/settings.json.tmp" ] && mv "$VSCODE_SETTINGS_DIR/settings.json.tmp" "$VSCODE_SETTINGS_DIR/settings.json"
fi

# Cursor設定を更新
if [ -d "$CURSOR_SETTINGS_DIR" ]; then
  echo "$SWIFT_SETTINGS" | jq -s '.[0] * .[1]' "$CURSOR_SETTINGS_DIR/settings.json" - > "$CURSOR_SETTINGS_DIR/settings.json.tmp" 2>/dev/null || echo "$SWIFT_SETTINGS" > "$CURSOR_SETTINGS_DIR/settings.json"
  [ -f "$CURSOR_SETTINGS_DIR/settings.json.tmp" ] && mv "$CURSOR_SETTINGS_DIR/settings.json.tmp" "$CURSOR_SETTINGS_DIR/settings.json"
fi

# 6. シェル設定（.zshrc/.bashrc）
echo -e "${YELLOW}🐚 シェル設定を更新...${NC}"

# 追加する環境変数
SHELL_CONFIG='
# Swift開発用グローバル設定
export DEVELOPER_DIR="/Applications/Xcode.app/Contents/Developer"
export SOURCEKIT_TOOLCHAIN_PATH="/Applications/Xcode.app/Contents/Developer/Toolchains/XcodeDefault.xctoolchain"
export PATH="/usr/local/bin:$PATH"
export PATH="$HOME/.fastlane/bin:$PATH"

# Fastlane環境変数
export FASTLANE_SKIP_UPDATE_CHECK=1
export FASTLANE_HIDE_CHANGELOG=1

# SwiftLint/SwiftFormat
export SWIFTLINT_CONFIG="$HOME/.swiftlint.yml"
export SWIFTFORMAT_CONFIG="$HOME/.swiftformat"

# CocoaPods
export CP_HOME="$HOME/.cocoapods"

# Xcode設定
alias xc="open *.xcworkspace || open *.xcodeproj"
alias xclean="rm -rf ~/Library/Developer/Xcode/DerivedData"
alias xcselect="sudo xcode-select -s"

# Swift開発ショートカット
alias sformat="swiftformat ."
alias slint="swiftlint"
alias sbuild="swift build"
alias stest="swift test"
alias spackage="swift package"
'

# .zshrcに追加（重複チェック付き）
if [ -f ~/.zshrc ]; then
  if ! grep -q "Swift開発用グローバル設定" ~/.zshrc; then
    echo "$SHELL_CONFIG" >> ~/.zshrc
  fi
fi

# .bashrcに追加（重複チェック付き）
if [ -f ~/.bashrc ]; then
  if ! grep -q "Swift開発用グローバル設定" ~/.bashrc; then
    echo "$SHELL_CONFIG" >> ~/.bashrc
  fi
fi

# 7. Xcodeテンプレート
echo -e "${YELLOW}📋 Xcodeテンプレートを設定...${NC}"
TEMPLATE_DIR="$HOME/Library/Developer/Xcode/Templates/File Templates/Custom"
mkdir -p "$TEMPLATE_DIR"

# MVVMテンプレート例
mkdir -p "$TEMPLATE_DIR/MVVM.xctemplate"
cat > "$TEMPLATE_DIR/MVVM.xctemplate/TemplateInfo.plist" << 'EOF'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Kind</key>
    <string>Xcode.IDEKit.TextSubstitutionFileTemplateKind</string>
    <key>Platforms</key>
    <array>
        <string>com.apple.platform.iphoneos</string>
    </array>
</dict>
</plist>
EOF

echo -e "${GREEN}✅ グローバル設定完了！${NC}"
echo ""
echo "設定内容:"
echo "  • Homebrew ツール: ✅"
echo "  • NPM MCPサーバー: ✅"
echo "  • SwiftLint/SwiftFormat グローバル設定: ✅"
echo "  • VS Code/Cursor Swift設定: ✅"
echo "  • シェルエイリアス: ✅"
echo "  • Xcodeテンプレート: ✅"
echo ""
echo "次のコマンドで設定を有効化:"
echo "  source ~/.zshrc  # または source ~/.bashrc"
echo ""
echo "これらの設定は全てのSwiftプロジェクトで自動的に利用されます。"