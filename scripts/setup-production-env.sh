#!/bin/bash
#
# YouTube API Quota Dashboard - 本番環境変数セットアップスクリプト
#
# 使用方法:
#   ./setup-production-env.sh
#

set -e

# カラー定義
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
MAGENTA='\033[0;35m'
CYAN='\033[0;36m'
NC='\033[0m' # No Color

# ディレクトリ定義
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
ENV_EXAMPLE="$PROJECT_ROOT/.env.production.example"
ENV_PROD="$PROJECT_ROOT/.env.production"

# ロゴ表示
echo -e "${CYAN}"
echo "╔═══════════════════════════════════════════════════════════════╗"
echo "║   YouTube API Quota Dashboard - Production Environment Setup ║"
echo "╚═══════════════════════════════════════════════════════════════╝"
echo -e "${NC}"

# 関数定義
print_step() {
    echo -e "${BLUE}▶ $1${NC}"
}

print_success() {
    echo -e "${GREEN}✅ $1${NC}"
}

print_warning() {
    echo -e "${YELLOW}⚠️  $1${NC}"
}

print_error() {
    echo -e "${RED}❌ $1${NC}"
}

print_info() {
    echo -e "${CYAN}ℹ️  $1${NC}"
}

generate_secret_key() {
    # ランダムなシークレットキーを生成（urlsafeのbase64）
    python3 -c "import secrets; print(secrets.token_urlsafe(32))"
}

generate_password() {
    # ランダムなパスワードを生成（英数字記号混在）
    python3 -c "import secrets, string; chars = string.ascii_letters + string.digits + '!@#$%^&*'; print(''.join(secrets.choice(chars) for _ in range(20)))"
}

validate_domain() {
    local domain=$1
    if [[ $domain =~ ^[a-zA-Z0-9]([a-zA-Z0-9-]{0,61}[a-zA-Z0-9])?(\.[a-zA-Z]{2,})+$ ]]; then
        return 0
    else
        return 1
    fi
}

validate_port() {
    local port=$1
    if [[ $port =~ ^[0-9]+$ ]] && [ $port -ge 1 ] && [ $port -le 65535 ]; then
        return 0
    else
        return 1
    fi
}

validate_workers() {
    local workers=$1
    if [[ $workers =~ ^[0-9]+$ ]] && [ $workers -ge 1 ] && [ $workers -le 32 ]; then
        return 0
    else
        return 1
    fi
}

# ステップ1: テンプレート確認
print_step "ステップ1: テンプレートファイル確認"
if [ ! -f "$ENV_EXAMPLE" ]; then
    print_error "テンプレートファイルが見つかりません: $ENV_EXAMPLE"
    exit 1
fi
print_success "テンプレートファイル確認完了"

# ステップ2: 既存ファイルチェック
print_step "ステップ2: 既存設定ファイルチェック"
if [ -f "$ENV_PROD" ]; then
    print_warning "既存の.env.productionが見つかりました"
    echo ""
    read -p "バックアップを作成して上書きしますか？ (y/N): " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        print_info "操作をキャンセルしました"
        exit 0
    fi

    # バックアップ作成
    BACKUP_FILE="${ENV_PROD}.backup.$(date +%Y%m%d_%H%M%S)"
    cp "$ENV_PROD" "$BACKUP_FILE"
    print_success "バックアップ作成: $BACKUP_FILE"
fi

# ステップ3: インタラクティブ設定
print_step "ステップ3: 本番環境設定の入力"
echo ""
print_info "以下の質問に答えて本番環境を設定してください"
echo ""

# 3-1: ドメイン名
while true; do
    echo -e "${MAGENTA}1. ドメイン名を入力してください:${NC}"
    echo "   例: dashboard.example.com"
    read -p "   ドメイン名: " DOMAIN

    if validate_domain "$DOMAIN"; then
        print_success "ドメイン名: $DOMAIN"
        break
    else
        print_error "無効なドメイン名です。再入力してください。"
    fi
done
echo ""

# 3-2: 認証情報
echo -e "${MAGENTA}2. Basic認証の設定:${NC}"
read -p "   ユーザー名 (デフォルト: admin): " USERNAME
USERNAME=${USERNAME:-admin}
print_success "ユーザー名: $USERNAME"

echo ""
echo -e "${YELLOW}   パスワードを自動生成しますか？${NC}"
read -p "   自動生成 (推奨) [Y/n]: " AUTO_GEN_PASS
if [[ ! $AUTO_GEN_PASS =~ ^[Nn]$ ]]; then
    PASSWORD=$(generate_password)
    print_success "パスワード自動生成完了"
    print_warning "生成されたパスワード: $PASSWORD"
    print_warning "このパスワードを安全な場所に保存してください！"
else
    while true; do
        read -s -p "   パスワード: " PASSWORD
        echo ""
        read -s -p "   パスワード（確認）: " PASSWORD_CONFIRM
        echo ""

        if [ "$PASSWORD" = "$PASSWORD_CONFIRM" ]; then
            if [ ${#PASSWORD} -ge 12 ]; then
                print_success "パスワード設定完了"
                break
            else
                print_error "パスワードは12文字以上にしてください"
            fi
        else
            print_error "パスワードが一致しません"
        fi
    done
fi
echo ""

# 3-3: サーバー設定
echo -e "${MAGENTA}3. サーバー設定:${NC}"
while true; do
    read -p "   ポート番号 (デフォルト: 8100): " PORT
    PORT=${PORT:-8100}

    if validate_port "$PORT"; then
        print_success "ポート番号: $PORT"
        break
    else
        print_error "無効なポート番号です（1-65535）"
    fi
done

while true; do
    CPU_CORES=$(python3 -c "import os; print(os.cpu_count())")
    read -p "   ワーカー数 (デフォルト: $CPU_CORES): " WORKERS
    WORKERS=${WORKERS:-$CPU_CORES}

    if validate_workers "$WORKERS"; then
        print_success "ワーカー数: $WORKERS"
        break
    else
        print_error "無効なワーカー数です（1-32）"
    fi
done
echo ""

# 3-4: YouTube API Key
echo -e "${MAGENTA}4. YouTube API Key:${NC}"
print_info "YouTube APIキーを取得: https://console.cloud.google.com/"
read -p "   YouTube API Key: " YOUTUBE_API_KEY

if [ -z "$YOUTUBE_API_KEY" ]; then
    print_warning "YouTube API Keyが設定されていません"
    print_warning "後で.env.productionファイルを編集して設定してください"
    YOUTUBE_API_KEY="your_youtube_api_key_here"
else
    print_success "YouTube API Key設定完了"
fi
echo ""

# 3-5: SECRET_KEY生成
echo -e "${MAGENTA}5. セキュリティキー生成:${NC}"
SECRET_KEY=$(generate_secret_key)
print_success "SECRET_KEY自動生成完了"
echo ""

# ステップ4: 設定ファイル生成
print_step "ステップ4: 設定ファイル生成"

cat > "$ENV_PROD" << EOF
# YouTube API Quota Dashboard - 本番環境設定
# 自動生成日時: $(date '+%Y-%m-%d %H:%M:%S')
#
# ⚠️ 警告: このファイルには機密情報が含まれています
# - Gitにコミットしないでください
# - セキュアな場所に保管してください
# - 適切なファイル権限を設定してください (chmod 600)

# =============================================================================
# 環境設定
# =============================================================================
ENVIRONMENT=production

# =============================================================================
# ダッシュボード認証
# =============================================================================
DASHBOARD_USERNAME=$USERNAME
DASHBOARD_PASSWORD=$PASSWORD

# =============================================================================
# サーバー設定
# =============================================================================
DASHBOARD_HOST=0.0.0.0
DASHBOARD_PORT=$PORT
DASHBOARD_WORKERS=$WORKERS

# =============================================================================
# CORS設定
# =============================================================================
ALLOWED_ORIGINS=https://$DOMAIN

# =============================================================================
# ログ設定
# =============================================================================
LOG_LEVEL=INFO
LOG_FILE=/var/log/youtube-dashboard/dashboard.log

# =============================================================================
# YouTube API
# =============================================================================
YOUTUBE_API_KEY=$YOUTUBE_API_KEY

# =============================================================================
# セキュリティ設定
# =============================================================================
SECRET_KEY=$SECRET_KEY
ENABLE_CSRF=true

# =============================================================================
# パフォーマンス設定
# =============================================================================
CACHE_TTL=30
SSE_UPDATE_INTERVAL=30

# =============================================================================
# データベース（将来の拡張用）
# =============================================================================
# DATABASE_URL=postgresql://user:password@localhost/dashboard

# =============================================================================
# 監視・アラート（将来の拡張用）
# =============================================================================
# SLACK_WEBHOOK_URL=https://hooks.slack.com/services/YOUR/WEBHOOK/URL
# EMAIL_SMTP_HOST=smtp.gmail.com
# EMAIL_SMTP_PORT=587
# EMAIL_FROM=dashboard@example.com
# EMAIL_TO=admin@example.com
EOF

# ファイル権限設定（600: 所有者のみ読み書き可能）
chmod 600 "$ENV_PROD"
print_success "設定ファイル生成完了: $ENV_PROD"
print_success "ファイル権限設定: 600 (所有者のみアクセス可能)"

# ステップ5: 検証
print_step "ステップ5: 設定ファイル検証"

# 必須環境変数チェック
REQUIRED_VARS=(
    "ENVIRONMENT"
    "DASHBOARD_USERNAME"
    "DASHBOARD_PASSWORD"
    "DASHBOARD_HOST"
    "DASHBOARD_PORT"
    "SECRET_KEY"
)

VALIDATION_OK=true
for VAR in "${REQUIRED_VARS[@]}"; do
    if grep -q "^${VAR}=" "$ENV_PROD"; then
        VALUE=$(grep "^${VAR}=" "$ENV_PROD" | cut -d'=' -f2-)
        if [ -z "$VALUE" ] || [[ $VALUE == *"your_"* ]]; then
            print_warning "$VAR が未設定または仮の値です"
            VALIDATION_OK=false
        fi
    else
        print_error "$VAR が見つかりません"
        VALIDATION_OK=false
    fi
done

if [ "$VALIDATION_OK" = true ]; then
    print_success "必須環境変数の検証完了"
else
    print_warning "一部の環境変数が未設定です"
    print_info "後で $ENV_PROD を編集して設定してください"
fi

# ステップ6: サマリー表示
echo ""
echo -e "${GREEN}╔═══════════════════════════════════════════════════════════════╗${NC}"
echo -e "${GREEN}║              ✅ セットアップ完了                              ║${NC}"
echo -e "${GREEN}╚═══════════════════════════════════════════════════════════════╝${NC}"
echo ""
echo -e "${CYAN}📊 設定サマリー:${NC}"
echo "  環境:           production"
echo "  ドメイン:       https://$DOMAIN"
echo "  ユーザー名:     $USERNAME"
echo "  ポート:         $PORT"
echo "  ワーカー数:     $WORKERS"
echo "  設定ファイル:   $ENV_PROD"
if [ -n "$BACKUP_FILE" ]; then
    echo "  バックアップ:   $BACKUP_FILE"
fi
echo ""
echo -e "${YELLOW}🔒 セキュリティ情報:${NC}"
echo "  パスワード:     $PASSWORD"
echo "  SECRET_KEY:     ${SECRET_KEY:0:20}... (truncated)"
echo ""
print_warning "パスワードとSECRET_KEYを安全な場所に保存してください！"
echo ""
echo -e "${CYAN}🔧 次のステップ:${NC}"
echo "  1. 本番サーバーに設定ファイルをコピー:"
echo "     scp $ENV_PROD user@server:/opt/youtube-dashboard/.env.production"
echo ""
echo "  2. サーバーでファイル権限を確認:"
echo "     chmod 600 /opt/youtube-dashboard/.env.production"
echo ""
echo "  3. 環境変数を読み込んでサービスを起動:"
echo "     sudo systemctl start youtube-dashboard"
echo ""
echo "  4. 動作確認:"
echo "     curl https://$DOMAIN/health"
echo ""
echo -e "${CYAN}📝 編集が必要な場合:${NC}"
echo "  nano $ENV_PROD"
echo ""
echo -e "${CYAN}📚 ドキュメント:${NC}"
echo "  デプロイメントガイド: $PROJECT_ROOT/deployment/DEPLOYMENT_GUIDE.md"
echo ""
