#!/bin/bash

set -e

echo "🚀 Swift開発環境セットアップを開始します..."

# カラー定義
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
RED='\033[0;31m'
NC='\033[0m' # No Color

# Homebrewがインストールされているか確認
if ! command -v brew &> /dev/null; then
    echo -e "${RED}❌ Homebrewがインストールされていません${NC}"
    echo "Homebrewをインストールしてください: https://brew.sh"
    exit 1
fi

echo -e "${GREEN}✅ Homebrewが検出されました${NC}"

# 必要なツールのインストール
tools=(
    "xcbeautify"
    "swiftformat"
    "swiftlint"
    "fastlane"
)

echo "必要なツールをインストールしています..."

for tool in "${tools[@]}"; do
    if brew list --formula | grep -q "^${tool}$"; then
        echo -e "${YELLOW}⚠️  ${tool} は既にインストールされています${NC}"
    else
        echo -e "${GREEN}📦 ${tool} をインストール中...${NC}"
        brew install "$tool"
    fi
done

# xcode-build-serverは別途確認（存在しない可能性があるため）
if ! brew list --formula | grep -q "xcode-build-server"; then
    echo -e "${YELLOW}⚠️  xcode-build-server は利用できない可能性があります（スキップ）${NC}"
fi

# Xcodeがインストールされているか確認
if ! command -v xcodebuild &> /dev/null; then
    echo -e "${YELLOW}⚠️  Xcodeまたはコマンドラインツールがインストールされていません${NC}"
    echo "以下のコマンドでインストールしてください:"
    echo "  xcode-select --install"
else
    echo -e "${GREEN}✅ Xcodeコマンドラインツールが検出されました${NC}"
    xcodebuild -version | head -n 1
fi

# Swift Packageマネージャーの確認
if command -v swift &> /dev/null; then
    echo -e "${GREEN}✅ Swift Package Managerが利用可能です${NC}"
    swift --version | head -n 1
else
    echo -e "${RED}❌ Swiftが見つかりません${NC}"
fi

# FastlaneのGemfile作成（プロジェクトルートに）
if [ ! -f "Gemfile" ]; then
    echo -e "${GREEN}📝 Gemfileを作成中...${NC}"
    cat > Gemfile << 'EOF'
source "https://rubygems.org"

gem "fastlane"
EOF
fi

# .swiftformatファイルの作成（存在しない場合）
if [ ! -f ".swiftformat" ]; then
    echo -e "${GREEN}📝 .swiftformatファイルを作成中...${NC}"
    cat > .swiftformat << 'EOF'
# SwiftFormat configuration

# Rules
--disable trailingCommas
--disable wrapMultilineStatementBraces

# Options
--indent 4
--maxwidth 120
--stripunusedargs closure-only
--self remove
--header strip
--importgrouping testable-bottom

# Exclusions
--exclude .build
--exclude Pods
--exclude Carthage
--exclude DerivedData
EOF
fi

# .swiftlintファイルの作成（存在しない場合）
if [ ! -f ".swiftlint.yml" ]; then
    echo -e "${GREEN}📝 .swiftlint.ymlファイルを作成中...${NC}"
    cat > .swiftlint.yml << 'EOF'
# SwiftLint configuration

disabled_rules:
  - trailing_whitespace
  - line_length
  - force_cast

opt_in_rules:
  - empty_count
  - closure_end_indentation
  - closure_spacing
  - collection_alignment
  - contains_over_filter_count
  - first_where
  - last_where
  - literal_expression_end_indentation
  - multiline_parameters
  - operator_usage_whitespace
  - overridden_super_call
  - pattern_matching_keywords
  - prefer_self_type_over_type_of_self
  - redundant_nil_coalescing
  - redundant_type_annotation
  - strict_fileprivate
  - toggle_bool
  - unneeded_parentheses_in_closure_argument

excluded:
  - .build
  - Pods
  - Carthage
  - DerivedData
  - Package.swift

line_length:
  warning: 120
  error: 200
  ignores_function_declarations: true
  ignores_comments: true

type_body_length:
  warning: 300
  error: 500

file_length:
  warning: 500
  error: 1200

function_body_length:
  warning: 50
  error: 100

identifier_name:
  min_length:
    warning: 2
    error: 1
  max_length:
    warning: 40
    error: 50
EOF
fi

echo ""
echo -e "${GREEN}🎉 Swift開発環境のセットアップが完了しました！${NC}"
echo ""
echo "インストールされたツール:"
echo "  • xcbeautify - Xcodeビルドログの整形"
echo "  • swiftformat - Swiftコードフォーマッター"
echo "  • swiftlint - Swiftコード品質チェック"
echo "  • fastlane - iOS/macOSアプリのデプロイ自動化"
echo ""
echo "作成されたファイル:"
echo "  • .swiftformat - SwiftFormat設定"
echo "  • .swiftlint.yml - SwiftLint設定"
echo "  • Gemfile - Fastlane依存関係"
echo ""
echo "次のステップ:"
echo "  1. bundle install でFastlaneをインストール"
echo "  2. fastlane init でFastlaneを初期化"
echo "  3. npx xcodebuildmcp@latest でXcodeプロジェクトをビルド"