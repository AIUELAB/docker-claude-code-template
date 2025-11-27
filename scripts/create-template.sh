#!/bin/bash
# ==============================================================================
# AIUELAB プロジェクトテンプレート作成スクリプト
# ==============================================================================
#
# 使い方:
#   ./scripts/create-template.sh <出力先ディレクトリ> [新プロジェクト名]
#
# 例:
#   ./scripts/create-template.sh ~/new-project my-awesome-app
#   ./scripts/create-template.sh ../template
#
# ==============================================================================

set -e

# 色定義
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# ログ関数
info() { echo -e "${CYAN}ℹ️  $1${NC}"; }
success() { echo -e "${GREEN}✅ $1${NC}"; }
warn() { echo -e "${YELLOW}⚠️  $1${NC}"; }
error() { echo -e "${RED}❌ $1${NC}"; exit 1; }

# 引数チェック
if [ -z "$1" ]; then
    echo ""
    echo -e "${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo -e "${CYAN}📦 AIUELAB プロジェクトテンプレート作成ツール${NC}"
    echo -e "${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo ""
    echo "使い方:"
    echo "  $0 <出力先ディレクトリ> [新プロジェクト名]"
    echo ""
    echo "例:"
    echo "  $0 ~/Documents/new-project my-app"
    echo "  $0 ../aiuelab-template"
    echo ""
    exit 1
fi

OUTPUT_DIR="$1"
PROJECT_NAME="${2:-aiuelab-template}"
SOURCE_DIR="$(cd "$(dirname "$0")/.." && pwd)"

echo ""
echo -e "${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${CYAN}📦 AIUELAB プロジェクトテンプレート作成${NC}"
echo -e "${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""
info "ソース: $SOURCE_DIR"
info "出力先: $OUTPUT_DIR"
info "プロジェクト名: $PROJECT_NAME"
echo ""

# 出力先が存在するか確認
if [ -d "$OUTPUT_DIR" ]; then
    warn "出力先ディレクトリが既に存在します: $OUTPUT_DIR"
    read -p "上書きしますか？ (y/N): " confirm
    if [ "$confirm" != "y" ] && [ "$confirm" != "Y" ]; then
        error "中止しました"
    fi
    rm -rf "$OUTPUT_DIR"
fi

# 一時的な除外リストファイルを作成
EXCLUDE_FILE=$(mktemp)
cat > "$EXCLUDE_FILE" << 'EOF'
# ========================================
# 除外: 仮想環境・依存関係
# ========================================
venv/
venv311/
ENV/
env/
.venv/
node_modules/

# ========================================
# 除外: キャッシュ・一時ファイル
# ========================================
__pycache__/
*.py[cod]
.cache/
.claude_cache/
.mypy_cache/
.pytest_cache/
.ruff_cache/
.tech_cache/
.collaboration_cache/
.tmp/
*.egg-info/

# ========================================
# 除外: ログ・データベース
# ========================================
logs/
*.log
*.db
*.sqlite
*.sqlite3
.coverage
coverage.json
htmlcov/

# ========================================
# 除外: セッション・状態ファイル
# ========================================
.session/
.pids/
.mcp_pids/
.openai_cost/
.playwright-mcp/
consultation_data/

# ========================================
# 除外: 機密情報
# ========================================
.env
.env.mcp
.env.local
.env.production
key/
*.pem
*.key

# ========================================
# 除外: IDE・OS固有
# ========================================
.DS_Store
.idea/
*.swp
*.swo

# ========================================
# 除外: ビルド成果物
# ========================================
dist/
build/
*.egg

# ========================================
# 除外: テスト結果
# ========================================
test-results/

# ========================================
# 除外: バックアップ・アーカイブ
# ========================================
*.tar.gz
*.zip
*.bak
*.backup.*
snapshots/

# ========================================
# 除外: プロジェクト固有データ
# ========================================
tech_auto_adopter_registry/
.kairos/task_history.json
.kairos/project_memory.json
.rca_kaizen/detection_log.jsonl
project_memory.json
consultation_stats.json
codex_server.log
codex_startup_status.json
*.old_js_backup
*.old_removed

# ========================================
# 除外: Git
# ========================================
.git/
EOF

info "テンプレートを作成中..."

# rsync でコピー（除外リストを使用）
rsync -av --progress \
    --exclude-from="$EXCLUDE_FILE" \
    "$SOURCE_DIR/" "$OUTPUT_DIR/"

# 一時ファイルを削除
rm -f "$EXCLUDE_FILE"

success "ファイルのコピーが完了しました"

# ========================================
# テンプレート固有の調整
# ========================================

info "テンプレートを調整中..."

# .env.example を .env にコピー（存在する場合）
if [ -f "$OUTPUT_DIR/.env.example" ]; then
    cp "$OUTPUT_DIR/.env.example" "$OUTPUT_DIR/.env"
    success ".env.example → .env をコピー"
fi

# .env.mcp.example を .env.mcp にコピー（存在する場合）
if [ -f "$OUTPUT_DIR/.env.mcp.example" ]; then
    cp "$OUTPUT_DIR/.env.mcp.example" "$OUTPUT_DIR/.env.mcp"
    success ".env.mcp.example → .env.mcp をコピー"
fi

# 必要なディレクトリを作成
mkdir -p "$OUTPUT_DIR/logs"
mkdir -p "$OUTPUT_DIR/.session"
mkdir -p "$OUTPUT_DIR/.pids"
mkdir -p "$OUTPUT_DIR/.mcp_pids"
mkdir -p "$OUTPUT_DIR/.tech_cache"
mkdir -p "$OUTPUT_DIR/.kairos"
mkdir -p "$OUTPUT_DIR/.rca_kaizen"
success "必要なディレクトリを作成"

# プロジェクト固有ファイルをリセット
echo '{}' > "$OUTPUT_DIR/.kairos/task_history.json"
echo '{}' > "$OUTPUT_DIR/.kairos/project_memory.json"
echo '{"sessions": 0, "consultations": 0}' > "$OUTPUT_DIR/consultation_stats.json"
success "状態ファイルをリセット"

# README.md にプロジェクト名を反映（オプション）
if [ -f "$OUTPUT_DIR/README.md" ]; then
    sed -i '' "s/004-aiuelab-project-grow-up/$PROJECT_NAME/g" "$OUTPUT_DIR/README.md" 2>/dev/null || true
fi

# Git リポジトリを初期化
cd "$OUTPUT_DIR"
git init
git add .
git commit -m "Initial commit from AIUELAB template

🤖 Generated with AIUELAB template generator"
success "Gitリポジトリを初期化"

# サイズを計算
TEMPLATE_SIZE=$(du -sh "$OUTPUT_DIR" | cut -f1)

echo ""
echo -e "${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo -e "${GREEN}✅ テンプレート作成完了！${NC}"
echo -e "${GREEN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
echo ""
echo -e "📁 場所: ${CYAN}$OUTPUT_DIR${NC}"
echo -e "📊 サイズ: ${CYAN}$TEMPLATE_SIZE${NC}"
echo ""
echo -e "${YELLOW}次のステップ:${NC}"
echo "  1. cd $OUTPUT_DIR"
echo "  2. python3 -m venv venv && source venv/bin/activate"
echo "  3. pip install -r requirements.txt"
echo "  4. npm install"
echo "  5. cp .env.example .env  # APIキーを設定"
echo "  6. ./scripts/unified_claude_startup_v5.sh"
echo ""
