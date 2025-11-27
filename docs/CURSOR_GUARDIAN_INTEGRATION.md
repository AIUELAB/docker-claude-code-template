# Cursor ガーディアン - 統合ガイド

## 既存システムへの統合方法

### 1. 統合起動スクリプトへの組み込み

#### `unified_claude_startup_v5.sh` への統合

既存の起動スクリプトにリソースチェックを追加します。

```bash
# 以下のコードを unified_claude_startup_v5.sh の先頭付近に追加

# ========================================
# リソースチェック（Cursor Guardian）
# ========================================
echo "🔍 システムリソースをチェックしています..."

if ! python3 scripts/cursor-guardian.py check --project-root "$PROJECT_ROOT" 2>/dev/null; then
    echo ""
    echo "⚠️  警告: システムが高負荷です"
    echo ""

    read -p "それでも続行しますか？ (y/N): " -n 1 -r
    echo ""

    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        echo "起動を中止しました。"
        echo ""
        echo "最適化推奨を確認するには:"
        echo "  python3 scripts/cursor-guardian.py optimize"
        exit 1
    fi
fi

echo "✅ リソースチェック完了"
echo ""
```

#### 完全な統合例

```bash
#!/bin/bash
# unified_claude_startup_v5_with_guardian.sh

set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

# ========================================
# Cursor Guardian - リソースチェック
# ========================================
echo "=========================================="
echo "  統合起動スクリプト v5.1 (with Guardian)"
echo "=========================================="
echo ""

echo "🔍 システムリソースをチェックしています..."
echo ""

if python3 "$SCRIPT_DIR/cursor-guardian.py" check --project-root "$PROJECT_ROOT"; then
    echo ""
    echo "✅ リソースチェック完了 - 起動を続行します"
    echo ""
else
    echo ""
    echo "⚠️  システムが高負荷です。以下の対処を推奨します:"
    echo ""

    # 最適化推奨を表示
    python3 "$SCRIPT_DIR/cursor-guardian.py" optimize --project-root "$PROJECT_ROOT" | head -20

    echo ""
    read -p "それでも起動を続行しますか？ (y/N): " -n 1 -r
    echo ""

    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        echo "起動を中止しました。"
        exit 1
    fi

    echo ""
    echo "⚠️  強制起動モード - 監視を強化します"
    echo ""
fi

# ========================================
# 以降は既存の起動処理
# ========================================

# UnifiedMCPManager起動
echo "🔧 UnifiedMCPManagerを起動中..."
python3 "$SCRIPT_DIR/mcp-unified-manager.py" start

# Serena起動
echo "✨ Serenaサーバーを起動中..."
python3 "$SCRIPT_DIR/start_serena_server.py" &

# Codex起動
echo "🤖 Codexサーバーを起動中..."
python3 "$SCRIPT_DIR/start_codex_server.py" &

# PDCAガーディアン起動
echo "🎯 PDCAガーディアンを起動中..."
python3 "$SCRIPT_DIR/start_pdca_guardian.sh" &

echo ""
echo "✅ すべてのシステムが起動しました"
echo ""

# バックグラウンドでリソース監視を開始（オプション）
# python3 "$SCRIPT_DIR/cursor-guardian.py" monitor --interval 5 > /tmp/cursor-guardian.log 2>&1 &
# echo "📊 リソース監視をバックグラウンドで開始しました"
# echo "    ログ: /tmp/cursor-guardian.log"
```

### 2. cron/launchdによる定期監視

#### cron設定例（Linux）

```bash
# crontabに追加
# 10分ごとにリソースチェックを実行し、問題があれば通知

*/10 * * * * cd /path/to/project && python3 scripts/cursor-guardian.py check || echo "Warning: High system load" | mail -s "Cursor Guardian Alert" user@example.com
```

#### launchd設定例（macOS）

```xml
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0">
<dict>
    <key>Label</key>
    <string>com.aiuelab.cursor-guardian</string>

    <key>ProgramArguments</key>
    <array>
        <string>/usr/bin/python3</string>
        <string>/Users/admin/Documents/AIUELAB/004-aiuelab-project-grow-up/scripts/cursor-guardian.py</string>
        <string>check</string>
    </array>

    <key>WorkingDirectory</key>
    <string>/Users/admin/Documents/AIUELAB/004-aiuelab-project-grow-up</string>

    <key>StartInterval</key>
    <integer>600</integer> <!-- 10分ごと -->

    <key>StandardOutPath</key>
    <string>/tmp/cursor-guardian.log</string>

    <key>StandardErrorPath</key>
    <string>/tmp/cursor-guardian-error.log</string>
</dict>
</plist>
```

```bash
# インストール
cp com.aiuelab.cursor-guardian.plist ~/Library/LaunchAgents/
launchctl load ~/Library/LaunchAgents/com.aiuelab.cursor-guardian.plist

# 状態確認
launchctl list | grep cursor-guardian

# アンインストール
launchctl unload ~/Library/LaunchAgents/com.aiuelab.cursor-guardian.plist
rm ~/Library/LaunchAgents/com.aiuelab.cursor-guardian.plist
```

### 3. プリコミットフックへの統合

```bash
# .git/hooks/pre-commit

#!/bin/bash

# リソースチェック
if ! python3 scripts/cursor-guardian.py check --project-root "$(git rev-parse --show-toplevel)" 2>/dev/null; then
    echo ""
    echo "⚠️  警告: システムが高負荷です"
    echo "コミット前にリソースを最適化することを推奨します。"
    echo ""

    read -p "それでもコミットを続行しますか？ (y/N): " -n 1 -r
    echo ""

    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        exit 1
    fi
fi
```

### 4. VS Code/Cursorタスクへの統合

`.vscode/tasks.json` に追加：

```json
{
  "version": "2.0.0",
  "tasks": [
    {
      "label": "Cursor Guardian: Check",
      "type": "shell",
      "command": "python3 scripts/cursor-guardian.py check",
      "problemMatcher": [],
      "presentation": {
        "reveal": "always",
        "panel": "new"
      }
    },
    {
      "label": "Cursor Guardian: Monitor",
      "type": "shell",
      "command": "python3 scripts/cursor-guardian.py monitor",
      "problemMatcher": [],
      "presentation": {
        "reveal": "always",
        "panel": "dedicated"
      },
      "isBackground": true
    },
    {
      "label": "Cursor Guardian: Optimize",
      "type": "shell",
      "command": "python3 scripts/cursor-guardian.py optimize",
      "problemMatcher": [],
      "presentation": {
        "reveal": "always",
        "panel": "new"
      }
    }
  ]
}
```

### 5. CI/CDパイプラインへの統合

#### GitHub Actions

```yaml
# .github/workflows/resource-check.yml

name: Resource Check

on:
  pull_request:
    branches: [ main, develop ]
  push:
    branches: [ main ]

jobs:
  check-resources:
    runs-on: ubuntu-latest

    steps:
      - uses: actions/checkout@v3

      - name: Set up Python
        uses: actions/setup-python@v4
        with:
          python-version: '3.11'

      - name: Install dependencies
        run: |
          pip install psutil rich click

      - name: Run resource check
        run: |
          python3 scripts/cursor-guardian.py check
        continue-on-error: true

      - name: Display optimization recommendations
        if: failure()
        run: |
          python3 scripts/cursor-guardian.py optimize
```

#### GitLab CI

```yaml
# .gitlab-ci.yml

resource-check:
  stage: test
  script:
    - pip install psutil rich click
    - python3 scripts/cursor-guardian.py check
  allow_failure: true
  only:
    - merge_requests
    - main
```

### 6. Docker起動時のヘルスチェック

```dockerfile
# Dockerfile

FROM python:3.11-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# ヘルスチェックを追加
HEALTHCHECK --interval=5m --timeout=10s --start-period=30s --retries=3 \
  CMD python3 scripts/cursor-guardian.py check || exit 1

CMD ["python3", "src/main.py"]
```

### 7. Slack通知連携

```python
# scripts/cursor-guardian-notify.py

#!/usr/bin/env python3
import os
import sys
import requests
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.resource_monitor import ResourceMonitor, WarningSystem

def send_slack_notification(message: str):
    """Slack通知を送信"""
    webhook_url = os.getenv("SLACK_WEBHOOK_URL")
    if not webhook_url:
        return

    requests.post(webhook_url, json={"text": message})

def main():
    monitor = ResourceMonitor()
    warning_system = WarningSystem()

    status = monitor.get_system_status()
    processes = monitor.get_project_processes()
    safety = warning_system.check_safety(status, processes)

    if not safety.is_safe:
        message = f"""
⚠️ *Cursor Guardian Alert*

システムが高負荷です:
• CPU: {status.cpu_percent:.1f}%
• Memory: {status.memory_percent:.1f}%
• Processes: {len(processes)}

クリティカルな問題:
{chr(10).join(f'• {issue}' for issue in safety.critical_issues)}
"""
        send_slack_notification(message)
        sys.exit(1)

    sys.exit(0)

if __name__ == "__main__":
    main()
```

```bash
# 定期実行（cron）
*/30 * * * * cd /path/to/project && python3 scripts/cursor-guardian-notify.py
```

### 8. Prometheus/Grafana監視

```python
# scripts/cursor-guardian-metrics.py

#!/usr/bin/env python3
"""
Prometheus形式のメトリクスをエクスポート
"""

from prometheus_client import start_http_server, Gauge
import time
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent.parent))

from src.resource_monitor import ResourceMonitor, CrashRiskEvaluator, LoadAnalyzer

# メトリクス定義
cpu_gauge = Gauge('cursor_guardian_cpu_percent', 'CPU usage percentage')
memory_gauge = Gauge('cursor_guardian_memory_percent', 'Memory usage percentage')
risk_score_gauge = Gauge('cursor_guardian_risk_score', 'Crash risk score')
process_count_gauge = Gauge('cursor_guardian_process_count', 'Number of project processes')

def main():
    monitor = ResourceMonitor()
    analyzer = LoadAnalyzer()
    evaluator = CrashRiskEvaluator()

    # メトリクスサーバー起動（ポート8010）
    start_http_server(8010)

    print("Metrics server started on :8010")

    while True:
        status = monitor.get_system_status()
        processes = monitor.get_project_processes()
        analysis = analyzer.analyze(status, processes)
        risk = evaluator.evaluate(status, analysis)

        # メトリクス更新
        cpu_gauge.set(status.cpu_percent)
        memory_gauge.set(status.memory_percent)
        risk_score_gauge.set(risk.risk_score)
        process_count_gauge.set(len(processes))

        time.sleep(30)  # 30秒ごとに更新

if __name__ == "__main__":
    main()
```

## ベストプラクティス

### 1. 起動前チェックの自動化

すべてのプロジェクト起動スクリプトにチェックを組み込みます。

### 2. 定期監視の設定

cron/launchdで定期的にチェックし、問題を早期発見します。

### 3. アラート閾値のカスタマイズ

プロジェクトの特性に応じて閾値を調整します。

### 4. 履歴データの収集

メトリクスを記録し、傾向分析に活用します。

### 5. チーム共有

CI/CDに統合し、チーム全体でリソース状況を共有します。

## トラブルシューティング

### エラー: "ModuleNotFoundError: No module named 'psutil'"

```bash
pip install psutil rich click
```

### エラー: "Permission denied"

```bash
chmod +x scripts/cursor-guardian.py
chmod +x scripts/cursor-guardian
```

### 誤検知が多い場合

`src/resource_monitor/warnings.py` の閾値を調整：

```python
THRESHOLDS = {
    'cpu_percent': 90.0,      # 80.0 → 90.0 に緩和
    'memory_percent': 90.0,   # 85.0 → 90.0 に緩和
    'process_count': 80,      # 50 → 80 に緩和
}
```

---

**最終更新**: 2025年10月29日
