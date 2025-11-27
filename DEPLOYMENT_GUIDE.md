# 📚 Claude Code + Codex MCP協議システム - 本番環境デプロイメントガイド

## 目次

1. [システム概要](#システム概要)
2. [前提条件](#前提条件)
3. [インフラストラクチャ準備](#インフラストラクチャ準備)
4. [Kubernetesデプロイメント](#kubernetesデプロイメント)
5. [監視システム設定](#監視システム設定)
6. [自動スケーリング設定](#自動スケーリング設定)
7. [バックアップ・災害復旧](#バックアップ災害復旧)
8. [セキュリティ設定](#セキュリティ設定)
9. [パフォーマンスチューニング](#パフォーマンスチューニング)
10. [トラブルシューティング](#トラブルシューティング)

## 🎯 システム概要

Claude Code + Codex MCP協議システムは、複雑なプログラミングタスクに対して2つのAIシステムが協議して最適解を提供するエンタープライズグレードのシステムです。

### アーキテクチャ

```
┌─────────────────────────────────────────────────────────┐
│                    Load Balancer (AWS NLB)              │
└─────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────┐
│                   Kubernetes Cluster                     │
│  ┌──────────────────────────────────────────────────┐  │
│  │              Consultation API (3-20 pods)        │  │
│  │  ┌──────────┐  ┌──────────┐  ┌──────────┐     │  │
│  │  │   API    │  │Dashboard │  │  Codex   │     │  │
│  │  │Container │  │Container │  │ Sidecar  │     │  │
│  │  └──────────┘  └──────────┘  └──────────┘     │  │
│  └──────────────────────────────────────────────────┘  │
│  ┌──────────────────────────────────────────────────┐  │
│  │           Consultation Workers (2-10 pods)       │  │
│  └──────────────────────────────────────────────────┘  │
│  ┌──────────────────────────────────────────────────┐  │
│  │     PostgreSQL    │    Redis    │   Storage     │  │
│  └──────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────┘
                              │
                              ▼
┌─────────────────────────────────────────────────────────┐
│            Monitoring (Prometheus + Grafana)            │
└─────────────────────────────────────────────────────────┘
```

## 📋 前提条件

### 必要なツール

```bash
# バージョン確認
kubectl version --client  # >= 1.28
helm version             # >= 3.13
docker --version         # >= 24.0
aws --version           # >= 2.13
terraform --version     # >= 1.5 (オプション)
```

### 必要なリソース

- **Kubernetes クラスター**: 1.28+
- **ノード**: 最小3ノード (各4vCPU, 16GB RAM)
- **ストレージ**: 100GB SSD per node
- **ネットワーク**: 10Gbps推奨

### APIキー

```bash
# 必要なAPIキー
export OPENAI_API_KEY="sk-..."
export ANTHROPIC_API_KEY="sk-ant-..."
export GITHUB_TOKEN="ghp_..."
```

## 🏗️ インフラストラクチャ準備

### 1. AWSインフラ構築（Terraform）

```hcl
# terraform/main.tf
provider "aws" {
  region = "us-west-2"
}

module "eks" {
  source  = "terraform-aws-modules/eks/aws"
  version = "~> 19.0"

  cluster_name    = "consultation-cluster"
  cluster_version = "1.28"

  vpc_id     = module.vpc.vpc_id
  subnet_ids = module.vpc.private_subnets

  eks_managed_node_groups = {
    consultation = {
      min_size     = 3
      max_size     = 10
      desired_size = 5

      instance_types = ["t3.xlarge"]

      k8s_labels = {
        Environment = "production"
        Application = "consultation"
      }
    }
  }
}
```

### 2. クラスター初期化

```bash
# EKSクラスター作成
terraform apply

# kubeconfigを更新
aws eks update-kubeconfig --region us-west-2 --name consultation-cluster

# 確認
kubectl get nodes
```

## 🚀 Kubernetesデプロイメント

### 1. Dockerイメージビルド

```bash
# APIイメージ
docker build -t consultation-system:latest .
docker tag consultation-system:latest your-registry/consultation-system:latest
docker push your-registry/consultation-system:latest

# ダッシュボードイメージ
docker build -f Dockerfile.dashboard -t consultation-dashboard:latest .
docker push your-registry/consultation-dashboard:latest
```

### 2. Secretsの作成

```bash
# APIキーのSecret作成
kubectl create secret generic consultation-secrets \
  --from-literal=openai-api-key=$OPENAI_API_KEY \
  --from-literal=anthropic-api-key=$ANTHROPIC_API_KEY \
  --from-literal=database-url="postgresql://user:pass@postgres:5432/consultation" \
  -n consultation-system
```

### 3. デプロイメント実行

```bash
# 名前空間作成
kubectl apply -f k8s/namespace.yaml

# ストレージ設定
kubectl apply -f k8s/storage.yaml

# ConfigMap作成
kubectl create configmap consultation-config \
  --from-file=consultation_config.json \
  -n consultation-system

# デプロイメント
kubectl apply -f k8s/deployment.yaml
kubectl apply -f k8s/service.yaml
kubectl apply -f k8s/hpa.yaml

# 確認
kubectl get all -n consultation-system
```

## 📊 監視システム設定

### 1. Prometheus設定

```bash
# Prometheus Operator インストール
helm repo add prometheus-community https://prometheus-community.github.io/helm-charts
helm install prometheus prometheus-community/kube-prometheus-stack \
  -n monitoring --create-namespace \
  -f monitoring/prometheus-values.yaml

# ConfigMap適用
kubectl apply -f monitoring/prometheus-config.yaml
```

### 2. Grafanaダッシュボード

```bash
# Grafanaにアクセス
kubectl port-forward -n monitoring svc/prometheus-grafana 3000:80

# ダッシュボードインポート
curl -X POST http://admin:prom-operator@localhost:3000/api/dashboards/db \
  -H "Content-Type: application/json" \
  -d @monitoring/grafana-dashboard.json
```

### 3. アラート設定

```yaml
# monitoring/alertmanager.yaml
global:
  slack_api_url: 'YOUR_SLACK_WEBHOOK_URL'

route:
  group_by: ['alertname', 'cluster', 'service']
  group_wait: 10s
  group_interval: 10s
  repeat_interval: 12h
  receiver: 'team-slack'

receivers:
- name: 'team-slack'
  slack_configs:
  - channel: '#alerts'
    title: 'Consultation System Alert'
    text: '{{ range .Alerts }}{{ .Annotations.summary }}{{ end }}'
```

## ⚖️ 自動スケーリング設定

### 1. Horizontal Pod Autoscaler

```bash
# HPA適用
kubectl apply -f k8s/hpa.yaml

# 確認
kubectl get hpa -n consultation-system

# メトリクス確認
kubectl top pods -n consultation-system
```

### 2. Cluster Autoscaler

```bash
# Cluster Autoscaler デプロイ
kubectl apply -f https://github.com/kubernetes/autoscaler/releases/download/cluster-autoscaler-1.28.0/cluster-autoscaler-autodiscover.yaml

# 設定編集
kubectl -n kube-system edit deployment.apps/cluster-autoscaler

# 以下を追加:
# - --node-group-auto-discovery=asg:tag=k8s.io/cluster-autoscaler/consultation-cluster
# - --balance-similar-node-groups
# - --skip-nodes-with-system-pods=false
```

### 3. Vertical Pod Autoscaler

```bash
# VPA インストール
kubectl apply -f https://github.com/kubernetes/autoscaler/releases/download/vertical-pod-autoscaler-0.14.0/vpa.yaml

# VPA設定
cat <<EOF | kubectl apply -f -
apiVersion: autoscaling.k8s.io/v1
kind: VerticalPodAutoscaler
metadata:
  name: consultation-vpa
  namespace: consultation-system
spec:
  targetRef:
    apiVersion: "apps/v1"
    kind: Deployment
    name: consultation-api
  updatePolicy:
    updateMode: "Auto"
EOF
```

## 💾 バックアップ・災害復旧

### 1. 定期バックアップ設定

```bash
# バックアップスクリプトの権限設定
chmod +x scripts/backup-restore.sh

# S3バケット作成
aws s3 mb s3://consultation-backups

# バックアップ実行
./scripts/backup-restore.sh backup

# 定期バックアップ設定
./scripts/backup-restore.sh schedule
```

### 2. Velero によるクラスターバックアップ

```bash
# Velero インストール
velero install \
  --provider aws \
  --plugins velero/velero-plugin-for-aws:v1.8.0 \
  --bucket consultation-velero \
  --backup-location-config region=us-west-2 \
  --snapshot-location-config region=us-west-2 \
  --secret-file ./credentials-velero

# バックアップスケジュール作成
velero schedule create consultation-daily \
  --schedule="0 2 * * *" \
  --include-namespaces consultation-system
```

### 3. 災害復旧手順

```bash
# 災害発生時の復旧
./scripts/backup-restore.sh disaster-recovery

# または Velero で復旧
velero restore create --from-backup consultation-daily-20240115020000
```

## 🔒 セキュリティ設定

### 1. Network Policies

```yaml
# k8s/network-policy.yaml
apiVersion: networking.k8s.io/v1
kind: NetworkPolicy
metadata:
  name: consultation-network-policy
  namespace: consultation-system
spec:
  podSelector:
    matchLabels:
      app: consultation-api
  policyTypes:
  - Ingress
  - Egress
  ingress:
  - from:
    - podSelector:
        matchLabels:
          app: ingress-controller
    ports:
    - protocol: TCP
      port: 8001
  egress:
  - to:
    - podSelector:
        matchLabels:
          app: postgres
    - podSelector:
        matchLabels:
          app: redis
  - to:
    - namespaceSelector: {}
    ports:
    - protocol: TCP
      port: 443  # 外部API
```

### 2. Pod Security Policy

```yaml
# k8s/pod-security-policy.yaml
apiVersion: policy/v1beta1
kind: PodSecurityPolicy
metadata:
  name: consultation-psp
spec:
  privileged: false
  allowPrivilegeEscalation: false
  requiredDropCapabilities:
    - ALL
  volumes:
    - 'configMap'
    - 'emptyDir'
    - 'projected'
    - 'secret'
    - 'persistentVolumeClaim'
  runAsUser:
    rule: 'MustRunAsNonRoot'
  seLinux:
    rule: 'RunAsAny'
  fsGroup:
    rule: 'RunAsAny'
```

### 3. RBAC設定

```yaml
# k8s/rbac.yaml
apiVersion: v1
kind: ServiceAccount
metadata:
  name: consultation-sa
  namespace: consultation-system
---
apiVersion: rbac.authorization.k8s.io/v1
kind: Role
metadata:
  name: consultation-role
  namespace: consultation-system
rules:
- apiGroups: [""]
  resources: ["pods", "services", "configmaps"]
  verbs: ["get", "list", "watch"]
- apiGroups: ["apps"]
  resources: ["deployments"]
  verbs: ["get", "list"]
---
apiVersion: rbac.authorization.k8s.io/v1
kind: RoleBinding
metadata:
  name: consultation-rolebinding
  namespace: consultation-system
roleRef:
  apiGroup: rbac.authorization.k8s.io
  kind: Role
  name: consultation-role
subjects:
- kind: ServiceAccount
  name: consultation-sa
  namespace: consultation-system
```

## ⚡ パフォーマンスチューニング

### 1. リソース最適化

```yaml
# 推奨リソース設定
resources:
  requests:
    memory: "1Gi"
    cpu: "500m"
  limits:
    memory: "2Gi"
    cpu: "1500m"
```

### 2. データベース最適化

```sql
-- PostgreSQL チューニング
ALTER SYSTEM SET shared_buffers = '4GB';
ALTER SYSTEM SET effective_cache_size = '12GB';
ALTER SYSTEM SET maintenance_work_mem = '1GB';
ALTER SYSTEM SET work_mem = '32MB';
ALTER SYSTEM SET max_connections = 200;
ALTER SYSTEM SET random_page_cost = 1.1;

-- インデックス作成
CREATE INDEX idx_consultations_timestamp ON consultations(created_at);
CREATE INDEX idx_consultations_user ON consultations(user_id);
CREATE INDEX idx_consultations_complexity ON consultations(complexity_level);
```

### 3. Redis最適化

```conf
# redis.conf
maxmemory 2gb
maxmemory-policy allkeys-lru
timeout 300
tcp-keepalive 60
tcp-backlog 511
```

### 4. アプリケーション最適化

```python
# 環境変数設定
WORKERS=4  # CPUコア数
WORKER_CLASS=uvloop  # 高速イベントループ
WORKER_CONNECTIONS=1000
KEEPALIVE=5
```

## 🔧 トラブルシューティング

### よくある問題と解決策

#### 1. ポッドが起動しない

```bash
# ログ確認
kubectl logs -n consultation-system deployment/consultation-api

# イベント確認
kubectl describe pod -n consultation-system consultation-api-xxx

# リソース不足の確認
kubectl top nodes
kubectl describe node
```

#### 2. 高レイテンシ

```bash
# ネットワーク遅延チェック
kubectl exec -n consultation-system deployment/consultation-api -- ping postgres

# スロークエリ確認
kubectl exec -n consultation-system deployment/postgres -- \
  psql -U postgres -c "SELECT * FROM pg_stat_statements ORDER BY total_time DESC LIMIT 10;"
```

#### 3. メモリリーク

```bash
# メモリ使用状況確認
kubectl top pods -n consultation-system

# ヒープダンプ取得
kubectl exec -n consultation-system consultation-api-xxx -- \
  python -m memory_profiler src/consultation_api_server.py
```

### 診断コマンド集

```bash
# システム全体のヘルスチェック
./scripts/backup-restore.sh health

# メトリクス確認
curl -s http://localhost:9090/metrics | grep consultation

# API直接テスト
kubectl port-forward -n consultation-system svc/consultation-api-service 8001:80
curl http://localhost:8001/api/health

# ログ集約
kubectl logs -n consultation-system -l app=consultation-api --tail=100 -f

# デバッグポッド起動
kubectl run debug --image=busybox -it --rm --restart=Never -n consultation-system -- sh
```

## 📈 キャパシティプランニング

### 負荷見積もり

| メトリクス | 小規模 | 中規模 | 大規模 |
|-----------|--------|--------|--------|
| ユーザー数 | 100 | 1,000 | 10,000 |
| リクエスト/秒 | 10 | 100 | 1,000 |
| 協議/日 | 1,000 | 10,000 | 100,000 |
| ストレージ | 10GB | 100GB | 1TB |
| ポッド数 | 3 | 10 | 30 |
| ノード数 | 3 | 5 | 10 |

### コスト見積もり (AWS)

```bash
# 月額コスト概算
小規模: $500-800
中規模: $2,000-3,000
大規模: $8,000-12,000
```

## 🚦 デプロイメントチェックリスト

- [ ] インフラストラクチャ準備完了
- [ ] Kubernetesクラスター構築完了
- [ ] Dockerイメージビルド・プッシュ完了
- [ ] Secrets/ConfigMaps設定完了
- [ ] デプロイメント実行完了
- [ ] 監視システム設定完了
- [ ] アラート設定完了
- [ ] 自動スケーリング設定完了
- [ ] バックアップ設定完了
- [ ] セキュリティ設定完了
- [ ] ロードテスト実施完了
- [ ] 災害復旧テスト実施完了
- [ ] ドキュメント更新完了
- [ ] 運用チーム引き継ぎ完了

## 📞 サポート

### 緊急時の連絡先

- **インフラチーム**: infra-team@consultation.com
- **開発チーム**: dev-team@consultation.com
- **セキュリティチーム**: security-team@consultation.com
- **24/7サポート**: +1-xxx-xxx-xxxx

### ドキュメント

- [API仕様書](./docs/api-spec.md)
- [アーキテクチャ詳細](./docs/architecture.md)
- [運用手順書](./docs/operations.md)
- [セキュリティガイドライン](./docs/security.md)

---

© 2025 Claude Code + Codex MCP Consultation System - Production Deployment Guide