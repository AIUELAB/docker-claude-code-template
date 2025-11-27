#!/bin/bash

# VS Code/Cursor拡張機能のインストール
echo "🎨 Swift開発用拡張機能をインストール中..."

# カラー出力用の設定
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
NC='\033[0m' # No Color

# Cursorコマンドの確認
if command -v /Applications/Cursor.app/Contents/Resources/app/bin/cursor &> /dev/null; then
    CMD="/Applications/Cursor.app/Contents/Resources/app/bin/cursor"
    echo -e "${GREEN}✅ Cursorが検出されました${NC}"
elif command -v cursor &> /dev/null; then
    CMD="cursor"
    echo -e "${GREEN}✅ Cursorが検出されました${NC}"
elif command -v code &> /dev/null; then
    CMD="code"
    echo -e "${YELLOW}⚠️  VS Codeが検出されました（Cursorではありません）${NC}"
else
    echo -e "${RED}VS CodeまたはCursorがインストールされていません${NC}"
    exit 1
fi

echo ""
echo "📦 拡張機能をインストール中..."
echo "================================"

# Swift開発必須拡張機能
echo "▶ SweetPad (Xcode統合)..."
$CMD --install-extension sweetpad.sweetpad --force

echo "▶ Swift Language Support..."
$CMD --install-extension sswg.swift-lang --force

echo "▶ SwiftFormat..."
$CMD --install-extension vknabel.vscode-swiftformat --force

echo "▶ SwiftLint..."
$CMD --install-extension vknabel.vscode-swiftlint --force

echo ""
echo -e "${GREEN}✅ 拡張機能のインストール完了${NC}"
echo ""
echo "次のステップ:"
echo "1. Cursorを再起動してください"
echo "2. Command Paletteから 'SweetPad: Select Xcode' を実行"
echo "3. プロジェクトディレクトリで 'SweetPad: Build' を試してください"