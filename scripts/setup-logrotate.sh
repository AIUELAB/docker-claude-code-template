#!/bin/bash
# ログローテーション設定スクリプト（macOS対応）
#
# macOSでは/etc/logrotate.dが存在しないため、
# newsyslogを使用してログローテーションを設定します
#
# 使用方法:
#   ./scripts/setup-logrotate.sh install   # ログローテーション設定をインストール
#   ./scripts/setup-logrotate.sh uninstall # 設定を削除
#   ./scripts/setup-logrotate.sh status    # 現在の設定を表示

set -e

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LOG_DIR="$PROJECT_ROOT/logs"
NEWSYSLOG_CONF="/usr/local/etc/newsyslog.d/youtube-discovery.conf"
CUSTOM_CONF="$PROJECT_ROOT/.logrotate/youtube-discovery.conf"

# ログディレクトリ作成
mkdir -p "$LOG_DIR"
mkdir -p "$PROJECT_ROOT/.logrotate"

# newsyslog設定の作成
create_newsyslog_config() {
    cat > "$CUSTOM_CONF" << EOF
# YouTube Discovery ログローテーション設定
# フォーマット: logfilename [owner:group] mode count size when flags [/pid_file] [sig_num]

# デイリーログ: 30日保持、サイズ制限なし
$LOG_DIR/tech-discover-*.log    644  30    *     \$D0   J

# Cronログ: 100MB制限、7世代保持
$LOG_DIR/tech-discover-cron.log  644  7     100   *      J

# エラーログ: 50MB制限、10世代保持
$LOG_DIR/youtube-discovery-errors.log 644 10 50 * J

# 評価ログ: 200MB制限、14世代保持
$LOG_DIR/youtube-*.log           644  14    200   *      J
EOF
}

# カスタムローテーションスクリプトの作成（手動実行用）
create_rotation_script() {
    cat > "$PROJECT_ROOT/scripts/rotate-youtube-logs.sh" << 'EOF'
#!/bin/bash
# YouTube Discovery ログローテーション手動実行スクリプト

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
LOG_DIR="$PROJECT_ROOT/logs"
ARCHIVE_DIR="$LOG_DIR/archive"

# アーカイブディレクトリ作成
mkdir -p "$ARCHIVE_DIR"

# ログファイルをローテーション
rotate_log() {
    local log_file="$1"
    local max_size_mb="$2"
    local max_archives="$3"

    if [ ! -f "$log_file" ]; then
        return
    fi

    # ファイルサイズチェック（MB単位）
    local size_mb=$(du -m "$log_file" | cut -f1)

    if [ "$size_mb" -ge "$max_size_mb" ]; then
        echo "🔄 Rotating: $(basename "$log_file") (${size_mb}MB)"

        # タイムスタンプ付きでアーカイブ
        local timestamp=$(date +%Y%m%d-%H%M%S)
        local basename=$(basename "$log_file" .log)
        local archive_name="${basename}-${timestamp}.log.gz"

        # 圧縮してアーカイブ
        gzip -c "$log_file" > "$ARCHIVE_DIR/$archive_name"

        # 元のファイルをクリア
        > "$log_file"

        echo "   ✅ Archived to: $archive_name"

        # 古いアーカイブを削除（max_archives以上の場合）
        local archive_count=$(ls -1 "$ARCHIVE_DIR/${basename}"-*.log.gz 2>/dev/null | wc -l)
        if [ "$archive_count" -gt "$max_archives" ]; then
            local to_delete=$((archive_count - max_archives))
            echo "   🗑️  Deleting $to_delete old archives..."
            ls -1t "$ARCHIVE_DIR/${basename}"-*.log.gz | tail -"$to_delete" | xargs rm -f
        fi
    fi
}

echo "═══════════════════════════════════════════════════════════"
echo "🔄 YouTube Discovery Log Rotation"
echo "═══════════════════════════════════════════════════════════"

# 各ログファイルをローテーション
# rotate_log <ログファイル> <最大サイズMB> <保持世代数>
rotate_log "$LOG_DIR/tech-discover-cron.log" 100 7
rotate_log "$LOG_DIR/youtube-discovery-errors.log" 50 10

# デイリーログは30日より古いものを削除
echo "🗑️  Cleaning old daily logs (>30 days)..."
find "$LOG_DIR" -name "tech-discover-*.log" -type f -mtime +30 -delete

# その他のYouTubeログは14日より古いものを削除
echo "🗑️  Cleaning old YouTube logs (>14 days)..."
find "$LOG_DIR" -name "youtube-*.log" -type f -mtime +14 -delete

# アーカイブディレクトリのサイズ表示
echo ""
echo "📊 Archive statistics:"
echo "   Total archives: $(ls -1 "$ARCHIVE_DIR"/*.log.gz 2>/dev/null | wc -l)"
echo "   Archive size: $(du -sh "$ARCHIVE_DIR" | cut -f1)"

echo "═══════════════════════════════════════════════════════════"
echo "✅ Log rotation completed"
echo "═══════════════════════════════════════════════════════════"
EOF

    chmod +x "$PROJECT_ROOT/scripts/rotate-youtube-logs.sh"
}

# cronジョブに追加（週次ログローテーション）
install_rotation_cron() {
    local rotation_script="$PROJECT_ROOT/scripts/rotate-youtube-logs.sh"
    local cron_entry="0 2 * * 0 $rotation_script >> $LOG_DIR/logrotate.log 2>&1"

    # 既存のエントリを確認
    if crontab -l 2>/dev/null | grep -q "$rotation_script"; then
        echo "⚠️  Log rotation cron job already exists"
        return
    fi

    # cronに追加
    (crontab -l 2>/dev/null || true; echo "$cron_entry") | crontab -
    echo "✅ Added weekly log rotation cron job (Sunday 2:00 AM)"
}

# インストール
install() {
    echo "📥 Installing log rotation configuration..."

    # 設定ファイル作成
    create_newsyslog_config
    echo "✅ Created newsyslog config: $CUSTOM_CONF"

    # ローテーションスクリプト作成
    create_rotation_script
    echo "✅ Created rotation script: $PROJECT_ROOT/scripts/rotate-youtube-logs.sh"

    # cronジョブ追加
    install_rotation_cron

    echo ""
    echo "═══════════════════════════════════════════════════════════"
    echo "✅ Log rotation setup completed!"
    echo "═══════════════════════════════════════════════════════════"
    echo ""
    echo "Configuration:"
    echo "  - Daily logs: 30 days retention"
    echo "  - Cron logs: 100MB max, 7 generations"
    echo "  - Error logs: 50MB max, 10 generations"
    echo ""
    echo "Manual rotation:"
    echo "  $PROJECT_ROOT/scripts/rotate-youtube-logs.sh"
    echo ""
    echo "Automatic rotation:"
    echo "  Weekly (Sunday 2:00 AM)"
}

# アンインストール
uninstall() {
    echo "🗑️  Uninstalling log rotation configuration..."

    # 設定ファイル削除
    if [ -f "$CUSTOM_CONF" ]; then
        rm "$CUSTOM_CONF"
        echo "✅ Removed config: $CUSTOM_CONF"
    fi

    # cronジョブ削除
    local rotation_script="$PROJECT_ROOT/scripts/rotate-youtube-logs.sh"
    if crontab -l 2>/dev/null | grep -q "$rotation_script"; then
        crontab -l 2>/dev/null | grep -v "$rotation_script" | crontab -
        echo "✅ Removed cron job"
    fi

    echo "✅ Log rotation configuration uninstalled"
}

# ステータス表示
show_status() {
    echo ""
    echo "═══════════════════════════════════════════════════════════"
    echo "📊 Log Rotation Status"
    echo "═══════════════════════════════════════════════════════════"
    echo ""

    # 設定ファイルの確認
    if [ -f "$CUSTOM_CONF" ]; then
        echo "✅ Configuration: Installed"
        echo "   Location: $CUSTOM_CONF"
    else
        echo "❌ Configuration: Not installed"
    fi

    # ローテーションスクリプトの確認
    if [ -x "$PROJECT_ROOT/scripts/rotate-youtube-logs.sh" ]; then
        echo "✅ Rotation script: Installed"
    else
        echo "❌ Rotation script: Not installed"
    fi

    # cronジョブの確認
    local rotation_script="$PROJECT_ROOT/scripts/rotate-youtube-logs.sh"
    if crontab -l 2>/dev/null | grep -q "$rotation_script"; then
        echo "✅ Cron job: Installed"
        echo "   Schedule: Weekly (Sunday 2:00 AM)"
    else
        echo "❌ Cron job: Not installed"
    fi

    # ログディレクトリの状態
    echo ""
    echo "─────────────────────────────────────────────────────────"
    echo "Log directory status:"
    if [ -d "$LOG_DIR" ]; then
        echo "  Location: $LOG_DIR"
        echo "  Size: $(du -sh "$LOG_DIR" | cut -f1)"
        echo "  Files: $(find "$LOG_DIR" -type f -name "*.log" | wc -l)"

        # アーカイブの状態
        if [ -d "$LOG_DIR/archive" ]; then
            echo "  Archives: $(ls -1 "$LOG_DIR/archive"/*.log.gz 2>/dev/null | wc -l)"
        fi
    fi

    echo "═══════════════════════════════════════════════════════════"
}

# メイン処理
case "${1:-}" in
    install)
        install
        ;;
    uninstall)
        uninstall
        ;;
    status)
        show_status
        ;;
    *)
        echo "Usage: $0 {install|uninstall|status}"
        echo ""
        echo "Commands:"
        echo "  install   - Install log rotation configuration"
        echo "  uninstall - Remove log rotation configuration"
        echo "  status    - Show current configuration status"
        echo ""
        echo "Example:"
        echo "  $0 install"
        exit 1
        ;;
esac
