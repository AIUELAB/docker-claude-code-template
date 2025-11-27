#!/bin/bash
#
# Tech Auto-Adopter スケジューラーセットアップスクリプト
#
# cronまたはsystemd timerを使用した定期実行を設定します。

set -e

PROJECT_ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$PROJECT_ROOT"

echo "======================================================================"
echo "Tech Auto-Adopter Scheduler Setup"
echo "======================================================================"
echo ""

# Python環境確認
echo "📋 Step 1: Checking Python environment..."
if ! command -v python3 &> /dev/null; then
    echo "❌ Python 3 is not installed"
    exit 1
fi

PYTHON_VERSION=$(python3 --version)
echo "   ✅ $PYTHON_VERSION"
echo ""

# プロジェクト依存関係確認
echo "📦 Step 2: Checking project dependencies..."
if [ ! -f "requirements.txt" ]; then
    echo "❌ requirements.txt not found"
    exit 1
fi

echo "   ✅ requirements.txt found"
echo ""

# スクリプト実行権限付与
echo "🔧 Step 3: Setting script permissions..."
chmod +x scripts/auto-adopt-articles.py
echo "   ✅ scripts/auto-adopt-articles.py is now executable"
echo ""

# ログディレクトリ作成
echo "📁 Step 4: Creating log directory..."
mkdir -p logs
echo "   ✅ logs/ directory created"
echo ""

# テスト実行
echo "🧪 Step 5: Testing auto-adoption script..."
echo "   Running dry-run mode..."
python3 scripts/auto-adopt-articles.py --dry-run --sites openai || {
    echo "❌ Test failed"
    exit 1
}
echo "   ✅ Test passed"
echo ""

# スケジューラー選択
echo "======================================================================"
echo "⏰ Scheduler Selection"
echo "======================================================================"
echo ""
echo "Select scheduler type:"
echo "  1) cron (recommended for most systems)"
echo "  2) systemd timer (Linux only)"
echo "  3) Manual (show instructions only)"
echo ""
read -p "Enter choice [1-3]: " SCHEDULER_CHOICE

case $SCHEDULER_CHOICE in
    1)
        echo ""
        echo "📝 Cron Setup Instructions:"
        echo "======================================================================"
        echo ""
        echo "1. Open crontab editor:"
        echo "   crontab -e"
        echo ""
        echo "2. Add the following lines (adjust paths and schedule as needed):"
        echo ""
        cat config/crontab.example | grep -A 2 "^0 9"
        echo ""
        echo "3. Save and exit"
        echo ""
        echo "4. Verify cron job is registered:"
        echo "   crontab -l"
        echo ""
        echo "Full example file: config/crontab.example"
        echo ""
        ;;

    2)
        echo ""
        echo "⚙️  systemd Timer Setup Instructions:"
        echo "======================================================================"
        echo ""
        echo "Creating systemd service and timer files..."
        echo ""

        # サービスファイル作成
        cat > /tmp/tech-auto-adopter.service << EOF
[Unit]
Description=Tech Auto-Adopter News Crawler
After=network.target

[Service]
Type=oneshot
WorkingDirectory=$PROJECT_ROOT
ExecStart=/usr/bin/python3 $PROJECT_ROOT/scripts/auto-adopt-articles.py --sites openai anthropic --create-issues
StandardOutput=append:$PROJECT_ROOT/logs/auto_adopt_systemd.log
StandardError=append:$PROJECT_ROOT/logs/auto_adopt_systemd.log

[Install]
WantedBy=multi-user.target
EOF

        # タイマーファイル作成
        cat > /tmp/tech-auto-adopter.timer << EOF
[Unit]
Description=Tech Auto-Adopter Daily Timer
Requires=tech-auto-adopter.service

[Timer]
OnCalendar=daily
OnCalendar=09:00
Persistent=true

[Install]
WantedBy=timers.target
EOF

        echo "Files created in /tmp/"
        echo ""
        echo "To install:"
        echo "   sudo cp /tmp/tech-auto-adopter.service /etc/systemd/system/"
        echo "   sudo cp /tmp/tech-auto-adopter.timer /etc/systemd/system/"
        echo "   sudo systemctl daemon-reload"
        echo "   sudo systemctl enable tech-auto-adopter.timer"
        echo "   sudo systemctl start tech-auto-adopter.timer"
        echo ""
        echo "To check status:"
        echo "   sudo systemctl status tech-auto-adopter.timer"
        echo "   sudo systemctl list-timers"
        echo ""
        ;;

    3)
        echo ""
        echo "📖 Manual Execution Instructions:"
        echo "======================================================================"
        echo ""
        echo "Run manually:"
        echo "   cd $PROJECT_ROOT"
        echo "   python3 scripts/auto-adopt-articles.py"
        echo ""
        echo "With options:"
        echo "   python3 scripts/auto-adopt-articles.py --sites openai --threshold 75.0"
        echo "   python3 scripts/auto-adopt-articles.py --create-issues --create-prs"
        echo "   python3 scripts/auto-adopt-articles.py --dry-run"
        echo ""
        echo "See full documentation:"
        echo "   python3 scripts/auto-adopt-articles.py --help"
        echo ""
        ;;

    *)
        echo "Invalid choice"
        exit 1
        ;;
esac

echo "======================================================================"
echo "✅ Setup Complete!"
echo "======================================================================"
echo ""
echo "Next steps:"
echo "  1. Review config/crontab.example for scheduling options"
echo "  2. Test: python3 scripts/auto-adopt-articles.py --dry-run"
echo "  3. Monitor logs: tail -f logs/auto_adopt_*.log"
echo ""
