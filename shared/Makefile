# =============================================================================
# 統一Makefile - プロジェクトテンプレート共通コマンド
# =============================================================================
# 使用方法: make <target>
# ヘルプ: make help
# =============================================================================

.PHONY: help init setup setup-fast validate test lint format run clean

# デフォルトターゲット
.DEFAULT_GOAL := help

# プロジェクト設定（各テンプレートでオーバーライド可能）
PYTHON ?= python3
UV ?= uv
VENV_DIR ?= venv
SCRIPTS_DIR ?= scripts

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
	@echo "$(CYAN)📋 利用可能なコマンド$(NC)"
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

setup: $(VENV_DIR) ## Python仮想環境をセットアップ（pip使用）
	@echo "$(CYAN)📦 依存関係をインストール中...$(NC)"
	@if [ -f "requirements.txt" ]; then \
		. $(VENV_DIR)/bin/activate && pip install --upgrade pip && pip install -r requirements.txt; \
		if [ -f "requirements-dev.txt" ]; then \
			pip install -r requirements-dev.txt; \
		fi; \
		echo "$(GREEN)✅ 依存関係のインストール完了$(NC)"; \
	else \
		echo "$(YELLOW)⚠️  requirements.txt が見つかりません（スキップ）$(NC)"; \
	fi

setup-fast: ## Python仮想環境をセットアップ（uv使用・高速）
	@echo "$(CYAN)⚡ uv を使用して高速セットアップ...$(NC)"
	@if command -v $(UV) > /dev/null 2>&1; then \
		$(UV) venv $(VENV_DIR); \
		if [ -f "requirements.txt" ]; then \
			$(UV) pip install -r requirements.txt; \
		fi; \
		if [ -f "requirements-dev.txt" ]; then \
			$(UV) pip install -r requirements-dev.txt; \
		fi; \
		echo "$(GREEN)✅ uv による高速セットアップ完了$(NC)"; \
	else \
		echo "$(YELLOW)⚠️  uv がインストールされていません$(NC)"; \
		echo "$(YELLOW)   インストール: pip install uv$(NC)"; \
		echo "$(YELLOW)   代わりに make setup を使用してください$(NC)"; \
		exit 1; \
	fi

$(VENV_DIR):
	@echo "$(CYAN)🐍 仮想環境を作成中...$(NC)"
	@$(PYTHON) -m venv $(VENV_DIR)
	@echo "$(GREEN)✅ 仮想環境を作成しました: $(VENV_DIR)$(NC)"

# =============================================================================
# 検証
# =============================================================================

validate: ## 環境変数を検証
	@echo "$(CYAN)🔍 環境変数を検証中...$(NC)"
	@if [ -f "$(SCRIPTS_DIR)/validate-env.py" ]; then \
		if [ -d "$(VENV_DIR)" ]; then \
			. $(VENV_DIR)/bin/activate && $(PYTHON) $(SCRIPTS_DIR)/validate-env.py; \
		else \
			$(PYTHON) $(SCRIPTS_DIR)/validate-env.py; \
		fi; \
	else \
		echo "$(YELLOW)⚠️  validate-env.py が見つかりません$(NC)"; \
	fi

validate-strict: ## 環境変数を厳密に検証（警告もエラーとして扱う）
	@echo "$(CYAN)🔍 環境変数を厳密に検証中...$(NC)"
	@if [ -f "$(SCRIPTS_DIR)/validate-env.py" ]; then \
		if [ -d "$(VENV_DIR)" ]; then \
			. $(VENV_DIR)/bin/activate && $(PYTHON) $(SCRIPTS_DIR)/validate-env.py --strict; \
		else \
			$(PYTHON) $(SCRIPTS_DIR)/validate-env.py --strict; \
		fi; \
	else \
		echo "$(YELLOW)⚠️  validate-env.py が見つかりません$(NC)"; \
	fi

# =============================================================================
# 開発
# =============================================================================

test: ## テストを実行
	@echo "$(CYAN)🧪 テストを実行中...$(NC)"
	@echo "$(YELLOW)⚠️  このターゲットはプロジェクト固有のMakefileでオーバーライドしてください$(NC)"

lint: ## リントを実行
	@echo "$(CYAN)🔍 リントを実行中...$(NC)"
	@echo "$(YELLOW)⚠️  このターゲットはプロジェクト固有のMakefileでオーバーライドしてください$(NC)"

format: ## コードフォーマット
	@echo "$(CYAN)✨ コードをフォーマット中...$(NC)"
	@echo "$(YELLOW)⚠️  このターゲットはプロジェクト固有のMakefileでオーバーライドしてください$(NC)"

run: ## 開発サーバーを起動
	@echo "$(CYAN)🚀 開発サーバーを起動中...$(NC)"
	@echo "$(YELLOW)⚠️  このターゲットはプロジェクト固有のMakefileでオーバーライドしてください$(NC)"

# =============================================================================
# クリーンアップ
# =============================================================================

clean: ## 一時ファイルとキャッシュを削除
	@echo "$(CYAN)🧹 クリーンアップ中...$(NC)"
	@rm -rf __pycache__ .pytest_cache .mypy_cache .ruff_cache
	@find . -type d -name "__pycache__" -exec rm -rf {} + 2>/dev/null || true
	@find . -type f -name "*.pyc" -delete 2>/dev/null || true
	@find . -type f -name ".DS_Store" -delete 2>/dev/null || true
	@echo "$(GREEN)✅ クリーンアップ完了$(NC)"

clean-all: clean ## 仮想環境も含めて完全削除
	@echo "$(CYAN)🗑️  仮想環境を削除中...$(NC)"
	@rm -rf $(VENV_DIR)
	@echo "$(GREEN)✅ 完全クリーンアップ完了$(NC)"

# =============================================================================
# 情報
# =============================================================================

info: ## プロジェクト情報を表示
	@echo ""
	@echo "$(CYAN)━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━$(NC)"
	@echo "$(CYAN)📊 プロジェクト情報$(NC)"
	@echo "$(CYAN)━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━$(NC)"
	@echo ""
	@echo "$(GREEN)Python:$(NC) $$($(PYTHON) --version 2>/dev/null || echo 'Not found')"
	@echo "$(GREEN)uv:$(NC) $$($(UV) --version 2>/dev/null || echo 'Not installed')"
	@echo "$(GREEN)venv:$(NC) $$(if [ -d "$(VENV_DIR)" ]; then echo '$(GREEN)✅ 存在$(NC)'; else echo '$(YELLOW)❌ 未作成$(NC)'; fi)"
	@echo "$(GREEN).env:$(NC) $$(if [ -f ".env" ]; then echo '$(GREEN)✅ 存在$(NC)'; else echo '$(YELLOW)❌ 未作成$(NC)'; fi)"
	@echo ""
