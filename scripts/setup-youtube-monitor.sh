#!/bin/bash
################################################################################
# YouTube Auto-Monitor Setup Script
# LaunchAgent自動セットアップスクリプト
#
# 機能:
#   - LaunchAgent plistファイルのインストール
#   - 環境変数の設定確認
#   - ログディレクトリの作成
#   - 権限設定
#   - LaunchAgentの起動
################################################################################

set -euo pipefail

# カラー出力
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m' # No Color

echo_info() {
    echo -e "${BLUE}ℹ️  $1${NC}"
}

echo_success() {
    echo -e "${GREEN}✅ $1${NC}"
}

echo_warning() {
    echo -e "${YELLOW}⚠️  $1${NC}"
}

echo_error() {
    echo -e "${RED}❌ $1${NC}"
}

# プロジェクトルート
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(cd "$SCRIPT_DIR/.." && pwd)"

# LaunchAgentディレクトリ
LAUNCH_AGENTS_DIR="$HOME/Library/LaunchAgents"
PLIST_NAME="com.aiuelab.youtube-monitor.plist"
PLIST_SOURCE="$PROJECT_ROOT/config/$PLIST_NAME"
PLIST_DEST="$LAUNCH_AGENTS_DIR/$PLIST_NAME"

echo_info "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo_info "🎬 YouTube Auto-Monitor Setup"
echo_info "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

################################################################################
# Step 1: 環境チェック
################################################################################
echo_info ""
echo_info "Step 1/6: 環境チェック中..."

# macOSチェック
if [[ "$(uname -s)" != "Darwin" ]]; then
    echo_error "このスクリプトはmacOS専用です"
    echo_info "Linux環境ではcronを使用してください"
    exit 1
fi
echo_success "OS: macOS $(sw_vers -productVersion)"

# YouTube API Keyチェック
if [ -z "${YOUTUBE_API_KEY:-}" ] && [ -z "${GOOGLE_API_KEY:-}" ]; then
    echo_warning "YouTube API Keyが設定されていません"
    echo_info "人気度スコア取得には以下のいずれかの環境変数が必要です:"
    echo_info "  - YOUTUBE_API_KEY"
    echo_info "  - GOOGLE_API_KEY"
    echo_info ""
    echo_info "設定方法:"
    echo_info "  export YOUTUBE_API_KEY='your_api_key'"
    echo_info "  または ~/.zshrc や ~/.bashrc に追加"
else
    echo_success "YouTube API Key: 設定済み"
fi

# Pythonチェック
if ! command -v python3 &> /dev/null; then
    echo_error "Python3が見つかりません"
    exit 1
fi
echo_success "Python3: $(python3 --version)"

################################################################################
# Step 2: ログディレクトリ作成
################################################################################
echo_info ""
echo_info "Step 2/6: ログディレクトリ作成中..."

LOG_DIR="$PROJECT_ROOT/logs"
mkdir -p "$LOG_DIR"
chmod 755 "$LOG_DIR"
echo_success "ログディレクトリ: $LOG_DIR"

################################################################################
# Step 3: スクリプト権限設定
################################################################################
echo_info ""
echo_info "Step 3/6: スクリプト権限設定中..."

MONITOR_SCRIPT="$PROJECT_ROOT/scripts/youtube-auto-monitor.sh"
if [ ! -f "$MONITOR_SCRIPT" ]; then
    echo_error "監視スクリプトが見つかりません: $MONITOR_SCRIPT"
    exit 1
fi

chmod +x "$MONITOR_SCRIPT"
echo_success "実行権限設定: $MONITOR_SCRIPT"

################################################################################
# Step 4: plistファイル確認とインストール
################################################################################
echo_info ""
echo_info "Step 4/6: LaunchAgent plistファイル確認中..."

if [ ! -f "$PLIST_SOURCE" ]; then
    echo_error "plistファイルが見つかりません: $PLIST_SOURCE"
    exit 1
fi
echo_success "plistファイル: $PLIST_SOURCE"

# LaunchAgentsディレクトリ作成
mkdir -p "$LAUNCH_AGENTS_DIR"

# 既存のplistをアンロード（存在する場合）
if [ -f "$PLIST_DEST" ]; then
    echo_info "既存のLaunchAgentをアンロード中..."
    launchctl unload "$PLIST_DEST" 2>/dev/null || true
    echo_success "アンロード完了"
fi

# plistファイルをコピー
echo_info "plistファイルをインストール中..."
cp "$PLIST_SOURCE" "$PLIST_DEST"
chmod 644 "$PLIST_DEST"
echo_success "インストール完了: $PLIST_DEST"

################################################################################
# Step 5: LaunchAgentロード
################################################################################
echo_info ""
echo_info "Step 5/6: LaunchAgentロード中..."

if launchctl load "$PLIST_DEST" 2>&1; then
    echo_success "LaunchAgentロード完了"
else
    echo_error "LaunchAgentのロードに失敗しました"
    echo_info "手動でロードするには以下を実行してください:"
    echo_info "  launchctl load $PLIST_DEST"
    exit 1
fi

# ステータス確認
sleep 2
if launchctl list | grep -q "com.aiuelab.youtube-monitor"; then
    echo_success "LaunchAgent登録確認完了"
else
    echo_warning "LaunchAgentが登録されていない可能性があります"
fi

################################################################################
# Step 6: 設定情報表示
################################################################################
echo_info ""
echo_info "Step 6/6: 設定情報表示"
echo_info "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo_success "✅ セットアップ完了！"
echo_info "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo_info ""
echo_info "📋 設定詳細:"
echo_info "  - スケジュール: 毎日 9:00 AM"
echo_info "  - 監視スクリプト: $MONITOR_SCRIPT"
echo_info "  - LaunchAgent: $PLIST_DEST"
echo_info "  - ログディレクトリ: $LOG_DIR"
echo_info ""
echo_info "📝 管理コマンド:"
echo_info ""
echo_info "  # 手動実行（テスト用）"
echo_info "  bash $MONITOR_SCRIPT"
echo_info ""
echo_info "  # LaunchAgentのステータス確認"
echo_info "  launchctl list | grep youtube-monitor"
echo_info ""
echo_info "  # LaunchAgentの停止"
echo_info "  launchctl unload $PLIST_DEST"
echo_info ""
echo_info "  # LaunchAgentの再起動"
echo_info "  launchctl unload $PLIST_DEST"
echo_info "  launchctl load $PLIST_DEST"
echo_info ""
echo_info "  # LaunchAgentを即座に実行（スケジュール待たずに）"
echo_info "  launchctl start com.aiuelab.youtube-monitor"
echo_info ""
echo_info "  # ログ確認"
echo_info "  tail -f $LOG_DIR/youtube-auto-monitor-*.log"
echo_info "  tail -f $LOG_DIR/launchagent-stdout.log"
echo_info "  tail -f $LOG_DIR/launchagent-stderr.log"
echo_info ""
echo_info "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"
echo_info "🎉 YouTube自動監視が有効になりました！"
echo_info "━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━"

exit 0
