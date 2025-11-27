# 運用マニュアル - Claude Code & Codex MCP協議システム

## 📋 目次

1. [システム概要](#システム概要)
2. [デプロイメント手順](#デプロイメント手順)
3. [日常運用](#日常運用)
4. [監視とアラート](#監視とアラート)
5. [トラブルシューティング](#トラブルシューティング)
6. [バックアップとリストア](#バックアップとリストア)
7. [セキュリティ運用](#セキュリティ運用)
8. [パフォーマンスチューニング](#パフォーマンスチューニング)
9. [災害復旧](#災害復旧)
10. [ランブック](#ランブック)

---

## システム概要

### アーキテクチャ

```
[ロードバランサー (Nginx)]
         ↓
[APIサーバー群 (3インスタンス)]
         ↓
[Redis Cache] [PostgreSQL DB]
         ↓
[監視システム (Prometheus/Grafana)]
```

### コンポーネント一覧

| コンポーネント | ポート | 用途 |
|-------------|-------|------|
| Nginx | 80/443 | ロードバランサー |
| API Server 1-3 | 8001-8003 | 協議処理 |
| Dashboard | 5000 | 管理UI |
| PostgreSQL | 5432 | データベース |
| Redis | 6379 | キャッシュ |
| Prometheus | 9090 | メトリクス収集 |
| Grafana | 3000 | 監視ダッシュボード |
| Elasticsearch | 9200 | ログ収集 |
| Kibana | 5601 | ログ可視化 |

---

## デプロイメント手順

### 初回デプロイ

```bash
# 1. 環境変数設定
cp .env.production.example .env.production
# .env.productionを編集

# 2. デプロイ実行
chmod +x scripts/deploy-production.sh
./scripts/deploy-production.sh

# 3. 確認
docker-compose -f docker-compose.production.yml ps
```

### アップデート手順

```bash
# 1. バックアップ
./scripts/backup-all.sh

# 2. 新バージョンプル
git pull origin main

# 3. ローリングアップデート
docker-compose -f docker-compose.production.yml up -d --no-deps --build api-1
# 確認後、api-2, api-3も同様に

# 4. 検証
curl https://localhost/api/health
```

---

## 日常運用

### システム起動/停止

```bash
# 起動
docker-compose -f docker-compose.production.yml up -d

# 停止
docker-compose -f docker-compose.production.yml down

# 再起動
docker-compose -f docker-compose.production.yml restart

# 特定サービスのみ再起動
docker-compose -f docker-compose.production.yml restart api-1
```

### ステータス確認

```bash
# サービス状態
docker-compose -f docker-compose.production.yml ps

# ヘルスチェック
curl https://localhost/api/health

# リソース使用状況
docker stats

# ログ確認
docker-compose -f docker-compose.production.yml logs -f api-1
```

### ログ管理

```bash
# リアルタイムログ
tail -f logs/api_server.log

# エラーログ抽出
grep ERROR logs/*.log

# Kibanaでの詳細分析
# http://localhost:5601
```

---

## 監視とアラート

### Grafanaダッシュボード

アクセス: http://localhost:3000
- ユーザー: 環境変数GRAFANA_USER
- パスワード: 環境変数GRAFANA_PASSWORD

#### 主要メトリクス

| メトリクス | 閾値 | アクション |
|-----------|------|-----------|
| API応答時間 | >2秒 | スケールアウト検討 |
| エラー率 | >1% | ログ確認、原因調査 |
| CPU使用率 | >80% | リソース追加 |
| メモリ使用率 | >90% | メモリリーク確認 |
| キャッシュヒット率 | <60% | キャッシュ戦略見直し |

### アラート設定

```yaml
# monitoring/alerts.yml
groups:
  - name: consultation_alerts
    rules:
      - alert: HighErrorRate
        expr: rate(api_errors_total[5m]) > 0.01
        for: 5m
        annotations:
          summary: "高エラー率検出"

      - alert: SlowResponse
        expr: api_response_time_p95 > 2
        for: 10m
        annotations:
          summary: "応答時間遅延"
```

---

## トラブルシューティング

### 問題診断フロー

```mermaid
graph TD
    A[問題発生] --> B{サービス起動?}
    B -->|No| C[docker-compose up]
    B -->|Yes| D{ヘルスチェック?}
    D -->|Fail| E[ログ確認]
    D -->|Pass| F{高負荷?}
    F -->|Yes| G[スケールアウト]
    F -->|No| H[詳細調査]
```

### よくある問題と対処

#### 1. APIサーバーが応答しない

```bash
# プロセス確認
docker ps | grep api

# 再起動
docker-compose -f docker-compose.production.yml restart api-1

# ログ確認
docker logs consultation-api-1 --tail 100
```

#### 2. データベース接続エラー

```bash
# PostgreSQL状態確認
docker exec -it consultation-postgres psql -U $DB_USER -c "SELECT 1"

# 接続数確認
docker exec -it consultation-postgres psql -U $DB_USER -c "SELECT count(*) FROM pg_stat_activity"

# 接続リセット
docker-compose -f docker-compose.production.yml restart postgres
```

#### 3. キャッシュ関連の問題

```bash
# Redisステータス
docker exec -it consultation-redis redis-cli INFO

# キャッシュクリア
docker exec -it consultation-redis redis-cli FLUSHALL

# メモリ使用状況
docker exec -it consultation-redis redis-cli INFO memory
```

#### 4. 高メモリ使用

```bash
# メモリ使用Top10プロセス
ps aux | sort -nrk 4 | head -10

# Dockerコンテナメモリ制限確認
docker stats --no-stream

# メモリリーク調査
python -m memory_profiler src/consultation_api_server.py
```

---

## バックアップとリストア

### 自動バックアップ

毎日午前2時に自動実行（cron設定済み）

### 手動バックアップ

```bash
# 全体バックアップ
./backup-scripts/backup-all.sh

# データベースのみ
./backup-scripts/backup-postgres.sh

# Redisのみ
./backup-scripts/backup-redis.sh
```

### リストア手順

```bash
# 1. サービス停止
docker-compose -f docker-compose.production.yml stop

# 2. データベースリストア
docker exec -i consultation-postgres psql -U $DB_USER consultation < backup/consultation_20250923.sql

# 3. Redisリストア
docker exec -i consultation-redis redis-cli --rdb backup/dump_20250923.rdb

# 4. サービス再開
docker-compose -f docker-compose.production.yml start
```

---

## セキュリティ運用

### 定期セキュリティチェック

```bash
# セキュリティスキャン実行
./scripts/security-scan.sh

# 結果確認
cat security-report.md
```

### SSL証明書更新

```bash
# Let's Encrypt更新（90日ごと）
certbot renew

# 証明書配置
cp /etc/letsencrypt/live/yourdomain/fullchain.pem nginx/ssl/cert.pem
cp /etc/letsencrypt/live/yourdomain/privkey.pem nginx/ssl/key.pem

# Nginx再起動
docker-compose -f docker-compose.production.yml restart nginx
```

### アクセス制御

```bash
# IPホワイトリスト更新
vim nginx/nginx.conf
# allow/denyディレクティブ編集

# 設定反映
docker-compose -f docker-compose.production.yml restart nginx
```

---

## パフォーマンスチューニング

### データベース最適化

```sql
-- スロークエリ確認
SELECT * FROM pg_stat_statements
ORDER BY total_time DESC LIMIT 10;

-- インデックス追加
CREATE INDEX idx_consultation_history_created
ON consultation_history(created_at);

-- VACUUM実行
VACUUM ANALYZE;
```

### キャッシュチューニング

```bash
# キャッシュ統計
docker exec -it consultation-redis redis-cli INFO stats

# メモリ設定調整
docker exec -it consultation-redis redis-cli CONFIG SET maxmemory 4gb
```

### APIサーバー最適化

```python
# gunicorn設定調整（src/wsgi.py）
workers = multiprocessing.cpu_count() * 2 + 1
worker_connections = 1000
keepalive = 5
```

---

## 災害復旧

### RTO/RPO目標

- RTO (Recovery Time Objective): 4時間
- RPO (Recovery Point Objective): 1日

### 災害復旧手順

1. **インシデント確認**
   ```bash
   # システム全体の状態確認
   ./scripts/health-check-all.sh
   ```

2. **バックアップからの復旧**
   ```bash
   # 最新バックアップ確認
   ls -lt backup/ | head -5

   # 完全復旧スクリプト
   ./scripts/disaster-recovery.sh
   ```

3. **データ整合性確認**
   ```sql
   -- 最新レコード確認
   SELECT MAX(created_at) FROM consultation_history;

   -- レコード数確認
   SELECT COUNT(*) FROM consultation_history;
   ```

4. **サービス再開**
   ```bash
   # 段階的再開
   docker-compose -f docker-compose.production.yml up -d postgres redis
   docker-compose -f docker-compose.production.yml up -d api-1
   # 確認後、他サービスも起動
   ```

---

## ランブック

### 📘 Runbook: 高負荷対応

**トリガー**: CPU使用率 >80% または 応答時間 >2秒

1. **現状確認** (5分)
   ```bash
   docker stats --no-stream
   curl -w "%{time_total}" https://localhost/api/health
   ```

2. **スケールアウト** (10分)
   ```bash
   # APIサーバー追加起動
   docker-compose -f docker-compose.production.yml up -d --scale api=5
   ```

3. **ロードバランサー更新** (5分)
   ```bash
   # nginx.conf編集してアップストリーム追加
   docker-compose -f docker-compose.production.yml restart nginx
   ```

4. **確認** (5分)
   ```bash
   # 負荷分散確認
   for i in {1..10}; do curl -s https://localhost/api/health | jq .instance; done
   ```

### 📗 Runbook: データベース障害

**トリガー**: PostgreSQL接続エラー

1. **状態確認** (2分)
   ```bash
   docker exec -it consultation-postgres pg_isready
   docker logs consultation-postgres --tail 50
   ```

2. **接続リセット** (3分)
   ```bash
   # 全接続強制切断
   docker exec -it consultation-postgres psql -U $DB_USER -c "SELECT pg_terminate_backend(pid) FROM pg_stat_activity WHERE pid <> pg_backend_pid()"
   ```

3. **フェイルオーバー** (10分)
   ```bash
   # レプリカへの切り替え（設定されている場合）
   ./scripts/db-failover.sh
   ```

4. **復旧確認** (5分)
   ```bash
   # アプリケーション接続テスト
   curl https://localhost/api/health
   ```

### 📕 Runbook: セキュリティインシデント

**トリガー**: 不正アクセス検知、異常なトラフィック

1. **隔離** (即座)
   ```bash
   # 該当IPブロック
   docker exec -it consultation-nginx nginx -s reload
   ```

2. **証拠保全** (10分)
   ```bash
   # ログ保存
   tar czf incident_$(date +%Y%m%d_%H%M%S).tar.gz logs/
   ```

3. **分析** (30分)
   ```bash
   # アクセスログ分析
   grep -E "suspicious_pattern" logs/access.log

   # Kibanaで詳細調査
   # http://localhost:5601
   ```

4. **対策実施** (時間変動)
   ```bash
   # セキュリティパッチ適用
   ./scripts/apply-security-patch.sh

   # WAFルール更新
   ./scripts/update-waf-rules.sh
   ```

---

## 📞 緊急連絡先

| 役割 | 担当 | 連絡先 |
|-----|------|-------|
| システム管理者 | - | - |
| セキュリティ担当 | - | - |
| データベース管理者 | - | - |
| オンコール | - | - |

## 🔄 更新履歴

| 日付 | バージョン | 変更内容 |
|-----|-----------|---------|
| 2025-09-23 | 1.0 | 初版作成 |

---

## 📚 参考資料

- [システムアーキテクチャ図](./docs/architecture.md)
- [API仕様書](./docs/api-spec.md)
- [セキュリティポリシー](./docs/security-policy.md)
- [SLA定義書](./docs/sla.md)

---

**最終更新**: 2025年9月23日
**次回レビュー**: 2025年10月23日