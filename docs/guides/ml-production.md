# ML Predictions Production Deployment Guide

## 📋 概要

このドキュメントは、ML予測システムを本番環境にデプロイするための完全なガイドです。

## 🎯 デプロイメント目標

- **可用性**: 99.9%のアップタイム
- **パフォーマンス**: 予測レスポンス時間<1秒
- **スケーラビリティ**: 1000リクエスト/秒対応
- **自動化**: 再学習・監視の完全自動化

## 🔧 前提条件

### システム要件

```bash
- Python 3.11+
- 2GB+ RAM（推奨: 4GB+）
- 10GB+ ディスク空き容量
- Ubuntu 20.04+ / macOS 11+
```

### 必須パッケージ

```bash
pip install -r requirements.txt

# 必要なライブラリ:
# - numpy
# - pandas
# - scikit-learn
# - statsmodels
# - fastapi
# - uvicorn
```

## 📦 Step 1: 環境セットアップ

### 1.1 プロジェクトクローン

```bash
cd /opt
git clone https://github.com/your-org/your-project.git
cd your-project
```

### 1.2 仮想環境作成

```bash
python3 -m venv venv
source venv/bin/activate
pip install -r requirements.txt
```

### 1.3 環境変数設定

```bash
# .env.production ファイル作成
cat > .env.production << 'EOF'
# ML Predictions
ML_PROJECT_ROOT=/opt/your-project
ML_LOG_LEVEL=INFO

# Monitoring
ML_MONITOR_ENABLED=true
ML_MONITOR_CHECK_INTERVAL=3600

# Alerts
SLACK_WEBHOOK_URL=https://hooks.slack.com/services/YOUR/WEBHOOK/URL
ALERT_EMAIL_SMTP_SERVER=smtp.gmail.com
ALERT_EMAIL_SMTP_PORT=587
ALERT_EMAIL_FROM=ml-alerts@your-domain.com
ALERT_EMAIL_TO=team@your-domain.com
ALERT_EMAIL_PASSWORD=your-password

# Scheduler
ML_SCHEDULER_ENABLED=true
ML_SCHEDULER_CHECK_INTERVAL=3600

# Database (optional)
DATABASE_URL=postgresql://user:pass@localhost/ml_predictions
EOF

# 環境変数読み込み
source .env.production
```

## 🚀 Step 2: 初期モデル学習

### 2.1 全予測器の初期学習

```bash
# CLIツールで初回学習
./bin/ml-predict failures --days 7 --retrain
./bin/ml-predict costs --days 14 --retrain
./bin/ml-predict risk --retrain
./bin/ml-predict anomalies --method iqr --retrain

# 学習確認
ls -lh .ml_models/
# failure_predictor.pkl
# cost_predictor.pkl
# risk_predictor.pkl
# anomaly_detector_iqr.pkl
```

### 2.2 学習結果検証

```bash
# 予測実行テスト
./bin/ml-predict all --output json > initial_predictions.json

# 結果確認
cat initial_predictions.json | jq '.failures, .costs, .risks, .anomalies'
```

## 🔄 Step 3: スケジューラーデーモン起動

### 3.1 Systemdサービス作成

```bash
# /etc/systemd/system/ml-scheduler.service
sudo tee /etc/systemd/system/ml-scheduler.service << 'EOF'
[Unit]
Description=ML Auto-Retraining Scheduler
After=network.target

[Service]
Type=simple
User=your-user
WorkingDirectory=/opt/your-project
Environment="PATH=/opt/your-project/venv/bin"
ExecStart=/opt/your-project/venv/bin/python3 scripts/ml_scheduler_daemon.py
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

# サービス有効化・起動
sudo systemctl daemon-reload
sudo systemctl enable ml-scheduler
sudo systemctl start ml-scheduler

# ステータス確認
sudo systemctl status ml-scheduler
```

### 3.2 手動スケジューラー起動（代替）

```bash
# バックグラウンド起動
nohup python3 src/unified_analytics/ml/scheduler.py \
  --project-root . \
  --check-interval 3600 \
  > logs/scheduler.log 2>&1 &

# PID確認
ps aux | grep scheduler
```

## 📊 Step 4: 監視システム起動

### 4.1 モニタリングデーモン起動

```bash
# Systemdサービス作成
sudo tee /etc/systemd/system/ml-monitor.service << 'EOF'
[Unit]
Description=ML Model Monitoring System
After=network.target

[Service]
Type=simple
User=your-user
WorkingDirectory=/opt/your-project
Environment="PATH=/opt/your-project/venv/bin"
ExecStart=/opt/your-project/venv/bin/python3 -c "from src.unified_analytics.ml.monitor import MLMonitor; monitor = MLMonitor(); monitor.run_continuously()"
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl enable ml-monitor
sudo systemctl start ml-monitor
sudo systemctl status ml-monitor
```

### 4.2 ヘルスチェック設定

```bash
# cron設定（15分ごと）
crontab -e

# 以下を追加
*/15 * * * * /opt/your-project/scripts/ml_health_check.sh >> /var/log/ml-health-check.log 2>&1
```

## 🔔 Step 5: アラート設定

### 5.1 Slack統合

```bash
# Slack Incoming Webhook作成
# 1. Slack Appを作成: https://api.slack.com/apps
# 2. Incoming Webhooksを有効化
# 3. Webhook URLを.env.productionに設定
```

### 5.2 アラートルール設定

```python
# アラートマネージャー設定（Python）
from src.unified_analytics.ml.alerts import MLAlertManager, AlertRule, AlertSeverity, AlertChannel

manager = MLAlertManager(project_root=".")

# カスタムルール追加
manager.add_rule(AlertRule(
    name="critical_error_rate",
    metric_name="error_rate",
    threshold=0.5,
    comparison=">",
    severity=AlertSeverity.CRITICAL,
    channels=[AlertChannel.SLACK, AlertChannel.EMAIL],
    cooldown_minutes=30
))
```

## 🌐 Step 6: API統合

### 6.1 FastAPI起動

```bash
# 本番環境でAPI起動
uvicorn src.unified_analytics.api.unified_api:app \
  --host 0.0.0.0 \
  --port 8000 \
  --workers 4 \
  --log-level info
```

### 6.2 Nginx リバースプロキシ設定

```nginx
# /etc/nginx/sites-available/ml-api
server {
    listen 80;
    server_name ml.your-domain.com;

    location /api/v1/predictions/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_connect_timeout 300s;
        proxy_read_timeout 300s;
    }
}
```

```bash
# Nginx有効化
sudo ln -s /etc/nginx/sites-available/ml-api /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl reload nginx
```

## 🧪 Step 7: 動作確認

### 7.1 CLI動作確認

```bash
# 全予測実行
./bin/ml-predict all --output dashboard

# 個別予測
./bin/ml-predict failures --days 7 --output json
./bin/ml-predict costs --days 14 --output json
./bin/ml-predict risk --file-count 10 --dir-count 3
./bin/ml-predict anomalies --method iqr --top 5
```

### 7.2 API動作確認

```bash
# 失敗予測
curl -X GET "http://localhost:8000/api/v1/predictions/failures?steps=7&project_root=." | jq

# コスト予測
curl -X GET "http://localhost:8000/api/v1/predictions/costs?steps=14&project_root=." | jq

# リスク評価
curl -X GET "http://localhost:8000/api/v1/predictions/risks?steps=5&project_root=.&file_count=10&dir_count=3" | jq

# 異常検知
curl -X GET "http://localhost:8000/api/v1/predictions/anomalies?method=iqr&top_n=5&project_root=." | jq
```

### 7.3 スケジューラー動作確認

```bash
# 統計確認
python3 src/unified_analytics/ml/scheduler.py --stats | jq

# 手動実行（強制）
python3 src/unified_analytics/ml/scheduler.py --once --force

# ログ確認
tail -f logs/scheduler.log
```

### 7.4 監視システム動作確認

```bash
# ヘルスチェック実行
python3 src/unified_analytics/ml/monitor.py \
  --predictor failure_predictor \
  --health-check \
  --baseline-mae 3.0 | jq

# サマリー確認
python3 src/unified_analytics/ml/monitor.py \
  --predictor cost_predictor \
  --summary | jq
```

## 📈 Step 8: パフォーマンスチューニング

### 8.1 モデルキャッシング

```python
# モデルをメモリにキャッシュ
from functools import lru_cache

@lru_cache(maxsize=10)
def load_predictor(predictor_name: str):
    # モデル読み込み
    pass
```

### 8.2 並列実行

```bash
# FastAPI workers増加
uvicorn src.unified_analytics.api.unified_api:app \
  --workers 8 \
  --worker-class uvicorn.workers.UvicornWorker
```

### 8.3 データベース最適化

```sql
-- 予測ログテーブルにインデックス作成
CREATE INDEX idx_predictions_timestamp ON predictions(timestamp DESC);
CREATE INDEX idx_predictions_predictor ON predictions(predictor_name);
```

## 🔒 Step 9: セキュリティ設定

### 9.1 API認証

```python
# FastAPI認証追加
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials

security = HTTPBearer()

def verify_token(credentials: HTTPAuthorizationCredentials = Depends(security)):
    if credentials.credentials != os.getenv("API_TOKEN"):
        raise HTTPException(status_code=401, detail="Invalid token")
    return credentials
```

### 9.2 ファイアウォール設定

```bash
# UFW設定
sudo ufw allow 80/tcp
sudo ufw allow 443/tcp
sudo ufw enable
```

## 📝 Step 10: ログ管理

### 10.1 ログローテーション

```bash
# /etc/logrotate.d/ml-predictions
/opt/your-project/logs/*.log {
    daily
    rotate 30
    compress
    delaycompress
    notifempty
    create 0644 your-user your-user
    sharedscripts
    postrotate
        systemctl reload ml-scheduler
        systemctl reload ml-monitor
    endscript
}
```

### 10.2 ログ集約（optional）

```bash
# Fluentd/Elasticsearch統合
# TODO: Implement centralized logging
```

## 🔄 Step 11: バックアップ

### 11.1 モデルバックアップ

```bash
# 日次バックアップスクリプト
cat > scripts/backup_models.sh << 'EOF'
#!/bin/bash
BACKUP_DIR=/backups/ml-models/$(date +%Y%m%d)
mkdir -p $BACKUP_DIR
cp -r .ml_models/* $BACKUP_DIR/
cp -r .ml_scheduler/* $BACKUP_DIR/
cp -r .ml_monitor/* $BACKUP_DIR/
echo "Backup completed: $BACKUP_DIR"
EOF

chmod +x scripts/backup_models.sh

# cron設定（毎日2時）
0 2 * * * /opt/your-project/scripts/backup_models.sh
```

## 🚨 トラブルシューティング

### 問題1: スケジューラーが起動しない

```bash
# ログ確認
sudo journalctl -u ml-scheduler -f

# 権限確認
ls -la /opt/your-project/.ml_scheduler/

# 手動実行テスト
python3 src/unified_analytics/ml/scheduler.py --once --force
```

### 問題2: 予測が遅い

```bash
# プロファイリング
python3 -m cProfile -o profile.out bin/ml-predict failures --days 7

# 結果分析
python3 -m pstats profile.out
```

### 問題3: メモリ不足

```bash
# メモリ使用量確認
ps aux --sort=-rss | head -20

# モデルサイズ削減
# - 学習データを削減
# - モデル圧縮（pickle → joblib.dump with compress=True）
```

## 📊 監視ダッシュボード

### Grafana統合（optional）

```yaml
# docker-compose.yml
version: '3'
services:
  grafana:
    image: grafana/grafana:latest
    ports:
      - "3000:3000"
    volumes:
      - ./monitoring/grafana:/var/lib/grafana
```

## ✅ デプロイメントチェックリスト

- [ ] 仮想環境作成・パッケージインストール
- [ ] 環境変数設定（.env.production）
- [ ] 初期モデル学習完了
- [ ] スケジューラーデーモン起動
- [ ] 監視システム起動
- [ ] アラート設定（Slack/Email）
- [ ] API起動・Nginxリバースプロキシ設定
- [ ] ヘルスチェックcron設定
- [ ] ログローテーション設定
- [ ] バックアップスクリプト設定
- [ ] 動作確認（CLI/API/スケジューラー/監視）
- [ ] パフォーマンステスト
- [ ] セキュリティ監査
- [ ] ドキュメント完成

## 📚 関連ドキュメント

- [ML Testing Guide](../tests/ML_TESTING_GUIDE.md)
- [Phase 7.1 Completion Report](../claudedocs/PHASE_7_1_ML_PREDICTIONS_COMPLETION_REPORT.md)
- [Phase 7.2 Completion Report](../claudedocs/PHASE_7_2_ML_TESTING_COMPLETION_REPORT.md)
- [API Reference](./ML_API_REFERENCE.md)

---

**作成日**: 2025年10月11日
**バージョン**: 1.0.0
**メンテナンス**: ML予測システムチーム
