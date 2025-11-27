#!/bin/bash

# 🎯 Phase 7b-5: 統一CI/CD設定展開スクリプト
# 6プロジェクトへの自動展開ツール

set -e

# ============================================
# 設定
# ============================================
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
TEMPLATES_DIR="$(cd "$SCRIPT_DIR/../templates" && pwd)"
BASE_DIR="/Users/admin/Documents/AIUELAB"

# テンプレートファイル
CI_TEMPLATE="$TEMPLATES_DIR/ci-unified.yml"
PRECOMMIT_TEMPLATE="$TEMPLATES_DIR/.pre-commit-config-unified.yaml"

# プロジェクトリスト
PROJECTS=(
    "003-AnalyTube"                    # 優先度1: CI/CD未導入
    "00-final-hourglass"                # 優先度2: pre-commit未導入
    "000-AIUELAB-Launch-Initiative"     # 優先度3: 更新
    "002-quick-measure-app"             # 優先度3: 更新
    "Power5G"                           # 優先度3: 更新
    "001-final-hourglass"               # 優先度3: 更新
)

# 色設定
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# ============================================
# 関数定義
# ============================================

# ヘルプメッセージ
show_help() {
    cat << EOF
Usage: $(basename "$0") [OPTIONS]

統一CI/CD設定を6プロジェクトに展開します。

Options:
    -h, --help          このヘルプを表示
    -d, --dry-run       実際には変更せず、実行内容のみ表示
    -p, --project NAME  特定のプロジェクトのみ展開
    -b, --backup        既存設定をバックアップ（デフォルト: 有効）
    --no-backup         バックアップを作成しない
    --force             確認なしで実行

Examples:
    # ドライラン（実行内容の確認）
    $(basename "$0") --dry-run

    # 特定プロジェクトのみ展開
    $(basename "$0") --project 003-AnalyTube

    # 全プロジェクトに展開（確認あり）
    $(basename "$0")

    # 全プロジェクトに展開（確認なし）
    $(basename "$0") --force

EOF
}

# ログ関数
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# テンプレートファイルの存在確認
check_templates() {
    log_info "テンプレートファイルの確認中..."

    if [ ! -f "$CI_TEMPLATE" ]; then
        log_error "CI template not found: $CI_TEMPLATE"
        exit 1
    fi

    if [ ! -f "$PRECOMMIT_TEMPLATE" ]; then
        log_error "Pre-commit template not found: $PRECOMMIT_TEMPLATE"
        exit 1
    fi

    log_success "テンプレートファイル確認完了"
}

# バックアップディレクトリの作成
create_backup_dir() {
    local project_dir="$1"
    local backup_dir="$project_dir/.backup/phase7b-$(date +%Y%m%d-%H%M%S)"

    mkdir -p "$backup_dir"
    echo "$backup_dir"
}

# ファイルのバックアップ
backup_file() {
    local file="$1"
    local backup_dir="$2"

    if [ -f "$file" ]; then
        cp "$file" "$backup_dir/"
        log_success "Backed up: $(basename "$file")"
    fi
}

# プロジェクトへの展開
deploy_to_project() {
    local project="$1"
    local project_dir="$BASE_DIR/$project"

    echo ""
    log_info "========================================="
    log_info "プロジェクト: $project"
    log_info "========================================="

    # プロジェクトディレクトリの存在確認
    if [ ! -d "$project_dir" ]; then
        log_error "Project directory not found: $project_dir"
        return 1
    fi

    cd "$project_dir"

    # バックアップ作成
    if [ "$DO_BACKUP" = true ]; then
        log_info "バックアップ作成中..."
        BACKUP_DIR=$(create_backup_dir "$project_dir")
        backup_file ".github/workflows/ci.yml" "$BACKUP_DIR"
        backup_file ".pre-commit-config.yaml" "$BACKUP_DIR"
        log_success "バックアップ完了: $BACKUP_DIR"
    fi

    # GitHub Actions ディレクトリ作成
    if [ "$DRY_RUN" = false ]; then
        mkdir -p ".github/workflows"
    else
        log_info "[DRY-RUN] Would create: .github/workflows/"
    fi

    # CI workflow のコピー
    log_info "CI workflow をコピー中..."
    if [ "$DRY_RUN" = false ]; then
        cp "$CI_TEMPLATE" ".github/workflows/ci.yml"
        log_success "Deployed: .github/workflows/ci.yml"
    else
        log_info "[DRY-RUN] Would copy: $CI_TEMPLATE → .github/workflows/ci.yml"
    fi

    # Pre-commit 設定のコピー
    log_info "Pre-commit 設定をコピー中..."
    if [ "$DRY_RUN" = false ]; then
        cp "$PRECOMMIT_TEMPLATE" ".pre-commit-config.yaml"
        log_success "Deployed: .pre-commit-config.yaml"
    else
        log_info "[DRY-RUN] Would copy: $PRECOMMIT_TEMPLATE → .pre-commit-config.yaml"
    fi

    # Pre-commit インストール
    if command -v pre-commit &> /dev/null; then
        log_info "Pre-commit フックをインストール中..."
        if [ "$DRY_RUN" = false ]; then
            if pre-commit install 2>/dev/null; then
                log_success "Pre-commit hooks installed"
            else
                log_warning "Failed to install pre-commit hooks (may need to run manually)"
            fi
        else
            log_info "[DRY-RUN] Would run: pre-commit install"
        fi
    else
        log_warning "pre-commit not found. Please install: pip install pre-commit"
    fi

    # 確認メッセージ
    log_success "✅ $project への展開完了"
}

# 全プロジェクトへの展開
deploy_all() {
    local deployed=0
    local failed=0

    for project in "${PROJECTS[@]}"; do
        if deploy_to_project "$project"; then
            ((deployed++))
        else
            ((failed++))
        fi
    done

    echo ""
    log_info "========================================="
    log_info "展開結果サマリー"
    log_info "========================================="
    log_success "成功: $deployed プロジェクト"

    if [ $failed -gt 0 ]; then
        log_error "失敗: $failed プロジェクト"
    fi

    echo ""
    log_info "次のステップ:"
    log_info "1. 各プロジェクトで 'pre-commit run --all-files' を実行"
    log_info "2. テストブランチでプッシュしてCI動作を確認"
    log_info "3. 問題なければ main/develop ブランチにマージ"
}

# ============================================
# メイン処理
# ============================================

# デフォルト設定
DRY_RUN=false
DO_BACKUP=true
FORCE=false
SPECIFIC_PROJECT=""

# 引数解析
while [[ $# -gt 0 ]]; do
    case $1 in
        -h|--help)
            show_help
            exit 0
            ;;
        -d|--dry-run)
            DRY_RUN=true
            shift
            ;;
        -p|--project)
            SPECIFIC_PROJECT="$2"
            shift 2
            ;;
        -b|--backup)
            DO_BACKUP=true
            shift
            ;;
        --no-backup)
            DO_BACKUP=false
            shift
            ;;
        --force)
            FORCE=true
            shift
            ;;
        *)
            log_error "Unknown option: $1"
            show_help
            exit 1
            ;;
    esac
done

# ヘッダー表示
echo ""
log_info "========================================="
log_info "Phase 7b-5: 統一CI/CD設定展開スクリプト"
log_info "========================================="
echo ""

# テンプレート確認
check_templates

# ドライランモードの表示
if [ "$DRY_RUN" = true ]; then
    log_warning "ドライランモード: 実際には変更しません"
fi

# 確認プロンプト
if [ "$FORCE" = false ] && [ "$DRY_RUN" = false ]; then
    echo ""
    log_warning "以下のプロジェクトに統一CI/CD設定を展開します:"
    if [ -n "$SPECIFIC_PROJECT" ]; then
        echo "  - $SPECIFIC_PROJECT"
    else
        for project in "${PROJECTS[@]}"; do
            echo "  - $project"
        done
    fi
    echo ""
    read -p "続行しますか? (y/N): " -n 1 -r
    echo ""
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        log_info "キャンセルしました"
        exit 0
    fi
fi

# 展開実行
if [ -n "$SPECIFIC_PROJECT" ]; then
    # 特定プロジェクトのみ
    deploy_to_project "$SPECIFIC_PROJECT"
else
    # 全プロジェクト
    deploy_all
fi

echo ""
log_success "========================================="
log_success "Phase 7b-5 完了"
log_success "========================================="
