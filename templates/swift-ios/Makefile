# =============================================================================
# iOS Makefile - Xcode プロジェクト管理
# =============================================================================
# 使用方法: make <target>
# ヘルプ: make help
# =============================================================================

.PHONY: help init setup validate build test lint format run clean

# デフォルトターゲット
.DEFAULT_GOAL := help

# 設定
PROJECT_NAME ?= MyApp
SCHEME ?= $(PROJECT_NAME)
XCODEPROJ ?= $(PROJECT_NAME).xcodeproj
SCRIPTS_DIR := scripts

# シミュレータ設定
SIMULATOR_NAME ?= iPhone 16 Pro
SIMULATOR_OS ?= iOS 18.1

# カラー定義
CYAN := \033[0;36m
GREEN := \033[0;32m
YELLOW := \033[1;33m
RED := \033[0;31m
NC := \033[0m

# =============================================================================
# ヘルプ
# =============================================================================

help: ## このヘルプを表示
	@echo ""
	@echo "$(CYAN)━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━$(NC)"
	@echo "$(CYAN)📱 iOS 利用可能なコマンド$(NC)"
	@echo "$(CYAN)━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━$(NC)"
	@grep -E '^[a-zA-Z_-]+:.*?## .*$$' $(MAKEFILE_LIST) | sort | awk 'BEGIN {FS = ":.*?## "}; {printf "  $(GREEN)%-15s$(NC) %s\n", $$1, $$2}'
	@echo ""

# =============================================================================
# セットアップ
# =============================================================================

init: ## 初回セットアップ（対話式）
	@echo "$(CYAN)🚀 プロジェクトセットアップを開始...$(NC)"
	@if [ -f "$(SCRIPTS_DIR)/setup-project.sh" ]; then \
		bash $(SCRIPTS_DIR)/setup-project.sh; \
	else \
		echo "$(RED)❌ setup-project.sh が見つかりません$(NC)"; \
		exit 1; \
	fi

setup: validate ## Swift Package依存関係を解決
	@echo "$(CYAN)📦 Swift Package依存関係を解決中...$(NC)"
	@xcodebuild -resolvePackageDependencies -project $(XCODEPROJ) -scheme $(SCHEME)
	@echo "$(GREEN)✅ セットアップ完了$(NC)"

# =============================================================================
# 検証
# =============================================================================

validate: ## 環境変数を検証
	@echo "$(CYAN)🔍 環境変数を検証中...$(NC)"
	@if [ -f "$(SCRIPTS_DIR)/validate-env.py" ]; then \
		python3 $(SCRIPTS_DIR)/validate-env.py; \
	else \
		echo "$(YELLOW)⚠️  validate-env.py が見つかりません$(NC)"; \
	fi

validate-strict: ## 環境変数を厳密に検証
	@echo "$(CYAN)🔍 環境変数を厳密に検証中...$(NC)"
	@if [ -f "$(SCRIPTS_DIR)/validate-env.py" ]; then \
		python3 $(SCRIPTS_DIR)/validate-env.py --strict; \
	fi

# =============================================================================
# ビルド
# =============================================================================

build: ## シミュレータ用にビルド
	@echo "$(CYAN)🔨 ビルド中...$(NC)"
	@xcodebuild -project $(XCODEPROJ) -scheme $(SCHEME) \
		-destination "platform=iOS Simulator,name=$(SIMULATOR_NAME)" \
		build | xcbeautify || xcodebuild -project $(XCODEPROJ) -scheme $(SCHEME) \
		-destination "platform=iOS Simulator,name=$(SIMULATOR_NAME)" \
		build
	@echo "$(GREEN)✅ ビルド完了$(NC)"

build-release: ## リリース用にビルド
	@echo "$(CYAN)🔨 リリースビルド中...$(NC)"
	@xcodebuild -project $(XCODEPROJ) -scheme $(SCHEME) \
		-configuration Release \
		-destination "generic/platform=iOS" \
		build
	@echo "$(GREEN)✅ リリースビルド完了$(NC)"

archive: ## アーカイブを作成
	@echo "$(CYAN)📦 アーカイブ作成中...$(NC)"
	@xcodebuild -project $(XCODEPROJ) -scheme $(SCHEME) \
		-configuration Release \
		-destination "generic/platform=iOS" \
		-archivePath build/$(PROJECT_NAME).xcarchive \
		archive
	@echo "$(GREEN)✅ アーカイブ完了: build/$(PROJECT_NAME).xcarchive$(NC)"

# =============================================================================
# テスト
# =============================================================================

test: ## ユニットテストを実行
	@echo "$(CYAN)🧪 テスト実行中...$(NC)"
	@xcodebuild test -project $(XCODEPROJ) -scheme $(SCHEME) \
		-destination "platform=iOS Simulator,name=$(SIMULATOR_NAME)" \
		| xcbeautify || xcodebuild test -project $(XCODEPROJ) -scheme $(SCHEME) \
		-destination "platform=iOS Simulator,name=$(SIMULATOR_NAME)"
	@echo "$(GREEN)✅ テスト完了$(NC)"

test-coverage: ## カバレッジ付きテスト
	@echo "$(CYAN)🧪 カバレッジ付きテスト実行中...$(NC)"
	@xcodebuild test -project $(XCODEPROJ) -scheme $(SCHEME) \
		-destination "platform=iOS Simulator,name=$(SIMULATOR_NAME)" \
		-enableCodeCoverage YES
	@echo "$(GREEN)✅ テスト完了$(NC)"

# =============================================================================
# コード品質
# =============================================================================

lint: ## SwiftLintでリント
	@echo "$(CYAN)🔍 SwiftLint実行中...$(NC)"
	@if command -v swiftlint > /dev/null 2>&1; then \
		swiftlint; \
	else \
		echo "$(YELLOW)⚠️  SwiftLintがインストールされていません$(NC)"; \
		echo "$(YELLOW)   インストール: brew install swiftlint$(NC)"; \
	fi

lint-fix: ## SwiftLintで自動修正
	@echo "$(CYAN)✨ SwiftLint自動修正中...$(NC)"
	@if command -v swiftlint > /dev/null 2>&1; then \
		swiftlint --fix; \
	else \
		echo "$(YELLOW)⚠️  SwiftLintがインストールされていません$(NC)"; \
	fi

format: ## swift-formatでフォーマット
	@echo "$(CYAN)✨ フォーマット中...$(NC)"
	@if command -v swift-format > /dev/null 2>&1; then \
		swift-format -i -r $(PROJECT_NAME)/; \
	else \
		echo "$(YELLOW)⚠️  swift-formatがインストールされていません$(NC)"; \
		echo "$(YELLOW)   インストール: brew install swift-format$(NC)"; \
	fi

# =============================================================================
# シミュレータ
# =============================================================================

run: build ## シミュレータでアプリを起動
	@echo "$(CYAN)📱 シミュレータ起動中...$(NC)"
	@xcrun simctl boot "$(SIMULATOR_NAME)" 2>/dev/null || true
	@open -a Simulator
	@sleep 2
	@BUNDLE_ID=$$(xcodebuild -project $(XCODEPROJ) -scheme $(SCHEME) -showBuildSettings 2>/dev/null | grep PRODUCT_BUNDLE_IDENTIFIER | awk '{print $$3}'); \
	if [ -n "$$BUNDLE_ID" ]; then \
		xcrun simctl install booted build/Build/Products/Debug-iphonesimulator/$(PROJECT_NAME).app 2>/dev/null || true; \
		xcrun simctl launch booted $$BUNDLE_ID; \
		echo "$(GREEN)✅ アプリを起動しました$(NC)"; \
	else \
		echo "$(YELLOW)⚠️  Bundle IDを取得できませんでした$(NC)"; \
	fi

simulator-list: ## 利用可能なシミュレータを表示
	@echo "$(CYAN)📱 利用可能なシミュレータ:$(NC)"
	@xcrun simctl list devices available | grep -E "iPhone|iPad"

simulator-boot: ## シミュレータを起動
	@echo "$(CYAN)📱 シミュレータを起動中...$(NC)"
	@xcrun simctl boot "$(SIMULATOR_NAME)" 2>/dev/null || echo "$(YELLOW)既に起動中$(NC)"
	@open -a Simulator

simulator-shutdown: ## シミュレータを終了
	@echo "$(CYAN)📱 シミュレータを終了中...$(NC)"
	@xcrun simctl shutdown all

# =============================================================================
# クリーンアップ
# =============================================================================

clean: ## ビルドキャッシュをクリア
	@echo "$(CYAN)🧹 クリーンアップ中...$(NC)"
	@xcodebuild -project $(XCODEPROJ) -scheme $(SCHEME) clean
	@rm -rf build/
	@rm -rf ~/Library/Developer/Xcode/DerivedData/$(PROJECT_NAME)-*
	@echo "$(GREEN)✅ クリーンアップ完了$(NC)"

clean-all: clean ## すべてのキャッシュを削除
	@echo "$(CYAN)🗑️  全キャッシュ削除中...$(NC)"
	@rm -rf ~/Library/Developer/Xcode/DerivedData/
	@rm -rf ~/Library/Caches/org.swift.swiftpm/
	@echo "$(GREEN)✅ 完全クリーンアップ完了$(NC)"

# =============================================================================
# 情報
# =============================================================================

info: ## プロジェクト情報を表示
	@echo ""
	@echo "$(CYAN)━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━$(NC)"
	@echo "$(CYAN)📊 iOS プロジェクト情報$(NC)"
	@echo "$(CYAN)━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━$(NC)"
	@echo ""
	@echo "$(GREEN)Xcode:$(NC) $$(xcodebuild -version | head -1)"
	@echo "$(GREEN)Swift:$(NC) $$(swift --version | head -1)"
	@echo "$(GREEN)プロジェクト:$(NC) $(XCODEPROJ)"
	@echo "$(GREEN)スキーム:$(NC) $(SCHEME)"
	@echo "$(GREEN)シミュレータ:$(NC) $(SIMULATOR_NAME)"
	@echo ""
	@echo "$(GREEN).env:$(NC) $$(if [ -f ".env" ]; then echo '$(GREEN)✅ 存在$(NC)'; else echo '$(YELLOW)❌ 未作成$(NC)'; fi)"
	@echo ""
