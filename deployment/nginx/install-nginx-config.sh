#!/bin/bash
#
# YouTube API Quota Dashboard - Nginx設定インストールスクリプト
#
# 使用方法:
#   sudo ./install-nginx-config.sh
#

set -e

# カラー定義
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

# ロゴ表示
echo -e "${BLUE}"
echo "╔══════════════════════════════════════════════════════════╗"
echo "║   YouTube API Quota Dashboard - Nginx Setup             ║"
echo "╚══════════════════════════════════════════════════════════╝"
echo -e "${NC}"

# rootチェック
if [ "$EUID" -ne 0 ]; then
    echo -e "${RED}❌ このスクリプトはroot権限で実行してください${NC}"
    echo "   使用方法: sudo $0"
    exit 1
fi

# 変数定義
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
CONFIG_FILE="${SCRIPT_DIR}/youtube-dashboard.conf"
NGINX_AVAILABLE="/etc/nginx/sites-available/youtube-dashboard"
NGINX_ENABLED="/etc/nginx/sites-enabled/youtube-dashboard"
NGINX_CONF_DIR="/etc/nginx"
LOG_DIR="/var/log/nginx"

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

# ステップ1: Nginxインストール確認
print_step "ステップ1: Nginxインストール確認"
if ! command -v nginx &> /dev/null; then
    print_error "Nginxがインストールされていません"
    echo ""
    echo "インストール方法:"
    echo "  Ubuntu/Debian: sudo apt install nginx"
    echo "  CentOS/RHEL:   sudo yum install nginx"
    echo "  macOS:         brew install nginx"
    exit 1
fi
print_success "Nginx $(nginx -v 2>&1 | grep -oP 'nginx/\K[0-9.]+') 検出"

# ステップ2: 設定ファイル確認
print_step "ステップ2: 設定ファイル確認"
if [ ! -f "$CONFIG_FILE" ]; then
    print_error "設定ファイルが見つかりません: $CONFIG_FILE"
    exit 1
fi
print_success "設定ファイル確認完了"

# ステップ3: ディレクトリ作成
print_step "ステップ3: 必要なディレクトリを作成"

# sites-available/enabledディレクトリ作成（Debian/Ubuntu style）
mkdir -p "$(dirname "$NGINX_AVAILABLE")"
mkdir -p "$(dirname "$NGINX_ENABLED")"
print_success "sites-available/enabled ディレクトリ作成"

# ログディレクトリ作成
mkdir -p "$LOG_DIR"
print_success "ログディレクトリ作成"

# Let's Encrypt用ディレクトリ（オプション）
mkdir -p /var/www/certbot
print_success "Let's Encrypt用ディレクトリ作成"

# ステップ4: 設定ファイルコピー
print_step "ステップ4: 設定ファイルをコピー"

# バックアップ作成（既存ファイルがある場合）
if [ -f "$NGINX_AVAILABLE" ]; then
    BACKUP_FILE="${NGINX_AVAILABLE}.backup.$(date +%Y%m%d_%H%M%S)"
    cp "$NGINX_AVAILABLE" "$BACKUP_FILE"
    print_warning "既存設定をバックアップ: $BACKUP_FILE"
fi

# 設定ファイルコピー
cp "$CONFIG_FILE" "$NGINX_AVAILABLE"
chmod 644 "$NGINX_AVAILABLE"
print_success "設定ファイルコピー完了"

# ステップ5: シンボリックリンク作成
print_step "ステップ5: サイトを有効化"

# 既存のシンボリックリンク削除
if [ -L "$NGINX_ENABLED" ]; then
    rm "$NGINX_ENABLED"
    print_warning "既存のシンボリックリンクを削除"
fi

# 新しいシンボリックリンク作成
ln -s "$NGINX_AVAILABLE" "$NGINX_ENABLED"
print_success "サイトを有効化"

# ステップ6: 設定ファイルのカスタマイズ確認
print_step "ステップ6: 設定ファイルのカスタマイズ確認"
echo ""
print_warning "以下の項目を編集してください:"
echo "  1. server_name: your-domain.com → 実際のドメイン名"
echo "  2. SSL証明書パス: /etc/letsencrypt/live/your-domain.com/..."
echo "  3. 静的ファイルパス: /opt/youtube-dashboard/..."
echo ""
echo "編集コマンド:"
echo "  sudo nano $NGINX_AVAILABLE"
echo ""

read -p "設定ファイルをカスタマイズしましたか？ (y/N): " -n 1 -r
echo
if [[ ! $REPLY =~ ^[Yy]$ ]]; then
    print_warning "設定ファイルをカスタマイズしてから再実行してください"
    echo "中断: Nginx再起動をスキップします"
    exit 0
fi

# ステップ7: 設定ファイルのテスト
print_step "ステップ7: 設定ファイルの検証"
if nginx -t; then
    print_success "設定ファイルの検証成功"
else
    print_error "設定ファイルにエラーがあります"
    echo ""
    echo "エラーを修正してから再実行してください:"
    echo "  sudo nano $NGINX_AVAILABLE"
    echo "  sudo nginx -t"
    exit 1
fi

# ステップ8: Nginx再起動
print_step "ステップ8: Nginxを再起動"

if systemctl restart nginx; then
    print_success "Nginx再起動成功"
else
    print_error "Nginx再起動失敗"
    echo ""
    echo "ログを確認してください:"
    echo "  sudo journalctl -u nginx -n 50"
    echo "  sudo tail -n 50 /var/log/nginx/error.log"
    exit 1
fi

# ステップ9: ステータス確認
print_step "ステップ9: ステータス確認"
if systemctl is-active --quiet nginx; then
    print_success "Nginxは正常に稼働しています"
else
    print_error "Nginxが起動していません"
    echo ""
    echo "ステータス確認:"
    echo "  sudo systemctl status nginx"
    exit 1
fi

# ステップ10: Let's Encrypt証明書取得（オプション）
print_step "ステップ10: SSL証明書の取得（オプション）"
echo ""
print_warning "Let's Encrypt証明書を取得する場合:"
echo ""
echo "1. Certbotをインストール:"
echo "   Ubuntu/Debian: sudo apt install certbot python3-certbot-nginx"
echo "   CentOS/RHEL:   sudo yum install certbot python3-certbot-nginx"
echo ""
echo "2. 証明書を取得:"
echo "   sudo certbot --nginx -d your-domain.com -d www.your-domain.com"
echo ""
echo "3. 自動更新を設定:"
echo "   sudo systemctl enable certbot.timer"
echo "   sudo systemctl start certbot.timer"
echo ""

# 完了メッセージ
echo ""
echo -e "${GREEN}╔══════════════════════════════════════════════════════════╗${NC}"
echo -e "${GREEN}║              ✅ インストール完了                         ║${NC}"
echo -e "${GREEN}╚══════════════════════════════════════════════════════════╝${NC}"
echo ""
echo -e "${BLUE}📊 セットアップ情報:${NC}"
echo "  設定ファイル:   $NGINX_AVAILABLE"
echo "  シンボリック:   $NGINX_ENABLED"
echo "  アクセスログ:   $LOG_DIR/youtube-dashboard-access.log"
echo "  エラーログ:     $LOG_DIR/youtube-dashboard-error.log"
echo ""
echo -e "${BLUE}🔧 次のステップ:${NC}"
echo "  1. ドメイン名とSSL証明書を設定"
echo "  2. uvicornサービスを起動"
echo "  3. ブラウザでhttps://your-domain.comにアクセス"
echo ""
echo -e "${BLUE}📝 有用なコマンド:${NC}"
echo "  設定編集:       sudo nano $NGINX_AVAILABLE"
echo "  設定テスト:     sudo nginx -t"
echo "  Nginx再起動:    sudo systemctl restart nginx"
echo "  ログ確認:       sudo tail -f $LOG_DIR/youtube-dashboard-error.log"
echo "  ステータス:     sudo systemctl status nginx"
echo ""
