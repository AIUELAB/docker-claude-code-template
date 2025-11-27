# YouTube API Quota Dashboard - 本番環境デプロイメントガイド

**バージョン**: 1.0
**日付**: 2025-10-29
**対象**: システム管理者、DevOpsエンジニア

---

## 目次

1. [概要](#概要)
2. [前提条件](#前提条件)
3. [アーキテクチャ](#アーキテクチャ)
4. [事前準備](#事前準備)
5. [デプロイメント手順](#デプロイメント手順)
6. [SSL/TLS設定](#ssltls設定)
7. [監視とメンテナンス](#監視とメンテナンス)
8. [トラブルシューティング](#トラブルシューティング)
9. [セキュリティ考慮事項](#セキュリティ考慮事項)
10. [ロールバック手順](#ロールバック手順)

---

## 概要

このガイドは、YouTube API Quota Management Dashboard（Phase 5 Webダッシュボード）を本番環境にデプロイするための完全な手順書です。

### デプロイメント構成

```
インターネット
    ↓ HTTPS (443)
[Nginx リバースプロキシ]
    ↓ HTTP (8100)
[Uvicorn (複数ワーカー)]
    ↓
[FastAPI アプリケーション]
    ↓
[分析モジュール] + [YouTube API]
```

### 主要機能

- **リアルタイムQuota監視** - 30秒間隔のSSE更新
- **予測分析** - 使用量予測と警告システム
- **異常検出** - 自動アラート機能
- **パフォーマンス分析** - チャンネル別ROI計算
- **Basic認証** - 本番環境セキュリティ

---

## 前提条件

### ハードウェア要件

| 項目 | 最小スペック | 推奨スペック |
|------|-------------|-------------|
| CPU | 2コア | 4コア以上 |
| メモリ | 2GB | 4GB以上 |
| ストレージ | 10GB | 20GB以上 |
| ネットワーク | 10Mbps | 100Mbps以上 |

### ソフトウェア要件

| ソフトウェア | バージョン | インストールコマンド（Ubuntu/Debian） |
|-------------|-----------|-----------------------------------|
| OS | Ubuntu 22.04 LTS / Debian 12 | - |
| Python | 3.11以上 | `sudo apt install python3.11` |
| Nginx | 1.18以上 | `sudo apt install nginx` |
| Git | 2.30以上 | `sudo apt install git` |
| Certbot | 最新版 | `sudo apt install certbot python3-certbot-nginx` |

### 必要なアカウント・認証情報

1. **YouTube Data API v3 キー**
   - 取得先: [Google Cloud Console](https://console.cloud.google.com/)
   - Quota: 10,000 units/日（標準）

2. **ドメイン名**
   - 例: `dashboard.example.com`
   - DNS A/AAAA レコード設定済み

3. **SSH アクセス**
   - サーバーへのSSHキーベース認証
   - sudo権限を持つユーザー

---

## アーキテクチャ

### ディレクトリ構造（本番環境）

```
/opt/youtube-dashboard/
├── src/                          # アプリケーションコード
│   └── tech_auto_adopter/
│       ├── dashboard/           # Webダッシュボード
│       ├── quota/               # Quota追跡
│       ├── monitor/             # 監視システム
│       ├── priority/            # 優先制御
│       └── analytics/           # 分析モジュール
├── deployment/                   # デプロイメント設定
│   ├── systemd/                # Systemdサービス
│   └── nginx/                  # Nginx設定
├── venv/                        # Python仮想環境
├── logs/                        # アプリケーションログ
├── .tech_cache/                # キャッシュデータ
├── .env.production             # 環境変数（機密）
├── requirements.txt            # Python依存関係
└── pyproject.toml             # プロジェクト設定

/etc/systemd/system/
└── youtube-dashboard.service   # Systemdサービスファイル

/etc/nginx/
├── sites-available/
│   └── youtube-dashboard       # Nginx設定
└── sites-enabled/
    └── youtube-dashboard       # シンボリックリンク

/var/log/
├── nginx/
│   ├── youtube-dashboard-access.log
│   └── youtube-dashboard-error.log
└── youtube-dashboard/
    └── dashboard.log
```

### ポート使用

| サービス | ポート | プロトコル | アクセス |
|---------|--------|-----------|---------|
| Nginx | 80 | HTTP | パブリック |
| Nginx | 443 | HTTPS | パブリック |
| Uvicorn | 8100 | HTTP | ローカルのみ |

---

## 事前準備

### 1. サーバーのセットアップ

```bash
# システム更新
sudo apt update && sudo apt upgrade -y

# 必要なパッケージのインストール
sudo apt install -y python3.11 python3.11-venv python3-pip nginx git certbot python3-certbot-nginx

# ファイアウォール設定（UFW使用の場合）
sudo ufw allow 22/tcp  # SSH
sudo ufw allow 80/tcp  # HTTP
sudo ufw allow 443/tcp # HTTPS
sudo ufw enable
```

### 2. ユーザーアカウント作成

```bash
# デプロイ用ユーザー作成
sudo useradd -m -s /bin/bash deployer
sudo usermod -aG sudo deployer

# SSHキー設定
sudo mkdir -p /home/deployer/.ssh
sudo cp ~/.ssh/authorized_keys /home/deployer/.ssh/
sudo chown -R deployer:deployer /home/deployer/.ssh
sudo chmod 700 /home/deployer/.ssh
sudo chmod 600 /home/deployer/.ssh/authorized_keys
```

### 3. ドメイン名のDNS設定

```bash
# A/AAAAレコード設定例（DNSプロバイダーの管理画面で設定）
# A    dashboard.example.com   -> サーバーIPv4アドレス
# AAAA dashboard.example.com   -> サーバーIPv6アドレス（オプション）

# DNS伝播確認
dig dashboard.example.com +short
```

---

## デプロイメント手順

### オプション1: 自動デプロイメントスクリプト（推奨）

#### ステップ1: ローカルマシンで環境変数を設定

```bash
# プロジェクトディレクトリに移動
cd /path/to/youtube-dashboard

# 環境変数セットアップスクリプトを実行
./scripts/setup-production-env.sh
```

対話形式で以下を設定：
- ドメイン名
- Basic認証のユーザー名/パスワード
- サーバーポート（デフォルト: 8100）
- ワーカー数（CPUコア数推奨）
- YouTube API Key

#### ステップ2: 自動デプロイメントを実行

```bash
# デプロイメントスクリプトを実行
./scripts/deploy-to-production.sh dashboard.example.com deployer
```

スクリプトは以下を自動実行：
1. ✅ サーバー接続確認
2. ✅ 前提条件チェック
3. ✅ ディレクトリ作成
4. ✅ ソースコード転送
5. ✅ 環境変数転送
6. ✅ Python仮想環境セットアップ
7. ✅ Systemdサービス登録
8. ✅ サービス起動
9. ✅ ヘルスチェック

#### ステップ3: Nginx設定（手動）

スクリプト完了後、サーバーにSSHで接続：

```bash
ssh deployer@dashboard.example.com
```

Nginx設定を編集：

```bash
# 設定ファイルをコピー
sudo cp /opt/youtube-dashboard/deployment/nginx/youtube-dashboard.conf /etc/nginx/sites-available/

# ドメイン名を実際の値に変更
sudo nano /etc/nginx/sites-available/youtube-dashboard.conf
# 以下を編集:
#   - server_name: your-domain.com → dashboard.example.com
#   - SSL証明書パス（後で設定）

# サイトを有効化
sudo ln -s /etc/nginx/sites-available/youtube-dashboard.conf /etc/nginx/sites-enabled/

# 設定テスト
sudo nginx -t

# Nginx再起動
sudo systemctl restart nginx
```

### オプション2: 手動デプロイメント

#### ステップ1: プロジェクトディレクトリ作成

```bash
ssh deployer@dashboard.example.com

# プロジェクトディレクトリ作成
sudo mkdir -p /opt/youtube-dashboard
sudo chown deployer:deployer /opt/youtube-dashboard
cd /opt/youtube-dashboard

# ディレクトリ構造作成
mkdir -p logs .tech_cache
```

#### ステップ2: ソースコードの転送

```bash
# ローカルマシンで実行
cd /path/to/youtube-dashboard
tar czf youtube-dashboard-deploy.tar.gz \
    --exclude='venv' \
    --exclude='node_modules' \
    --exclude='.git' \
    --exclude='__pycache__' \
    src/ requirements.txt pyproject.toml deployment/

# サーバーに転送
scp youtube-dashboard-deploy.tar.gz deployer@dashboard.example.com:/opt/youtube-dashboard/

# サーバーで展開
ssh deployer@dashboard.example.com
cd /opt/youtube-dashboard
tar xzf youtube-dashboard-deploy.tar.gz
rm youtube-dashboard-deploy.tar.gz
```

#### ステップ3: Python環境セットアップ

```bash
# 仮想環境作成
python3 -m venv venv

# 仮想環境を有効化
source venv/bin/activate

# 依存関係インストール
pip install --upgrade pip setuptools wheel
pip install -r requirements.txt
```

#### ステップ4: 環境変数設定

```bash
# .env.productionをローカルから転送
# ローカルマシンで実行
scp .env.production deployer@dashboard.example.com:/opt/youtube-dashboard/

# サーバーでファイル権限設定
ssh deployer@dashboard.example.com
chmod 600 /opt/youtube-dashboard/.env.production
```

#### ステップ5: Systemdサービス登録

```bash
# サービスファイルをコピー
sudo cp /opt/youtube-dashboard/deployment/systemd/youtube-dashboard.service /etc/systemd/system/

# サービスを有効化
sudo systemctl daemon-reload
sudo systemctl enable youtube-dashboard
sudo systemctl start youtube-dashboard

# ステータス確認
sudo systemctl status youtube-dashboard
```

#### ステップ6: Nginx設定

（オプション1のステップ3と同様）

---

## SSL/TLS設定

### Let's Encrypt証明書取得

#### 方法1: Certbot自動設定（推奨）

```bash
# Certbotを実行（Nginx設定自動更新）
sudo certbot --nginx -d dashboard.example.com

# 以下の質問に答える:
# Email: admin@example.com
# Terms of Service: Agree
# Share email: No (推奨)
# Redirect HTTP to HTTPS: Yes

# 証明書の自動更新設定
sudo systemctl enable certbot.timer
sudo systemctl start certbot.timer

# タイマー確認
sudo systemctl status certbot.timer
```

#### 方法2: 手動設定

```bash
# 証明書のみ取得（Nginx設定は手動）
sudo certbot certonly --webroot -w /var/www/certbot -d dashboard.example.com

# Nginx設定ファイルを編集
sudo nano /etc/nginx/sites-available/youtube-dashboard.conf
# 以下を実際の証明書パスに変更:
#   ssl_certificate /etc/letsencrypt/live/dashboard.example.com/fullchain.pem;
#   ssl_certificate_key /etc/letsencrypt/live/dashboard.example.com/privkey.pem;

# Nginx再起動
sudo nginx -t && sudo systemctl restart nginx
```

### 証明書の更新テスト

```bash
# ドライラン（実際には更新しない）
sudo certbot renew --dry-run
```

---

## 監視とメンテナンス

### ログ監視

```bash
# アプリケーションログ
sudo tail -f /var/log/youtube-dashboard/dashboard.log

# Systemdログ
sudo journalctl -u youtube-dashboard -f

# Nginxアクセスログ
sudo tail -f /var/log/nginx/youtube-dashboard-access.log

# Nginxエラーログ
sudo tail -f /var/log/nginx/youtube-dashboard-error.log
```

### ヘルスチェック

```bash
# ローカルヘルスチェック
curl -s http://localhost:8100/health | jq

# リモートヘルスチェック（HTTPS）
curl -s https://dashboard.example.com/health | jq

# サービスステータス
sudo systemctl status youtube-dashboard nginx

# プロセス確認
ps aux | grep uvicorn
ps aux | grep nginx
```

### リソース使用状況

```bash
# CPU/メモリ使用量
top -bn1 | grep -E "youtube-dashboard|uvicorn"

# ディスク使用量
df -h /opt/youtube-dashboard
du -sh /opt/youtube-dashboard/logs
du -sh /opt/youtube-dashboard/.tech_cache

# ネットワーク統計
netstat -tuln | grep -E ":80|:443|:8100"
```

### ログローテーション

Nginxログのローテーション設定例（`/etc/logrotate.d/youtube-dashboard`）：

```nginx
/var/log/nginx/youtube-dashboard-*.log {
    daily
    missingok
    rotate 14
    compress
    delaycompress
    notifempty
    create 0640 www-data adm
    sharedscripts
    postrotate
        [ -f /var/run/nginx.pid ] && kill -USR1 `cat /var/run/nginx.pid`
    endscript
}
```

アプリケーションログのローテーション：

```nginx
/var/log/youtube-dashboard/*.log {
    daily
    missingok
    rotate 30
    compress
    delaycompress
    notifempty
    create 0640 deployer deployer
    sharedscripts
    postrotate
        systemctl reload youtube-dashboard
    endscript
}
```

---

## トラブルシューティング

### 問題1: サービスが起動しない

**症状**: `sudo systemctl status youtube-dashboard` でエラー

**確認事項**:
```bash
# ログ確認
sudo journalctl -u youtube-dashboard -n 50

# ポート使用確認
sudo lsof -i :8100

# 設定ファイル確認
cat /opt/youtube-dashboard/.env.production

# Python依存関係確認
/opt/youtube-dashboard/venv/bin/pip list
```

**対処法**:
- ポート8100が使用中: `sudo lsof -i :8100` で確認し、競合プロセスを停止
- 環境変数エラー: `.env.production`の構文を確認
- 依存関係エラー: `pip install -r requirements.txt` を再実行

### 問題2: Nginxエラー（502 Bad Gateway）

**症状**: ブラウザで502エラー

**確認事項**:
```bash
# Nginxエラーログ
sudo tail -50 /var/log/nginx/error.log

# Uvicornサービスステータス
sudo systemctl status youtube-dashboard

# ローカル接続テスト
curl http://localhost:8100/health
```

**対処法**:
- Uvicornが起動していない: `sudo systemctl start youtube-dashboard`
- ファイアウォール: `sudo ufw status` で確認
- タイムアウト: Nginx設定のタイムアウト値を増やす

### 問題3: SSL証明書エラー

**症状**: HTTPS接続エラー

**確認事項**:
```bash
# 証明書確認
sudo certbot certificates

# Nginx設定テスト
sudo nginx -t

# SSL証明書の有効期限
openssl x509 -in /etc/letsencrypt/live/dashboard.example.com/fullchain.pem -noout -dates
```

**対処法**:
- 証明書期限切れ: `sudo certbot renew --force-renewal`
- DNS設定エラー: ドメイン名のAレコード確認
- ファイル権限: `sudo chmod 644 /etc/letsencrypt/live/*/fullchain.pem`

### 問題4: Basic認証が機能しない

**症状**: ログインプロンプトが表示されない、または認証失敗

**確認事項**:
```bash
# 環境変数確認
grep -E "DASHBOARD_USERNAME|DASHBOARD_PASSWORD|ENVIRONMENT" /opt/youtube-dashboard/.env.production

# アプリケーションログ
sudo tail -50 /var/log/youtube-dashboard/dashboard.log | grep -i auth
```

**対処法**:
- ENVIRONMENT変数が`production`に設定されているか確認
- パスワードに特殊文字が含まれている場合、クォートで囲む
- アプリケーションを再起動: `sudo systemctl restart youtube-dashboard`

---

## セキュリティ考慮事項

### 必須のセキュリティ設定

1. **ファイル権限**
```bash
# 環境変数ファイル（機密情報）
chmod 600 /opt/youtube-dashboard/.env.production

# アプリケーションディレクトリ
chmod 755 /opt/youtube-dashboard
chmod -R 755 /opt/youtube-dashboard/src

# ログディレクトリ
chmod 750 /var/log/youtube-dashboard
```

2. **ファイアウォール**
```bash
# UFW設定
sudo ufw default deny incoming
sudo ufw default allow outgoing
sudo ufw allow 22/tcp  # SSH
sudo ufw allow 80/tcp  # HTTP
sudo ufw allow 443/tcp # HTTPS
sudo ufw enable
```

3. **SSH強化**
```bash
# /etc/ssh/sshd_config 編集
sudo nano /etc/ssh/sshd_config

# 以下を設定:
# PermitRootLogin no
# PasswordAuthentication no
# PubkeyAuthentication yes
# Port 2222  # デフォルトポート変更（オプション）

# SSH再起動
sudo systemctl restart sshd
```

4. **自動セキュリティ更新**
```bash
# unattended-upgradesインストール
sudo apt install unattended-upgrades

# 自動更新有効化
sudo dpkg-reconfigure -plow unattended-upgrades
```

### セキュリティベストプラクティス

- ✅ Strong passwordを使用（20文字以上、ランダム生成推奨）
- ✅ SECRET_KEYをランダム生成（`secrets.token_urlsafe(32)`）
- ✅ HTTPS/TLS 1.2以上のみ許可
- ✅ HSTS（HTTP Strict Transport Security）有効化
- ✅ CSP（Content Security Policy）設定
- ✅ レート制限設定（Nginxで実装済み）
- ✅ ログの定期確認と異常検出
- ✅ 証明書の自動更新設定
- ✅ バックアップ体制の確立

---

## ロールバック手順

### 緊急ロールバック（障害発生時）

```bash
# ステップ1: サービス停止
sudo systemctl stop youtube-dashboard

# ステップ2: 以前のバックアップを復元
cd /opt/youtube-dashboard
# バックアップディレクトリから復元（事前にバックアップを取得している場合）
sudo cp -r /opt/youtube-dashboard.backup/* /opt/youtube-dashboard/

# ステップ3: サービス再起動
sudo systemctl start youtube-dashboard

# ステップ4: ヘルスチェック
curl -s http://localhost:8100/health
```

### 計画的ロールバック（バージョン管理）

```bash
# Git管理している場合
cd /opt/youtube-dashboard
git log --oneline  # コミット履歴確認
git checkout [previous_commit_hash]  # 以前のバージョンに戻す

# 仮想環境と依存関係を再セットアップ
source venv/bin/activate
pip install -r requirements.txt

# サービス再起動
sudo systemctl restart youtube-dashboard
```

---

## 付録

### A. 環境変数リファレンス

| 変数名 | 必須 | デフォルト | 説明 |
|--------|------|-----------|------|
| `ENVIRONMENT` | ✅ | development | 環境（production/development） |
| `DASHBOARD_USERNAME` | ✅ | admin | Basic認証ユーザー名 |
| `DASHBOARD_PASSWORD` | ✅ | - | Basic認証パスワード |
| `DASHBOARD_HOST` | ✅ | 0.0.0.0 | バインドホスト |
| `DASHBOARD_PORT` | ✅ | 8100 | バインドポート |
| `DASHBOARD_WORKERS` | ✅ | 4 | Uvicornワーカー数 |
| `ALLOWED_ORIGINS` | ✅ | * | CORS許可オリジン |
| `LOG_LEVEL` | ✅ | INFO | ログレベル |
| `LOG_FILE` | ✅ | - | ログファイルパス |
| `YOUTUBE_API_KEY` | ✅ | - | YouTube Data API v3キー |
| `SECRET_KEY` | ✅ | - | セッションシークレット |
| `ENABLE_CSRF` | ❌ | true | CSRF保護有効化 |
| `CACHE_TTL` | ❌ | 30 | キャッシュTTL（秒） |
| `SSE_UPDATE_INTERVAL` | ❌ | 30 | SSE更新間隔（秒） |

### B. 有用なコマンド集

```bash
# サービス管理
sudo systemctl start youtube-dashboard    # 起動
sudo systemctl stop youtube-dashboard     # 停止
sudo systemctl restart youtube-dashboard  # 再起動
sudo systemctl status youtube-dashboard   # 状態確認
sudo systemctl enable youtube-dashboard   # 自動起動有効化
sudo systemctl disable youtube-dashboard  # 自動起動無効化

# ログ確認
sudo journalctl -u youtube-dashboard -f                # リアルタイムログ
sudo journalctl -u youtube-dashboard -n 100            # 最新100行
sudo journalctl -u youtube-dashboard --since today     # 今日のログ
sudo journalctl -u youtube-dashboard --since "2h ago"  # 2時間以内のログ

# Nginx管理
sudo nginx -t                             # 設定テスト
sudo systemctl reload nginx               # 設定再読み込み
sudo systemctl restart nginx              # 再起動

# 証明書管理
sudo certbot certificates                 # 証明書一覧
sudo certbot renew                        # 更新
sudo certbot revoke --cert-path /path/to/cert.pem  # 失効
```

### C. パフォーマンスチューニング

**Uvicorn ワーカー数の最適化**:
```bash
# CPUコア数の確認
nproc

# 推奨ワーカー数: CPUコア数 × 2 + 1
# 例: 4コア → 9ワーカー
```

**Nginxワーカープロセス**:
```nginx
# /etc/nginx/nginx.conf
worker_processes auto;  # CPUコア数に自動調整
worker_connections 1024;  # 同時接続数
```

**システムリソース制限**:
```bash
# /etc/systemd/system/youtube-dashboard.service
MemoryLimit=1G
CPUQuota=200%
LimitNOFILE=65536
```

---

## サポート

### 問い合わせ先

- **プロジェクトリポジトリ**: [GitHub Repository](https://github.com/your-org/youtube-dashboard)
- **ドキュメント**: `deployment/DEPLOYMENT_GUIDE.md`
- **Phase 5検証レポート**: `claudedocs/PHASE5_VERIFICATION_REPORT.md`

### 関連ドキュメント

- [Phase 5実装検証完了レポート](../claudedocs/PHASE5_VERIFICATION_REPORT.md)
- [Nginx設定ファイル](nginx/youtube-dashboard.conf)
- [Systemdサービスファイル](systemd/youtube-dashboard.service)
- [環境変数テンプレート](../.env.production.example)

---

**最終更新**: 2025-10-29
**バージョン**: 1.0
**作成者**: Claude Code
