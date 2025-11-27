# OpenAI統合システム - 本番環境デプロイガイド

**作成日**: 2025-10-08
**対象**: OpenAI API統合システム v1.0
**環境**: 本番環境（Production）

---

## 📦 必須事前準備

### 1. OpenAI APIキーの取得

```bash
# OpenAI Platform (https://platform.openai.com/) でAPIキーを取得
# 新しいプロジェクトを作成し、課金設定を完了
```

### 2. 環境変数の設定

**`.env`ファイル作成**:

```bash
# プロジェクトルート/.env
OPENAI_API_KEY=sk-proj-XXXXXXXXXXXXXXXXXXXXX

# オプション: デフォルト設定
OPENAI_DEFAULT_PROJECT_ROOT=/path/to/project
OPENAI_MONTHLY_BUDGET_USD=100.0
```

**システム環境変数設定**（推奨）:

```bash
# ~/.bashrc または ~/.zshrc に追加
export OPENAI_API_KEY="sk-proj-XXXXXXXXXXXXXXXXXXXXX"
export OPENAI_MONTHLY_BUDGET_USD="100.0"
```

### 3. Python依存関係のインストール

```bash
# 本番用依存関係（最小構成）
pip install -r requirements.txt

# ダッシュボード利用時
pip install -r requirements-dashboard.txt

# または統合インストール
pip install openai>=1.3.0 streamlit>=1.29.0 plotly>=5.18.0 pandas>=2.1.0
```

---

## 🚀 デプロイ方法

### Option 1: スタンドアロン統合（Python プロジェクト内）

**1. プロジェクトに統合**:

```bash
# ファイルをコピー
cp -r src/openai_*.py your_project/src/
cp -r examples/openai_integration_example.py your_project/examples/

# 依存関係をマージ
cat requirements-dashboard.txt >> your_project/requirements.txt
```

**2. コード内で使用**:

```python
# your_project/main.py
from src.openai_integration import get_openai_integration

# 初期化
openai = get_openai_integration(
    show_cost=True,      # コスト表示有効
    show_jpy=True,       # 円表示有効
    auto_track=True      # 自動追跡有効
)

# GPT-5 Proで推論
result = openai.gpt5_pro(
    prompt="Pythonでクイックソートを実装",
    purpose="アルゴリズム生成"
)

print(result['content'])
# 自動的にコスト表示:
# ============================================================
# 💰 OpenAI API 使用コスト
# ============================================================
# 🤖 モデル: gpt-5-pro
# 📊 トークン: 1,250 (入力: 500, 出力: 750)
# 💵 コスト (USD): $0.105000
# 💴 コスト (JPY): ¥15.75
# ============================================================
```

### Option 2: Docker コンテナ化

**`Dockerfile`作成**:

```dockerfile
FROM python:3.11-slim

WORKDIR /app

# 依存関係インストール
COPY requirements.txt requirements-dashboard.txt ./
RUN pip install --no-cache-dir -r requirements.txt \
    && pip install --no-cache-dir -r requirements-dashboard.txt

# アプリケーションコピー
COPY src/ ./src/
COPY bin/ ./bin/
COPY docs/ ./docs/

# データディレクトリ
RUN mkdir -p .openai_cost/alerts

# 環境変数（必須）
ENV OPENAI_API_KEY=""
ENV OPENAI_MONTHLY_BUDGET_USD="100.0"

# ダッシュボード公開
EXPOSE 8501

# エントリーポイント
CMD ["streamlit", "run", "src/openai_cost_dashboard.py", \
     "--server.port=8501", \
     "--server.address=0.0.0.0", \
     "--server.headless=true"]
```

**ビルド & 実行**:

```bash
# イメージビルド
docker build -t openai-dashboard:latest .

# コンテナ実行
docker run -d \
  -p 8501:8501 \
  -e OPENAI_API_KEY="sk-proj-XXXXX" \
  -e OPENAI_MONTHLY_BUDGET_USD="100.0" \
  -v $(pwd)/.openai_cost:/app/.openai_cost \
  --name openai-dashboard \
  openai-dashboard:latest

# ログ確認
docker logs -f openai-dashboard

# アクセス
# http://localhost:8501
```

### Option 3: Streamlit Cloud デプロイ

**1. GitHub リポジトリ準備**:

```bash
git init
git add .
git commit -m "Add OpenAI integration system"
git push origin main
```

**2. Streamlit Cloud 設定**:

1. https://share.streamlit.io/ にアクセス
2. GitHubリポジトリを接続
3. メインファイルパス: `src/openai_cost_dashboard.py`
4. Secrets設定:
   ```toml
   OPENAI_API_KEY = "sk-proj-XXXXX"
   OPENAI_MONTHLY_BUDGET_USD = "100.0"
   ```
5. Deployボタンをクリック

**3. カスタムドメイン設定（オプション）**:

- Streamlit Cloud Settings → Domain
- `your-domain.streamlit.app` として公開

---

## ⚙️ 本番環境設定

### 1. 予算アラート設定

**デスクトップ通知有効化**:

```python
from src.openai_budget_alerts import monitor_budget

# 予算監視（自動アラート）
alert = monitor_budget(
    monthly_budget_usd=100.0,
    enable_desktop=True  # macOS通知有効
)
```

**Slackアラート統合（将来機能）**:

```python
# TODO: Phase 2実装予定
from src.openai_budget_alerts import SlackAlertChannel

alert_manager.add_channel(SlackAlertChannel(
    webhook_url="https://hooks.slack.com/services/XXX"
))
```

### 2. ダッシュボード常時起動

**systemd サービス（Linux）**:

```ini
# /etc/systemd/system/openai-dashboard.service
[Unit]
Description=OpenAI Cost Dashboard
After=network.target

[Service]
Type=simple
User=your_user
WorkingDirectory=/path/to/project
Environment="OPENAI_API_KEY=sk-proj-XXXXX"
Environment="OPENAI_MONTHLY_BUDGET_USD=100.0"
ExecStart=/usr/bin/streamlit run src/openai_cost_dashboard.py \
  --server.port=8501 \
  --server.headless=true
Restart=on-failure

[Install]
WantedBy=multi-user.target
```

```bash
# サービス有効化
sudo systemctl daemon-reload
sudo systemctl enable openai-dashboard
sudo systemctl start openai-dashboard

# 状態確認
sudo systemctl status openai-dashboard
```

**PM2（Node.js環境）**:

```bash
# PM2インストール
npm install -g pm2

# アプリ起動
pm2 start "streamlit run src/openai_cost_dashboard.py --server.port=8501" \
  --name openai-dashboard

# 自動起動設定
pm2 startup
pm2 save

# ログ確認
pm2 logs openai-dashboard
```

### 3. データベースバックアップ

**定期バックアップスクリプト**:

```bash
#!/bin/bash
# backup_openai_cost.sh

PROJECT_ROOT="/path/to/project"
BACKUP_DIR="/path/to/backups/openai_cost"
DATE=$(date +%Y%m%d_%H%M%S)

# バックアップディレクトリ作成
mkdir -p "$BACKUP_DIR"

# SQLiteデータベースバックアップ
cp "$PROJECT_ROOT/.openai_cost/usage.db" \
   "$BACKUP_DIR/usage_${DATE}.db"

# アラート履歴バックアップ
tar czf "$BACKUP_DIR/alerts_${DATE}.tar.gz" \
   "$PROJECT_ROOT/.openai_cost/alerts/"

# 30日以上古いバックアップを削除
find "$BACKUP_DIR" -name "*.db" -mtime +30 -delete
find "$BACKUP_DIR" -name "*.tar.gz" -mtime +30 -delete

echo "✅ Backup completed: $DATE"
```

**crontab設定**（毎日3時にバックアップ）:

```bash
crontab -e

# 毎日3時にバックアップ実行
0 3 * * * /path/to/backup_openai_cost.sh >> /var/log/openai_backup.log 2>&1
```

---

## 🔐 セキュリティ対策

### 1. APIキー保護

**✅ DO**:
- 環境変数で管理（`.env`, システム環境変数）
- Secrets管理ツール使用（AWS Secrets Manager, Azure Key Vault）
- `.gitignore` に `.env` を追加

**❌ DON'T**:
- コードにハードコード
- Gitリポジトリにコミット
- 公開Dockerイメージに含める

### 2. データベース保護

```bash
# データベースファイルの権限設定
chmod 600 .openai_cost/usage.db
chmod 700 .openai_cost/

# 暗号化（オプション）
# SQLite暗号化拡張（SQLCipher）の使用を検討
```

### 3. ダッシュボードアクセス制限

**Basic認証追加（Nginx）**:

```nginx
# /etc/nginx/sites-available/openai-dashboard
server {
    listen 80;
    server_name dashboard.example.com;

    location / {
        auth_basic "Restricted Access";
        auth_basic_user_file /etc/nginx/.htpasswd;

        proxy_pass http://localhost:8501;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
    }
}
```

```bash
# .htpasswd作成
sudo htpasswd -c /etc/nginx/.htpasswd admin
# パスワード入力

# Nginx再起動
sudo systemctl restart nginx
```

---

## 📊 監視・メトリクス

### 1. ログ管理

**ログローテーション設定**:

```bash
# /etc/logrotate.d/openai-cost
/path/to/project/.openai_cost/alerts/alerts.log {
    daily
    rotate 30
    compress
    delaycompress
    notifempty
    create 0600 your_user your_group
}
```

### 2. コスト監視ダッシュボード

**重要メトリクス**:
- 月間使用額（USD/JPY）
- 使用率（%）
- モデル別コスト内訳
- 時間別コスト推移
- リクエスト数トレンド

**アラート閾値**:
- 75% 使用: ⚡ INFO（注意）
- 90% 使用: ⚠️ WARNING（警告）
- 100% 超過: 🚨 CRITICAL（緊急）

### 3. Prometheus メトリクス（将来機能）

```python
# TODO: Phase 2実装予定
from src.openai_prometheus_exporter import start_exporter

# Prometheus Exporter起動（ポート9090）
start_exporter(port=9090)
```

---

## 🐛 トラブルシューティング

### エラー1: APIキー認証失敗

**症状**:
```
AuthenticationError: Incorrect API key provided
```

**解決策**:
```bash
# 環境変数確認
echo $OPENAI_API_KEY

# APIキー再設定
export OPENAI_API_KEY="sk-proj-CORRECT_KEY"

# 永続化（~/.bashrc）
echo 'export OPENAI_API_KEY="sk-proj-CORRECT_KEY"' >> ~/.bashrc
source ~/.bashrc
```

### エラー2: データベースロックエラー

**症状**:
```
sqlite3.OperationalError: database is locked
```

**解決策**:
```bash
# データベース接続数確認
lsof .openai_cost/usage.db

# プロセス終了
pkill -f openai_cost_dashboard

# WALモード有効化（推奨）
sqlite3 .openai_cost/usage.db "PRAGMA journal_mode=WAL;"
```

### エラー3: ダッシュボードが起動しない

**症状**:
```
ModuleNotFoundError: No module named 'streamlit'
```

**解決策**:
```bash
# 依存関係再インストール
pip install -r requirements-dashboard.txt

# Streamlit確認
streamlit --version

# パス確認
which streamlit
```

---

## ✅ デプロイチェックリスト

### 本番環境デプロイ前

- [ ] OpenAI APIキー取得済み
- [ ] 課金設定完了（クレジットカード登録）
- [ ] 環境変数設定（`.env` or システム環境変数）
- [ ] 依存関係インストール完了
- [ ] データベースディレクトリ作成（`.openai_cost/`）
- [ ] テスト実行成功（`python3 scripts/test_openai_cost_system.py`）
- [ ] ダッシュボード起動確認（`./bin/openai-cost-dashboard`）
- [ ] `.gitignore` に `.env` 追加済み

### セキュリティ

- [ ] APIキーをコードにハードコードしていない
- [ ] データベースファイルの権限設定（600）
- [ ] ダッシュボードアクセス制限（Basic認証/VPN）
- [ ] HTTPS有効化（本番Web公開時）

### 監視・バックアップ

- [ ] 予算アラート設定完了
- [ ] ログローテーション設定
- [ ] データベース定期バックアップ設定
- [ ] ダッシュボード常時起動設定（systemd/PM2）

### ドキュメント

- [ ] 使用方法ドキュメント確認（`docs/OPENAI_INTEGRATION_GUIDE.md`）
- [ ] API リファレンス理解
- [ ] トラブルシューティング手順確認

---

## 📞 サポート・参考資料

### 公式ドキュメント

- **OpenAI API**: https://platform.openai.com/docs/
- **料金**: https://openai.com/pricing
- **Usage Limits**: https://platform.openai.com/settings/organization/limits

### プロジェクトドキュメント

- **統合ガイド**: `docs/OPENAI_INTEGRATION_GUIDE.md`
- **ダッシュボードセットアップ**: `docs/OPENAI_DASHBOARD_SETUP.md`
- **完了レポート**: `docs/OPENAI_INTEGRATION_COMPLETION_REPORT.md`

### コミュニティ

- **OpenAI Community**: https://community.openai.com/
- **GitHub Issues**: プロジェクトリポジトリのIssue

---

## 🔄 アップグレードパス

### v1.0 → v1.1（Phase 2機能）

```bash
# 将来のアップグレード時
git pull origin main
pip install -r requirements.txt --upgrade

# マイグレーション実行
python3 scripts/migrate_v1_to_v1.1.py
```

**予定機能**:
- Slack/Discord通知統合
- Email アラート
- CSV/Excel エクスポート
- マルチプロジェクト対応

---

**デプロイステータス**: ✅ 本番環境利用可能
**最終更新**: 2025-10-08
**バージョン**: 1.0.0

🤖 Generated with [Claude Code](https://claude.com/claude-code)
