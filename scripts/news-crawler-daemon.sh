#!/bin/bash
#
# News Crawler Daemon - ニュースクローラーデーモン起動スクリプト
#
# 使用方法:
#   ./scripts/news-crawler-daemon.sh start   # 起動
#   ./scripts/news-crawler-daemon.sh stop    # 停止
#   ./scripts/news-crawler-daemon.sh status  # 状態確認
#   ./scripts/news-crawler-daemon.sh restart # 再起動
#

set -e

# プロジェクトルート
PROJECT_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$PROJECT_ROOT"

# PIDファイル
PID_FILE=".tech_cache/news_crawler.pid"
LOG_FILE="logs/news_crawler_daemon.log"

# ログディレクトリ作成
mkdir -p logs
mkdir -p .tech_cache

# 関数定義
start_daemon() {
    if [ -f "$PID_FILE" ]; then
        PID=$(cat "$PID_FILE")
        if ps -p "$PID" > /dev/null 2>&1; then
            echo "✅ News Crawler Daemon is already running (PID: $PID)"
            return 0
        else
            echo "⚠️  Stale PID file found, removing..."
            rm -f "$PID_FILE"
        fi
    fi

    echo "🚀 Starting News Crawler Daemon..."

    # 仮想環境アクティベート（存在する場合）
    if [ -d "venv" ]; then
        source venv/bin/activate
    fi

    # バックグラウンドで起動
    nohup python3 -m src.tech_auto_adopter.news_crawler.scheduler \
        --interval 60 \
        --log-level INFO \
        >> "$LOG_FILE" 2>&1 &

    PID=$!
    echo $PID > "$PID_FILE"

    echo "✅ News Crawler Daemon started (PID: $PID)"
    echo "📄 Log file: $LOG_FILE"
}

stop_daemon() {
    if [ ! -f "$PID_FILE" ]; then
        echo "❌ News Crawler Daemon is not running (no PID file)"
        return 1
    fi

    PID=$(cat "$PID_FILE")

    if ! ps -p "$PID" > /dev/null 2>&1; then
        echo "❌ News Crawler Daemon is not running (stale PID: $PID)"
        rm -f "$PID_FILE"
        return 1
    fi

    echo "⏹️  Stopping News Crawler Daemon (PID: $PID)..."
    kill "$PID"

    # 最大10秒待機
    for i in {1..10}; do
        if ! ps -p "$PID" > /dev/null 2>&1; then
            rm -f "$PID_FILE"
            echo "✅ News Crawler Daemon stopped"
            return 0
        fi
        sleep 1
    done

    # 強制終了
    echo "⚠️  Force killing daemon..."
    kill -9 "$PID" 2>/dev/null || true
    rm -f "$PID_FILE"
    echo "✅ News Crawler Daemon stopped (forced)"
}

status_daemon() {
    if [ ! -f "$PID_FILE" ]; then
        echo "❌ News Crawler Daemon is not running"
        return 1
    fi

    PID=$(cat "$PID_FILE")

    if ps -p "$PID" > /dev/null 2>&1; then
        echo "✅ News Crawler Daemon is running (PID: $PID)"

        # 最近のログを表示
        if [ -f "$LOG_FILE" ]; then
            echo ""
            echo "📄 Recent logs:"
            tail -20 "$LOG_FILE"
        fi

        return 0
    else
        echo "❌ News Crawler Daemon is not running (stale PID: $PID)"
        rm -f "$PID_FILE"
        return 1
    fi
}

restart_daemon() {
    echo "🔄 Restarting News Crawler Daemon..."
    stop_daemon || true
    sleep 2
    start_daemon
}

# メイン処理
case "${1:-}" in
    start)
        start_daemon
        ;;
    stop)
        stop_daemon
        ;;
    status)
        status_daemon
        ;;
    restart)
        restart_daemon
        ;;
    *)
        echo "Usage: $0 {start|stop|status|restart}"
        echo ""
        echo "Commands:"
        echo "  start   - Start the News Crawler Daemon"
        echo "  stop    - Stop the News Crawler Daemon"
        echo "  status  - Check daemon status"
        echo "  restart - Restart the daemon"
        exit 1
        ;;
esac
