#!/bin/bash
#
# 協議システム バックアップ・リストアスクリプト
#
# このスクリプトは協議システムのバックアップとリストアを
# 自動化します。

set -e

# カラー定義
RED='\033[0;31m'
GREEN='\033[0;32m'
YELLOW='\033[1;33m'
BLUE='\033[0;34m'
NC='\033[0m'

# 設定
BACKUP_DIR="/backup/consultation-system"
S3_BUCKET="s3://consultation-backups"
NAMESPACE="consultation-system"
TIMESTAMP=$(date +%Y%m%d_%H%M%S)
BACKUP_NAME="consultation_backup_${TIMESTAMP}"

# ログ関数
log_info() {
    echo -e "${BLUE}[INFO]${NC} $1"
}

log_success() {
    echo -e "${GREEN}[SUCCESS]${NC} $1"
}

log_warning() {
    echo -e "${YELLOW}[WARNING]${NC} $1"
}

log_error() {
    echo -e "${RED}[ERROR]${NC} $1"
}

# バックアップ関数
backup_database() {
    log_info "データベースのバックアップを開始..."

    # PostgreSQLバックアップ
    kubectl exec -n ${NAMESPACE} deployment/postgres -c postgres -- \
        pg_dumpall -U postgres > ${BACKUP_DIR}/${BACKUP_NAME}_postgres.sql

    # 圧縮
    gzip ${BACKUP_DIR}/${BACKUP_NAME}_postgres.sql

    log_success "データベースバックアップ完了"
}

backup_redis() {
    log_info "Redisのバックアップを開始..."

    # Redis RDBファイルをコピー
    kubectl cp ${NAMESPACE}/redis-0:/data/dump.rdb \
        ${BACKUP_DIR}/${BACKUP_NAME}_redis.rdb

    log_success "Redisバックアップ完了"
}

backup_persistent_volumes() {
    log_info "永続ボリュームのバックアップを開始..."

    # PVCリスト取得
    pvcs=$(kubectl get pvc -n ${NAMESPACE} -o jsonpath='{.items[*].metadata.name}')

    for pvc in $pvcs; do
        log_info "  バックアップ中: $pvc"

        # 一時的なバックアップポッドを作成
        cat <<EOF | kubectl apply -f -
apiVersion: v1
kind: Pod
metadata:
  name: backup-pod-${pvc}
  namespace: ${NAMESPACE}
spec:
  containers:
  - name: backup
    image: busybox
    command: ['sh', '-c', 'tar czf /backup/${pvc}.tar.gz /data/*']
    volumeMounts:
    - name: data
      mountPath: /data
    - name: backup
      mountPath: /backup
  volumes:
  - name: data
    persistentVolumeClaim:
      claimName: ${pvc}
  - name: backup
    hostPath:
      path: ${BACKUP_DIR}
  restartPolicy: Never
EOF

        # バックアップ完了待ち
        kubectl wait --for=condition=Completed pod/backup-pod-${pvc} -n ${NAMESPACE} --timeout=300s

        # バックアップポッド削除
        kubectl delete pod backup-pod-${pvc} -n ${NAMESPACE}
    done

    log_success "永続ボリュームバックアップ完了"
}

backup_configmaps_secrets() {
    log_info "ConfigMapsとSecretsのバックアップを開始..."

    # ConfigMaps
    kubectl get configmaps -n ${NAMESPACE} -o yaml > \
        ${BACKUP_DIR}/${BACKUP_NAME}_configmaps.yaml

    # Secrets
    kubectl get secrets -n ${NAMESPACE} -o yaml > \
        ${BACKUP_DIR}/${BACKUP_NAME}_secrets.yaml

    # Secretsを暗号化
    gpg --encrypt --recipient backup@consultation.com \
        ${BACKUP_DIR}/${BACKUP_NAME}_secrets.yaml

    rm ${BACKUP_DIR}/${BACKUP_NAME}_secrets.yaml

    log_success "ConfigMaps/Secretsバックアップ完了"
}

backup_ml_models() {
    log_info "機械学習モデルのバックアップを開始..."

    # モデルファイルをコピー
    kubectl cp ${NAMESPACE}/consultation-api-0:/app/models \
        ${BACKUP_DIR}/${BACKUP_NAME}_models

    # 圧縮
    tar czf ${BACKUP_DIR}/${BACKUP_NAME}_models.tar.gz \
        -C ${BACKUP_DIR} ${BACKUP_NAME}_models

    rm -rf ${BACKUP_DIR}/${BACKUP_NAME}_models

    log_success "MLモデルバックアップ完了"
}

upload_to_s3() {
    log_info "S3へのアップロードを開始..."

    # AWS CLIでアップロード
    aws s3 cp ${BACKUP_DIR}/ ${S3_BUCKET}/${BACKUP_NAME}/ \
        --recursive \
        --storage-class GLACIER \
        --server-side-encryption AES256

    # メタデータを追加
    cat > ${BACKUP_DIR}/${BACKUP_NAME}_metadata.json <<EOF
{
    "timestamp": "${TIMESTAMP}",
    "namespace": "${NAMESPACE}",
    "cluster": "$(kubectl config current-context)",
    "version": "$(kubectl get deployment -n ${NAMESPACE} consultation-api -o jsonpath='{.spec.template.spec.containers[0].image}')",
    "size": "$(du -sh ${BACKUP_DIR} | cut -f1)"
}
EOF

    aws s3 cp ${BACKUP_DIR}/${BACKUP_NAME}_metadata.json \
        ${S3_BUCKET}/${BACKUP_NAME}/

    log_success "S3アップロード完了"
}

# リストア関数
restore_database() {
    local backup_file=$1
    log_info "データベースのリストアを開始..."

    # 解凍
    gunzip -c ${backup_file} > /tmp/restore.sql

    # リストア実行
    kubectl exec -i -n ${NAMESPACE} deployment/postgres -c postgres -- \
        psql -U postgres < /tmp/restore.sql

    rm /tmp/restore.sql

    log_success "データベースリストア完了"
}

restore_redis() {
    local backup_file=$1
    log_info "Redisのリストアを開始..."

    # RDBファイルをコピー
    kubectl cp ${backup_file} ${NAMESPACE}/redis-0:/data/dump.rdb

    # Redis再起動
    kubectl delete pod redis-0 -n ${NAMESPACE}

    log_success "Redisリストア完了"
}

restore_persistent_volumes() {
    local backup_dir=$1
    log_info "永続ボリュームのリストアを開始..."

    for backup_file in ${backup_dir}/*_pvc_*.tar.gz; do
        pvc_name=$(basename ${backup_file} .tar.gz | sed 's/.*_pvc_//')

        log_info "  リストア中: $pvc_name"

        # リストアポッドを作成
        cat <<EOF | kubectl apply -f -
apiVersion: v1
kind: Pod
metadata:
  name: restore-pod-${pvc_name}
  namespace: ${NAMESPACE}
spec:
  containers:
  - name: restore
    image: busybox
    command: ['sh', '-c', 'tar xzf /backup/$(basename ${backup_file}) -C /data/']
    volumeMounts:
    - name: data
      mountPath: /data
    - name: backup
      mountPath: /backup
  volumes:
  - name: data
    persistentVolumeClaim:
      claimName: ${pvc_name}
  - name: backup
    hostPath:
      path: $(dirname ${backup_file})
  restartPolicy: Never
EOF

        # リストア完了待ち
        kubectl wait --for=condition=Completed pod/restore-pod-${pvc_name} -n ${NAMESPACE} --timeout=300s

        # リストアポッド削除
        kubectl delete pod restore-pod-${pvc_name} -n ${NAMESPACE}
    done

    log_success "永続ボリュームリストア完了"
}

# 災害復旧関数
disaster_recovery() {
    log_info "災害復旧を開始..."

    # 最新のバックアップを取得
    latest_backup=$(aws s3 ls ${S3_BUCKET}/ | tail -1 | awk '{print $NF}')

    if [ -z "$latest_backup" ]; then
        log_error "バックアップが見つかりません"
        exit 1
    fi

    log_info "最新のバックアップ: $latest_backup"

    # S3からダウンロード
    aws s3 sync ${S3_BUCKET}/${latest_backup}/ /tmp/restore/

    # 名前空間を再作成
    kubectl delete namespace ${NAMESPACE} --ignore-not-found=true
    kubectl create namespace ${NAMESPACE}

    # ConfigMapsとSecretsをリストア
    kubectl apply -f /tmp/restore/*_configmaps.yaml

    # Secretsを復号化してリストア
    gpg --decrypt /tmp/restore/*_secrets.yaml.gpg | kubectl apply -f -

    # PVCを作成
    kubectl apply -f k8s/storage.yaml

    # デプロイメントを作成
    kubectl apply -f k8s/deployment.yaml
    kubectl apply -f k8s/service.yaml

    # ポッドが起動するまで待機
    kubectl wait --for=condition=Ready pods -l app=consultation-api -n ${NAMESPACE} --timeout=600s

    # データをリストア
    restore_database /tmp/restore/*_postgres.sql.gz
    restore_redis /tmp/restore/*_redis.rdb
    restore_persistent_volumes /tmp/restore/

    # MLモデルをリストア
    tar xzf /tmp/restore/*_models.tar.gz -C /tmp/
    kubectl cp /tmp/*_models ${NAMESPACE}/consultation-api-0:/app/models

    log_success "災害復旧完了"
}

# ヘルスチェック
health_check() {
    log_info "ヘルスチェックを実行..."

    # APIヘルスチェック
    api_health=$(kubectl exec -n ${NAMESPACE} deployment/consultation-api -- \
        curl -s http://localhost:8001/api/health | jq -r '.status')

    if [ "$api_health" == "healthy" ]; then
        log_success "API: 正常"
    else
        log_error "API: 異常"
        return 1
    fi

    # データベース接続チェック
    kubectl exec -n ${NAMESPACE} deployment/postgres -c postgres -- \
        psql -U postgres -c "SELECT 1" > /dev/null 2>&1

    if [ $? -eq 0 ]; then
        log_success "データベース: 正常"
    else
        log_error "データベース: 異常"
        return 1
    fi

    # Redis接続チェック
    kubectl exec -n ${NAMESPACE} redis-0 -- redis-cli ping > /dev/null 2>&1

    if [ $? -eq 0 ]; then
        log_success "Redis: 正常"
    else
        log_error "Redis: 異常"
        return 1
    fi

    log_success "すべてのヘルスチェック成功"
}

# メイン処理
case "$1" in
    backup)
        log_info "=== バックアップ開始 ==="
        mkdir -p ${BACKUP_DIR}
        backup_database
        backup_redis
        backup_persistent_volumes
        backup_configmaps_secrets
        backup_ml_models
        upload_to_s3
        log_success "=== バックアップ完了 ==="
        ;;

    restore)
        if [ -z "$2" ]; then
            log_error "使用法: $0 restore <backup_name>"
            exit 1
        fi
        log_info "=== リストア開始 ==="
        # S3からダウンロード
        aws s3 sync ${S3_BUCKET}/$2/ /tmp/restore/
        restore_database /tmp/restore/*_postgres.sql.gz
        restore_redis /tmp/restore/*_redis.rdb
        restore_persistent_volumes /tmp/restore/
        log_success "=== リストア完了 ==="
        ;;

    disaster-recovery)
        log_info "=== 災害復旧開始 ==="
        disaster_recovery
        health_check
        log_success "=== 災害復旧完了 ==="
        ;;

    health)
        health_check
        ;;

    schedule)
        log_info "定期バックアップをスケジュール..."
        # cronジョブとして登録
        (crontab -l 2>/dev/null; echo "0 2 * * * $0 backup") | crontab -
        log_success "毎日2:00にバックアップを実行します"
        ;;

    list)
        log_info "利用可能なバックアップ:"
        aws s3 ls ${S3_BUCKET}/ --recursive | grep metadata.json | while read line; do
            backup_name=$(echo $line | awk '{print $4}' | cut -d'/' -f1)
            echo "  - $backup_name"
        done
        ;;

    *)
        echo "使用法: $0 {backup|restore <backup_name>|disaster-recovery|health|schedule|list}"
        exit 1
        ;;
esac