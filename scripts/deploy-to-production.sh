#!/bin/bash
#
# YouTube API Quota Dashboard - 本番環境デプロイメントスクリプト
#
# 使用方法:
#   ./deploy-to-production.sh [server_host] [server_user]
#
# 例:
#   ./deploy-to-production.sh dashboard.example.com deployer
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

# 定数定義
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"
PROJECT_NAME="youtube-dashboard"
DEPLOY_DIR="/opt/$PROJECT_NAME"
SERVICE_NAME="youtube-dashboard"

# ロゴ表示
echo -e "${CYAN}"
echo "╔═══════════════════════════════════════════════════════════════╗"
echo "║   YouTube API Quota Dashboard - Production Deployment        ║"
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

# 引数チェック
if [ $# -lt 2 ]; then
    print_error "使用方法: $0 [server_host] [server_user]"
    echo ""
    echo "例:"
    echo "  $0 dashboard.example.com deployer"
    echo ""
    exit 1
fi

SERVER_HOST="$1"
SERVER_USER="$2"
SERVER="$SERVER_USER@$SERVER_HOST"

# ステップ1: ローカル前提条件チェック
print_step "ステップ1: ローカル前提条件チェック"

# SSHキー確認
if [ ! -f ~/.ssh/id_rsa ] && [ ! -f ~/.ssh/id_ed25519 ]; then
    print_error "SSHキーが見つかりません"
    echo "SSHキーを生成してください: ssh-keygen -t ed25519"
    exit 1
fi
print_success "SSHキー確認完了"

# .env.production確認
if [ ! -f "$PROJECT_ROOT/.env.production" ]; then
    print_error ".env.productionが見つかりません"
    echo ""
    echo "まず環境変数を設定してください:"
    echo "  $PROJECT_ROOT/scripts/setup-production-env.sh"
    exit 1
fi
print_success ".env.production確認完了"

# ステップ2: サーバー接続確認
print_step "ステップ2: サーバー接続確認"
if ! ssh -o ConnectTimeout=5 "$SERVER" "echo 'Connection successful'" > /dev/null 2>&1; then
    print_error "サーバーに接続できません: $SERVER"
    echo ""
    echo "以下を確認してください:"
    echo "  1. サーバーがオンラインか"
    echo "  2. SSH接続情報が正しいか"
    echo "  3. SSHキーがサーバーに登録されているか"
    echo ""
    echo "SSHキーをサーバーに登録:"
    echo "  ssh-copy-id $SERVER"
    exit 1
fi
print_success "サーバー接続成功: $SERVER"

# ステップ3: サーバー前提条件チェック
print_step "ステップ3: サーバー前提条件チェック"

print_info "Python 3.11+のチェック..."
PYTHON_VERSION=$(ssh "$SERVER" "python3 --version 2>&1 | grep -oP '3\.\d+' || echo '0.0'")
if [ "$(printf '%s\n' "3.11" "$PYTHON_VERSION" | sort -V | head -n1)" != "3.11" ]; then
    print_error "Python 3.11以上が必要です（現在: $PYTHON_VERSION）"
    exit 1
fi
print_success "Python $PYTHON_VERSION 検出"

print_info "Nginxのチェック..."
if ! ssh "$SERVER" "command -v nginx" > /dev/null 2>&1; then
    print_error "Nginxがインストールされていません"
    echo "サーバーでNginxをインストールしてください:"
    echo "  sudo apt install nginx"
    exit 1
fi
print_success "Nginx検出"

# ステップ4: デプロイメントディレクトリ作成
print_step "ステップ4: デプロイメントディレクトリ作成"

ssh "$SERVER" "sudo mkdir -p $DEPLOY_DIR && \
              sudo chown $SERVER_USER:$SERVER_USER $DEPLOY_DIR && \
              mkdir -p $DEPLOY_DIR/{logs,.tech_cache}"
print_success "ディレクトリ作成完了"

# ステップ5: ソースコード転送
print_step "ステップ5: ソースコード転送"

print_info "必要なファイルをパッケージング中..."
cd "$PROJECT_ROOT"
tar czf /tmp/${PROJECT_NAME}-deploy.tar.gz \
    --exclude='venv' \
    --exclude='node_modules' \
    --exclude='.git' \
    --exclude='__pycache__' \
    --exclude='*.pyc' \
    --exclude='.pytest_cache' \
    --exclude='.mypy_cache' \
    --exclude='.ruff_cache' \
    --exclude='logs/*' \
    --exclude='.tech_cache/*' \
    src/ \
    requirements.txt \
    pyproject.toml \
    deployment/

print_info "ファイル転送中..."
scp /tmp/${PROJECT_NAME}-deploy.tar.gz "$SERVER:$DEPLOY_DIR/"
rm /tmp/${PROJECT_NAME}-deploy.tar.gz

print_info "ファイル展開中..."
ssh "$SERVER" "cd $DEPLOY_DIR && tar xzf ${PROJECT_NAME}-deploy.tar.gz && rm ${PROJECT_NAME}-deploy.tar.gz"
print_success "ソースコード転送完了"

# ステップ6: 環境変数転送
print_step "ステップ6: 環境変数転送"

scp "$PROJECT_ROOT/.env.production" "$SERVER:$DEPLOY_DIR/.env.production"
ssh "$SERVER" "chmod 600 $DEPLOY_DIR/.env.production"
print_success "環境変数転送完了"

# ステップ7: 仮想環境セットアップ
print_step "ステップ7: Python仮想環境セットアップ"

ssh "$SERVER" "cd $DEPLOY_DIR && \
              python3 -m venv venv && \
              source venv/bin/activate && \
              pip install --upgrade pip setuptools wheel && \
              pip install -r requirements.txt"
print_success "仮想環境セットアップ完了"

# ステップ8: ログディレクトリ作成
print_step "ステップ8: ログディレクトリ作成"

ssh "$SERVER" "sudo mkdir -p /var/log/$PROJECT_NAME && \
              sudo chown $SERVER_USER:$SERVER_USER /var/log/$PROJECT_NAME"
print_success "ログディレクトリ作成完了"

# ステップ9: Systemdサービス登録
print_step "ステップ9: Systemdサービス登録"

print_info "サービスファイルをコピー..."
scp "$PROJECT_ROOT/deployment/systemd/$SERVICE_NAME.service" "$SERVER:/tmp/"

print_info "サービスを登録..."
ssh "$SERVER" "sudo mv /tmp/$SERVICE_NAME.service /etc/systemd/system/ && \
              sudo chmod 644 /etc/systemd/system/$SERVICE_NAME.service && \
              sudo systemctl daemon-reload && \
              sudo systemctl enable $SERVICE_NAME"
print_success "Systemdサービス登録完了"

# ステップ10: Nginx設定インストール
print_step "ステップ10: Nginx設定インストール"

print_warning "Nginx設定は手動で行う必要があります"
print_info "以下のコマンドをサーバーで実行してください:"
echo ""
echo "  1. 設定ファイルをコピー:"
echo "     sudo cp $DEPLOY_DIR/deployment/nginx/$PROJECT_NAME.conf /etc/nginx/sites-available/"
echo ""
echo "  2. ドメイン名とSSL証明書パスを編集:"
echo "     sudo nano /etc/nginx/sites-available/$PROJECT_NAME.conf"
echo ""
echo "  3. サイトを有効化:"
echo "     sudo ln -s /etc/nginx/sites-available/$PROJECT_NAME.conf /etc/nginx/sites-enabled/"
echo "     sudo nginx -t"
echo "     sudo systemctl restart nginx"
echo ""

read -p "Nginx設定が完了したら Enter を押してください..." -r

# ステップ11: サービス起動
print_step "ステップ11: サービス起動"

ssh "$SERVER" "sudo systemctl start $SERVICE_NAME"
sleep 3  # サービス起動待機

# サービスステータス確認
if ssh "$SERVER" "sudo systemctl is-active --quiet $SERVICE_NAME"; then
    print_success "サービス起動成功"
else
    print_error "サービス起動失敗"
    echo ""
    echo "ログを確認してください:"
    echo "  ssh $SERVER \"sudo journalctl -u $SERVICE_NAME -n 50\""
    exit 1
fi

# ステップ12: ヘルスチェック
print_step "ステップ12: ヘルスチェック"

print_info "ヘルスチェック実行中（最大30秒）..."
for i in {1..30}; do
    if ssh "$SERVER" "curl -s http://localhost:8100/health > /dev/null 2>&1"; then
        print_success "ヘルスチェック成功"
        break
    fi

    if [ $i -eq 30 ]; then
        print_error "ヘルスチェックタイムアウト"
        echo ""
        echo "ログを確認してください:"
        echo "  ssh $SERVER \"tail -n 50 $DEPLOY_DIR/logs/tech_dashboard.log\""
        exit 1
    fi

    sleep 1
done

# ステップ13: デプロイメント情報表示
echo ""
echo -e "${GREEN}╔═══════════════════════════════════════════════════════════════╗${NC}"
echo -e "${GREEN}║              ✅ デプロイメント完了                            ║${NC}"
echo -e "${GREEN}╚═══════════════════════════════════════════════════════════════╝${NC}"
echo ""
echo -e "${CYAN}📊 デプロイメント情報:${NC}"
echo "  サーバー:       $SERVER_HOST"
echo "  デプロイ先:     $DEPLOY_DIR"
echo "  サービス:       $SERVICE_NAME"
echo "  ポート:         8100"
echo ""
echo -e "${CYAN}🔧 管理コマンド:${NC}"
echo "  サービス状態:   ssh $SERVER \"sudo systemctl status $SERVICE_NAME\""
echo "  ログ確認:       ssh $SERVER \"sudo journalctl -u $SERVICE_NAME -f\""
echo "  サービス再起動: ssh $SERVER \"sudo systemctl restart $SERVICE_NAME\""
echo "  サービス停止:   ssh $SERVER \"sudo systemctl stop $SERVICE_NAME\""
echo ""
echo -e "${CYAN}📝 次のステップ:${NC}"
echo "  1. SSL証明書を取得（Let's Encrypt）"
echo "  2. ブラウザでダッシュボードにアクセス"
echo "  3. 認証情報でログイン"
echo "  4. ダッシュボードが正常に動作することを確認"
echo ""
echo -e "${CYAN}🚨 ロールバック:${NC}"
echo "  問題が発生した場合:"
echo "    ssh $SERVER \"sudo systemctl stop $SERVICE_NAME\""
echo "    ssh $SERVER \"cd $DEPLOY_DIR && git checkout [previous_version]\""
echo "    ssh $SERVER \"sudo systemctl start $SERVICE_NAME\""
echo ""
