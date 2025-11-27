#!/bin/bash
#
# 本番環境デプロイメントスクリプト
# Claude Code & Codex MCP協議システムの完全な本番展開
#

set -e

# カラー定義
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
CYAN='\033[0;36m'
NC='\033[0m'

# プロジェクトルート
PROJECT_ROOT="$(cd "$(dirname "$0")/.." && pwd)"
cd "$PROJECT_ROOT"

# ログ関数
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[✓]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[⚠]${NC} $1"
}

log_error() {
    echo -e "${RED}[✗]${NC} $1"
}

# ===========================================
# デプロイメント前チェック
# ===========================================

pre_deployment_checks() {
    log_info "デプロイメント前チェック開始..."

    # Docker確認
    if ! command -v docker &> /dev/null; then
        log_error "Dockerがインストールされていません"
        exit 1
    fi

    if ! command -v docker-compose &> /dev/null; then
        log_error "Docker Composeがインストールされていません"
        exit 1
    fi

    # 必要な環境変数確認
    required_vars=(
        "ANTHROPIC_API_KEY"
        "OPENAI_API_KEY"
        "DB_USER"
        "DB_PASSWORD"
        "GRAFANA_USER"
        "GRAFANA_PASSWORD"
    )

    missing_vars=()
    for var in "${required_vars[@]}"; do
        if [ -z "${!var}" ]; then
            missing_vars+=("$var")
        fi
    done

    if [ ${#missing_vars[@]} -gt 0 ]; then
        log_error "以下の環境変数が設定されていません:"
        for var in "${missing_vars[@]}"; do
            echo "  - $var"
        done
        log_warning ".env.productionファイルを確認してください"
        exit 1
    fi

    # ディスク容量確認
    available_space=$(df -BG . | awk 'NR==2 {print $4}' | sed 's/G//')
    if [ "$available_space" -lt 20 ]; then
        log_error "ディスク容量不足 (必要: 20GB以上, 利用可能: ${available_space}GB)"
        exit 1
    fi

    log_success "デプロイメント前チェック完了"
}

# ===========================================
# SSL証明書セットアップ
# ===========================================

setup_ssl_certificates() {
    log_info "SSL証明書セットアップ..."

    mkdir -p nginx/ssl

    if [ ! -f "nginx/ssl/cert.pem" ] || [ ! -f "nginx/ssl/key.pem" ]; then
        log_warning "SSL証明書が見つかりません。自己署名証明書を生成します..."

        openssl req -x509 -newkey rsa:4096 \
            -keyout nginx/ssl/key.pem \
            -out nginx/ssl/cert.pem \
            -days 365 -nodes \
            -subj "/C=JP/ST=Tokyo/L=Tokyo/O=Consultation/CN=consultation.local"

        log_success "自己署名証明書生成完了"
        log_warning "本番環境では正式な証明書を使用してください"
    else
        log_success "SSL証明書検出済み"
    fi
}

# ===========================================
# データベース初期化
# ===========================================

setup_database() {
    log_info "データベース初期化..."

    # 初期化SQLファイル作成
    cat > postgres/init.sql << 'EOF'
-- 協議システムデータベース初期化

-- 拡張機能
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";
CREATE EXTENSION IF NOT EXISTS "pg_stat_statements";

-- テーブル: 協議履歴
CREATE TABLE IF NOT EXISTS consultation_history (
    id UUID PRIMARY KEY DEFAULT uuid_generate_v4(),
    request_id VARCHAR(100) UNIQUE NOT NULL,
    query TEXT NOT NULL,
    context JSONB,
    analysis_mode VARCHAR(50),
    claude_response JSONB,
    codex_response JSONB,
    consensus TEXT,
    confidence FLOAT,
    execution_time FLOAT,
    cached BOOLEAN DEFAULT FALSE,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- テーブル: メトリクス
CREATE TABLE IF NOT EXISTS metrics (
    id SERIAL PRIMARY KEY,
    metric_name VARCHAR(100) NOT NULL,
    metric_value FLOAT NOT NULL,
    labels JSONB,
    timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- テーブル: エラーログ
CREATE TABLE IF NOT EXISTS error_logs (
    id SERIAL PRIMARY KEY,
    error_type VARCHAR(100),
    error_message TEXT,
    stack_trace TEXT,
    context JSONB,
    severity VARCHAR(20),
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);

-- インデックス
CREATE INDEX idx_consultation_history_request_id ON consultation_history(request_id);
CREATE INDEX idx_consultation_history_created_at ON consultation_history(created_at);
CREATE INDEX idx_metrics_timestamp ON metrics(timestamp);
CREATE INDEX idx_error_logs_severity ON error_logs(severity);
CREATE INDEX idx_error_logs_created_at ON error_logs(created_at);

-- ビュー: 日次統計
CREATE OR REPLACE VIEW daily_stats AS
SELECT
    DATE(created_at) as date,
    COUNT(*) as total_consultations,
    AVG(confidence)::NUMERIC(5,2) as avg_confidence,
    AVG(execution_time)::NUMERIC(5,2) as avg_execution_time,
    SUM(CASE WHEN cached THEN 1 ELSE 0 END) as cached_count
FROM consultation_history
GROUP BY DATE(created_at)
ORDER BY date DESC;

-- ビュー: エラー統計
CREATE OR REPLACE VIEW error_stats AS
SELECT
    DATE(created_at) as date,
    severity,
    COUNT(*) as error_count
FROM error_logs
GROUP BY DATE(created_at), severity
ORDER BY date DESC, severity;

GRANT ALL PRIVILEGES ON ALL TABLES IN SCHEMA public TO ${DB_USER};
GRANT ALL PRIVILEGES ON ALL SEQUENCES IN SCHEMA public TO ${DB_USER};
EOF

    log_success "データベース初期化設定完了"
}

# ===========================================
# 監視設定
# ===========================================

setup_monitoring() {
    log_info "監視システム設定..."

    # Prometheus設定
    mkdir -p monitoring
    cat > monitoring/prometheus.yml << 'EOF'
global:
  scrape_interval: 15s
  evaluation_interval: 15s

alerting:
  alertmanagers:
    - static_configs:
        - targets: []

scrape_configs:
  # APIサーバーメトリクス
  - job_name: 'consultation-api'
    static_configs:
      - targets:
        - 'api-1:8001'
        - 'api-2:8002'
        - 'api-3:8003'
    metrics_path: '/metrics'

  # Nginxメトリクス
  - job_name: 'nginx'
    static_configs:
      - targets: ['nginx:80']
    metrics_path: '/nginx-metrics'

  # Redisメトリクス
  - job_name: 'redis'
    static_configs:
      - targets: ['redis:6379']

  # PostgreSQLメトリクス
  - job_name: 'postgres'
    static_configs:
      - targets: ['postgres:5432']
EOF

    # Grafanaダッシュボード設定
    mkdir -p monitoring/grafana/dashboards
    mkdir -p monitoring/grafana/datasources

    cat > monitoring/grafana/datasources/prometheus.yml << 'EOF'
apiVersion: 1

datasources:
  - name: Prometheus
    type: prometheus
    access: proxy
    url: http://prometheus:9090
    isDefault: true
    editable: true
EOF

    log_success "監視システム設定完了"
}

# ===========================================
# バックアップスクリプト
# ===========================================

setup_backup_scripts() {
    log_info "バックアップシステム設定..."

    mkdir -p backup-scripts

    # PostgreSQLバックアップ
    cat > backup-scripts/backup-postgres.sh << 'EOF'
#!/bin/bash
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR="/backup/postgres"
BACKUP_FILE="$BACKUP_DIR/consultation_${TIMESTAMP}.sql.gz"

# バックアップ実行
pg_dump -h postgres -U ${DB_USER} consultation | gzip > $BACKUP_FILE

# 古いバックアップ削除（7日以上）
find $BACKUP_DIR -name "*.sql.gz" -mtime +7 -delete

# S3へアップロード（設定されている場合）
if [ -n "$S3_BUCKET" ]; then
    aws s3 cp $BACKUP_FILE s3://$S3_BUCKET/postgres/
fi
EOF

    # Redisバックアップ
    cat > backup-scripts/backup-redis.sh << 'EOF'
#!/bin/bash
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_DIR="/backup/redis"
BACKUP_FILE="$BACKUP_DIR/dump_${TIMESTAMP}.rdb"

# バックアップ実行
redis-cli --rdb $BACKUP_FILE

# S3へアップロード（設定されている場合）
if [ -n "$S3_BUCKET" ]; then
    aws s3 cp $BACKUP_FILE s3://$S3_BUCKET/redis/
fi
EOF

    chmod +x backup-scripts/*.sh
    log_success "バックアップシステム設定完了"
}

# ===========================================
# ヘルスチェックスクリプト
# ===========================================

create_healthcheck() {
    log_info "ヘルスチェックスクリプト作成..."

    cat > healthcheck.sh << 'EOF'
#!/bin/bash
# APIヘルスチェック

response=$(curl -s -o /dev/null -w "%{http_code}" http://localhost:${API_PORT}/health)

if [ "$response" = "200" ]; then
    exit 0
else
    exit 1
fi
EOF

    chmod +x healthcheck.sh
    log_success "ヘルスチェックスクリプト作成完了"
}

# ===========================================
# Docker Compose起動
# ===========================================

deploy_with_docker() {
    log_info "Dockerコンテナ起動中..."

    # 既存コンテナ停止
    docker-compose -f docker-compose.production.yml down 2>/dev/null || true

    # ビルド
    log_info "Dockerイメージビルド中..."
    docker-compose -f docker-compose.production.yml build

    # 起動
    log_info "サービス起動中..."
    docker-compose -f docker-compose.production.yml up -d

    # ヘルスチェック待機
    log_info "ヘルスチェック待機中..."
    sleep 30

    # 状態確認
    docker-compose -f docker-compose.production.yml ps

    log_success "Docker Compose起動完了"
}

# ===========================================
# 本番環境検証
# ===========================================

verify_deployment() {
    log_info "デプロイメント検証中..."

    # APIヘルスチェック
    if curl -s http://localhost/api/health > /dev/null 2>&1; then
        log_success "APIサーバー: 正常"
    else
        log_error "APIサーバー: 応答なし"
    fi

    # ダッシュボード確認
    if curl -s http://localhost:5000 > /dev/null 2>&1; then
        log_success "ダッシュボード: 正常"
    else
        log_warning "ダッシュボード: 応答なし"
    fi

    # Prometheus確認
    if curl -s http://localhost:9090/-/ready > /dev/null 2>&1; then
        log_success "Prometheus: 正常"
    else
        log_warning "Prometheus: 応答なし"
    fi

    # Grafana確認
    if curl -s http://localhost:3000/api/health > /dev/null 2>&1; then
        log_success "Grafana: 正常"
    else
        log_warning "Grafana: 応答なし"
    fi

    log_success "デプロイメント検証完了"
}

# ===========================================
# デプロイメント後の設定
# ===========================================

post_deployment_setup() {
    log_info "デプロイメント後設定..."

    echo ""
    echo -e "${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo -e "${GREEN}✅ デプロイメント成功！${NC}"
    echo -e "${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
    echo ""
    echo "アクセスURL:"
    echo "  • API: https://localhost/api/"
    echo "  • ダッシュボード: http://localhost:5000"
    echo "  • Grafana: http://localhost:3000 (${GRAFANA_USER}/${GRAFANA_PASSWORD})"
    echo "  • Prometheus: http://localhost:9090"
    echo "  • Kibana: http://localhost:5601"
    echo ""
    echo "管理コマンド:"
    echo "  • ステータス確認: docker-compose -f docker-compose.production.yml ps"
    echo "  • ログ確認: docker-compose -f docker-compose.production.yml logs -f [service]"
    echo "  • 停止: docker-compose -f docker-compose.production.yml down"
    echo "  • 再起動: docker-compose -f docker-compose.production.yml restart"
    echo ""
    echo -e "${CYAN}━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━${NC}"
}

# ===========================================
# メイン処理
# ===========================================

main() {
    echo ""
    echo -e "${CYAN}╔══════════════════════════════════════════════════╗${NC}"
    echo -e "${CYAN}║     Claude Code & Codex MCP 協議システム         ║${NC}"
    echo -e "${CYAN}║           本番環境デプロイメント                   ║${NC}"
    echo -e "${CYAN}╚══════════════════════════════════════════════════╝${NC}"
    echo ""

    # 環境変数読み込み
    if [ -f ".env.production" ]; then
        export $(grep -v '^#' .env.production | xargs)
    else
        log_error ".env.productionファイルが見つかりません"
        echo "cp .env.production.example .env.production"
        echo "を実行して環境変数を設定してください"
        exit 1
    fi

    # デプロイメント実行
    pre_deployment_checks
    setup_ssl_certificates
    setup_database
    setup_monitoring
    setup_backup_scripts
    create_healthcheck
    deploy_with_docker
    verify_deployment
    post_deployment_setup
}

# 実行
main "$@"