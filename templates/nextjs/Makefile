# =============================================================================
# Next.js Makefile - 開発コマンド
# =============================================================================
# 使用方法: make <target>
# ヘルプ: make help
# =============================================================================

.PHONY: help init setup setup-fast validate test lint format run clean

# デフォルトターゲット
.DEFAULT_GOAL := help

# 設定
SCRIPTS_DIR := scripts
NODE_PKG_MANAGER := npm

# カラー定義
CYAN := \033[0;36m
GREEN := \033[0;32m
YELLOW := \033[1;33m
NC := \033[0m

# =============================================================================
# ヘルプ
# =============================================================================

help: ## このヘルプを表示
	@echo ""
	@echo "$(CYAN)━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━$(NC)"
	@echo "$(CYAN)📋 Next.js 利用可能なコマンド$(NC)"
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
		echo "$(YELLOW)⚠️  setup-project.sh が見つかりません$(NC)"; \
		$(MAKE) setup; \
	fi

setup: ## 依存関係をインストール（npm）
	@echo "$(CYAN)📦 依存関係をインストール中...$(NC)"
	npm install
	@echo "$(GREEN)✅ セットアップ完了$(NC)"

setup-fast: ## 依存関係をインストール（pnpm - 高速）
	@echo "$(CYAN)⚡ pnpmで高速インストール中...$(NC)"
	@if command -v pnpm > /dev/null 2>&1; then \
		pnpm install; \
		echo "$(GREEN)✅ pnpmセットアップ完了$(NC)"; \
	else \
		echo "$(YELLOW)⚠️  pnpmがインストールされていません$(NC)"; \
		echo "$(YELLOW)   インストール: npm install -g pnpm$(NC)"; \
		exit 1; \
	fi

# =============================================================================
# 検証
# =============================================================================

validate: ## 環境変数を検証
	@echo "$(CYAN)🔍 環境変数を検証中...$(NC)"
	@if [ -f "$(SCRIPTS_DIR)/validate-env.py" ]; then \
		python3 $(SCRIPTS_DIR)/validate-env.py --env-file .env.local; \
	else \
		echo "$(YELLOW)⚠️  validate-env.py が見つかりません$(NC)"; \
	fi

validate-strict: ## 環境変数を厳密に検証
	@if [ -f "$(SCRIPTS_DIR)/validate-env.py" ]; then \
		python3 $(SCRIPTS_DIR)/validate-env.py --env-file .env.local --strict; \
	fi

# =============================================================================
# 開発
# =============================================================================

run: ## 開発サーバーを起動
	@echo "$(CYAN)🚀 開発サーバーを起動中...$(NC)"
	npm run dev

dev: run ## run のエイリアス

build: ## 本番ビルド
	@echo "$(CYAN)🔨 ビルド中...$(NC)"
	npm run build
	@echo "$(GREEN)✅ ビルド完了$(NC)"

start: ## 本番サーバーを起動
	npm run start

preview: build start ## ビルド後にプレビュー

# =============================================================================
# テスト
# =============================================================================

test: ## ユニットテストを実行（Vitest）
	@echo "$(CYAN)🧪 テスト実行中...$(NC)"
	npm test

test-watch: ## テストをウォッチモードで実行
	npm run test:watch

test-coverage: ## カバレッジ付きテスト
	npm run test:coverage

test-e2e: ## E2Eテストを実行（Playwright）
	@echo "$(CYAN)🎭 E2Eテスト実行中...$(NC)"
	npm run test:e2e

test-e2e-ui: ## E2EテストをUIモードで実行
	npm run test:e2e:ui

# =============================================================================
# コード品質
# =============================================================================

lint: ## ESLintでリント
	@echo "$(CYAN)🔍 リント実行中...$(NC)"
	npm run lint

lint-fix: ## ESLintで自動修正
	npm run lint -- --fix

format: ## Prettierでフォーマット
	@echo "$(CYAN)✨ フォーマット中...$(NC)"
	npm run format

typecheck: ## TypeScript型チェック
	@echo "$(CYAN)📝 型チェック中...$(NC)"
	npx tsc --noEmit

check: lint typecheck ## lint + typecheck

# =============================================================================
# データベース（Prisma使用時）
# =============================================================================

db-push: ## スキーマをDBにプッシュ
	npx prisma db push

db-migrate: ## マイグレーションを作成・実行
	npx prisma migrate dev

db-studio: ## Prisma Studioを起動
	npx prisma studio

db-seed: ## シードデータを投入
	npx prisma db seed

db-reset: ## DBをリセット
	npx prisma migrate reset

# =============================================================================
# クリーンアップ
# =============================================================================

clean: ## ビルド成果物を削除
	@echo "$(CYAN)🧹 クリーンアップ中...$(NC)"
	rm -rf .next out
	@echo "$(GREEN)✅ クリーンアップ完了$(NC)"

clean-all: clean ## node_modulesも削除
	@echo "$(CYAN)🗑️  node_modules削除中...$(NC)"
	rm -rf node_modules
	@echo "$(GREEN)✅ 完全クリーンアップ完了$(NC)"

# =============================================================================
# 情報
# =============================================================================

info: ## プロジェクト情報を表示
	@echo ""
	@echo "$(CYAN)━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━$(NC)"
	@echo "$(CYAN)📊 Next.js プロジェクト情報$(NC)"
	@echo "$(CYAN)━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━$(NC)"
	@echo ""
	@echo "$(GREEN)Node.js:$(NC) $$(node --version 2>/dev/null || echo 'Not found')"
	@echo "$(GREEN)npm:$(NC) $$(npm --version 2>/dev/null || echo 'Not found')"
	@echo "$(GREEN)pnpm:$(NC) $$(pnpm --version 2>/dev/null || echo 'Not installed')"
	@echo ""
	@echo "$(GREEN).env.local:$(NC) $$(if [ -f ".env.local" ]; then echo '$(GREEN)✅ 存在$(NC)'; else echo '$(YELLOW)❌ 未作成$(NC)'; fi)"
	@echo "$(GREEN)node_modules:$(NC) $$(if [ -d "node_modules" ]; then echo '$(GREEN)✅ 存在$(NC)'; else echo '$(YELLOW)❌ 未インストール$(NC)'; fi)"
	@echo ""
