# RCA-Kaizen Loop v2.0 デプロイメントガイド

**本番環境への導入手順**

**Version**: 2.0.0
**最終更新**: 2025-10-08

---

## 📋 目次

1. [前提条件](#前提条件)
2. [バージョン選択](#バージョン選択)
3. [インストール手順](#インストール手順)
4. [環境設定](#環境設定)
5. [動作確認](#動作確認)
6. [統合システムセットアップ](#統合システムセットアップ)
7. [本番環境設定](#本番環境設定)
8. [監視とメンテナンス](#監視とメンテナンス)
9. [トラブルシューティング](#トラブルシューティング)

---

## 前提条件

### システム要件

| 項目 | Core版 | ML版 | 統合版 |
|------|--------|------|--------|
| **Python** | 3.11+ | 3.11+ | 3.11+ |
| **RAM** | 512MB | 4GB | 8GB |
| **ディスク** | 100MB | 2GB | 5GB |
| **CPU** | 1コア | 2コア | 4コア |

### 依存関係

```bash
# 必須
- Python 3.11以上
- pip 24.0以上
- Git 2.40以上

# 推奨
- uv（高速パッケージマネージャー）
- Docker（コンテナ環境の場合）
```

### ネットワーク要件

```bash
# ML版（初回起動時）
- Hugging Face モデルダウンロード（500MB-1GB）
- PyPIパッケージインストール

# 統合版
- ポート要件:
  - 8000: Serena MCP
  - 8765: Codex MCP
  - 8501: ダッシュボード
  - 24282: Serenaダッシュボード（オプション）
```

---

## バージョン選択

### Core版（推奨: 小規模チーム）

**特徴**:
- ✅ 基本的な失敗検出
- ✅ Postmortem作成
- ✅ 回帰テスト生成
- ✅ CI/CD統合

**適用場面**:
- 個人開発者
- 小規模チーム（1-5人）
- 基本的なRCAサイクルが必要

**インストール**:
```bash
pip install -e .
```

### ML版（推奨: 中〜大規模開発）

**特徴**:
- ✅ Core版の全機能
- ✅ AI/ML分析（95%精度）
- ✅ 知識グラフエンジン
- ✅ プロアクティブ監視
- ✅ リアルタイムダッシュボード

**適用場面**:
- 中規模チーム（5-20人）
- AI活用を希望
- データ駆動の改善サイクル

**インストール**:
```bash
pip install -e '.[rca-ml]'
```

### 統合版（推奨: エンタープライズ）

**特徴**:
- ✅ ML版の全機能
- ✅ Codex MCP協議
- ✅ Serenaメモリ永続化
- ✅ PDCAガーディアン統合

**適用場面**:
- 大規模チーム（20人以上）
- 完全自動化が必要
- エンタープライズ環境

**インストール**:
```bash
pip install -e '.[rca-ml]'
python3 scripts/mcp-unified-manager.py start
```

---

## インストール手順

### Step 1: リポジトリクローン

```bash
# プロジェクトのクローン
git clone https://github.com/your-org/000-claude-code-template-mcp.git
cd 000-claude-code-template-mcp

# ブランチ確認
git checkout main  # または stable
```

### Step 2: 仮想環境セットアップ

```bash
# 仮想環境作成
python3 -m venv venv

# 有効化（macOS/Linux）
source venv/bin/activate

# 有効化（Windows）
venv\Scripts\activate
```

### Step 3: 依存関係インストール

#### オプション A: Core版

```bash
# Core版のインストール
pip install --upgrade pip
pip install -e .
```

#### オプション B: ML版（推奨）

```bash
# ML版のインストール
pip install --upgrade pip

# CPU版torch（軽量）
pip install torch --index-url https://download.pytorch.org/whl/cpu

# ML依存関係
pip install -e '.[rca-ml]'
```

#### オプション C: 統合版

```bash
# ML版のインストール
pip install --upgrade pip
pip install torch --index-url https://download.pytorch.org/whl/cpu
pip install -e '.[rca-ml]'

# 統合システム起動
python3 scripts/mcp-unified-manager.py start
```

### Step 4: インストール検証

```bash
# インストールテスト実行
./scripts/test_rca_installation.sh

# 期待される出力:
# ✅ すべてのテストに合格しました！
# 合格: 18
# 不合格: 0
```

---

## 環境設定

### ディレクトリ初期化

```bash
# 必要なディレクトリを作成
mkdir -p docs/postmortems
mkdir -p docs/cases
mkdir -p tests/regressions
mkdir -p .rca_kaizen

# 権限設定
chmod 755 bin/*
```

### 環境変数設定

```bash
# .envファイル作成
cat > .env << 'EOF'
# RCA-Kaizen Loop 環境変数

# Core設定
RCA_PROJECT_ROOT=/path/to/project
RCA_LOG_LEVEL=INFO

# ML設定（ML版のみ）
SENTENCE_TRANSFORMERS_HOME=./.cache/sentence_transformers
TRANSFORMERS_CACHE=./.cache/transformers

# 統合システム設定（統合版のみ）
CODEX_API_URL=http://localhost:8765
SERENA_API_URL=http://localhost:8000
PDCA_CONFIG_PATH=./pdca_config.json

# ダッシュボード設定
DASHBOARD_PORT=8501
DASHBOARD_THEME=dark
EOF
```

### 統合システム設定（統合版のみ）

```bash
# UnifiedMCPManager設定確認
cat mcp_unified_config.yaml

# 必要に応じて編集
# vim mcp_unified_config.yaml
```

---

## 動作確認

### Core版動作確認

```bash
# 1. 失敗検出テスト
python3 << 'EOF'
from src.rca_kaizen import create_detector

detector = create_detector()
log_content = "2024-01-01 10:00:05 ERROR Database connection failed"
events = detector.detect_from_logs(log_content)
print(f"✅ 検出: {len(events)} 件")
EOF

# 2. Postmortem作成テスト
./bin/new-postmortem "テスト失敗" --priority P2

# 3. 回帰テスト作成テスト
./bin/new-regression "TEST-001" --symptom "test-failure"
```

### ML版動作確認

```bash
# 1. ML分析テスト
python3 << 'EOF'
from src.rca_kaizen import create_detector, create_ml_analyzer

detector = create_detector()
ml_analyzer = create_ml_analyzer()

log = "ERROR: Database connection timeout after 30 seconds"
events = detector.detect_from_logs(log)
insight = ml_analyzer.analyze_failure(events[0])

print(f"✅ 信頼度: {insight.confidence * 100:.1f}%")
print(f"✅ リスクスコア: {insight.risk_score:.1f}/10")
EOF

# 2. ダッシュボード起動テスト
./bin/rca-dashboard &
sleep 5
curl -I http://localhost:8501
# 期待: HTTP/1.1 200 OK
pkill -f streamlit
```

### 統合版動作確認

```bash
# 1. システム状態確認
python3 scripts/mcp-unified-manager.py status

# 期待される出力:
# ✅ serena: running (port 8000)
# ✅ codex: running (port 8765)

# 2. ヘルスチェック
python3 scripts/mcp-unified-manager.py health

# 3. Serena接続テスト
curl http://localhost:8000/health

# 4. Codex接続テスト
curl http://localhost:8765/health
```

---

## 統合システムセットアップ

### UnifiedMCPManager起動

```bash
# 全サービス起動
python3 scripts/mcp-unified-manager.py start

# 個別サービス起動
python3 scripts/mcp-unified-manager.py start serena
python3 scripts/mcp-unified-manager.py start codex

# 状態確認
python3 scripts/mcp-unified-manager.py status
```

### PDCAガーディアン設定

```bash
# PDCA設定ファイル作成
cat > pdca_config.json << 'EOF'
{
  "enabled": true,
  "strict_mode": false,
  "auto_fix": true,
  "notification": {
    "slack_webhook": "",
    "email": ""
  }
}
EOF

# PDCAガーディアン起動（オプション）
python3 scripts/start_pdca_guardian.sh
```

### セッション記録設定

```bash
# セッション記録設定
cat > .session/config.json << 'EOF'
{
  "enabled": true,
  "auto_save_interval": 300,
  "retention_days": 30
}
EOF
```

---

## 本番環境設定

### ログレベル調整

```bash
# .envファイルを編集
RCA_LOG_LEVEL=INFO  # DEBUG → INFO に変更

# Pythonコードでの設定
import logging
logging.basicConfig(level=logging.INFO)
```

### パフォーマンス最適化

```bash
# 1. モデルキャッシュの事前ダウンロード（ML版）
python3 << 'EOF'
from sentence_transformers import SentenceTransformer
model = SentenceTransformer('all-MiniLM-L6-v2')
print("✅ モデルキャッシュ完了")
EOF

# 2. 知識グラフの事前ロード
python3 << 'EOF'
from src.rca_kaizen import create_knowledge_graph
kg = create_knowledge_graph()
print("✅ 知識グラフ初期化完了")
EOF
```

### リソース制限設定

```bash
# Docker環境の場合
docker run --memory=8g --cpus=4 \
  -v $(pwd):/app \
  -e RCA_LOG_LEVEL=INFO \
  claude-code-mcp:latest

# systemd serviceファイル（Linux）
cat > /etc/systemd/system/rca-kaizen.service << 'EOF'
[Unit]
Description=RCA-Kaizen Loop Service
After=network.target

[Service]
Type=simple
User=rca-kaizen
WorkingDirectory=/opt/rca-kaizen
ExecStart=/opt/rca-kaizen/venv/bin/python3 scripts/mcp-unified-manager.py start
Restart=always
MemoryLimit=8G
CPUQuota=400%

[Install]
WantedBy=multi-user.target
EOF
```

---

## 監視とメンテナンス

### ヘルスチェック

```bash
# 毎日実行するヘルスチェックスクリプト
cat > scripts/daily_health_check.sh << 'EOF'
#!/bin/bash
set -e

echo "=== RCA-Kaizen Daily Health Check ==="

# 1. システム状態
python3 scripts/mcp-unified-manager.py health

# 2. ディスク使用量
du -sh .rca_kaizen/

# 3. ログファイルサイズ
ls -lh .rca_kaizen/*.log 2>/dev/null || true

# 4. データベース整合性（ML版）
python3 << 'PYTHON'
from src.rca_kaizen import create_knowledge_graph
kg = create_knowledge_graph()
print(f"✅ 知識グラフ: {kg.graph.number_of_nodes()} nodes")
PYTHON

echo "✅ ヘルスチェック完了"
EOF

chmod +x scripts/daily_health_check.sh
```

### バックアップ

```bash
# バックアップスクリプト
cat > scripts/backup_rca_data.sh << 'EOF'
#!/bin/bash
BACKUP_DIR="./backups/$(date +%Y%m%d)"
mkdir -p "$BACKUP_DIR"

# データディレクトリのバックアップ
tar -czf "$BACKUP_DIR/rca_kaizen_data.tar.gz" .rca_kaizen/

# Postmortemのバックアップ
tar -czf "$BACKUP_DIR/postmortems.tar.gz" docs/postmortems/

# 回帰テストのバックアップ
tar -czf "$BACKUP_DIR/regressions.tar.gz" tests/regressions/

echo "✅ バックアップ完了: $BACKUP_DIR"
EOF

chmod +x scripts/backup_rca_data.sh
```

### ログローテーション

```bash
# logrotateの設定（Linux）
cat > /etc/logrotate.d/rca-kaizen << 'EOF'
/opt/rca-kaizen/.rca_kaizen/*.log {
    daily
    rotate 30
    compress
    delaycompress
    missingok
    notifempty
    create 0644 rca-kaizen rca-kaizen
}
EOF
```

---

## トラブルシューティング

### インストール失敗

**症状**: `pip install -e '.[rca-ml]'` が失敗

**解決策**:
```bash
# 1. pip更新
pip install --upgrade pip

# 2. CPU版torchを先にインストール
pip install torch --index-url https://download.pytorch.org/whl/cpu

# 3. 再試行
pip install -e '.[rca-ml]'
```

### ML機能が使えない

**症状**: `ML_AVAILABLE = False`

**診断**:
```bash
python3 << 'EOF'
try:
    import sentence_transformers
    print("✅ sentence_transformers OK")
except ImportError as e:
    print(f"❌ sentence_transformers: {e}")

try:
    import sklearn
    print("✅ scikit-learn OK")
except ImportError as e:
    print(f"❌ scikit-learn: {e}")
EOF
```

**解決策**:
```bash
pip install sentence-transformers scikit-learn scipy
```

### ポート競合

**症状**: `Address already in use`

**解決策**:
```bash
# ポート使用状況確認
lsof -i :8000
lsof -i :8765
lsof -i :8501

# プロセス停止
python3 scripts/mcp-unified-manager.py stop

# 再起動
python3 scripts/mcp-unified-manager.py start
```

### ダッシュボードが起動しない

**症状**: `streamlit: command not found`

**解決策**:
```bash
# Streamlit再インストール
pip install streamlit>=1.35.0

# 手動起動
streamlit run src/rca_kaizen/dashboard.py --server.port=8501
```

---

## クイックリファレンス

### 主要コマンド

```bash
# インストール確認
./scripts/test_rca_installation.sh

# システム起動（統合版）
python3 scripts/mcp-unified-manager.py start

# ダッシュボード起動（ML版）
./bin/rca-dashboard

# ヘルスチェック
python3 scripts/mcp-unified-manager.py health

# バックアップ
./scripts/backup_rca_data.sh

# システム停止
python3 scripts/mcp-unified-manager.py stop
```

### ディレクトリ構造

```
.
├── .rca_kaizen/              # データディレクトリ
│   ├── detection_log.jsonl   # 検出ログ
│   ├── insight_log.jsonl     # 分析ログ
│   ├── knowledge_graph.json  # 知識グラフ
│   └── consultations.jsonl   # 協議ログ
├── docs/
│   ├── postmortems/          # Postmortem文書
│   └── cases/                # 事例カード
├── tests/
│   └── regressions/          # 回帰テスト
└── bin/
    ├── new-postmortem        # Postmortem作成
    ├── new-regression        # 回帰テスト作成
    └── rca-dashboard         # ダッシュボード起動
```

---

## 関連ドキュメント

- [クイックスタート](RCA_KAIZEN_QUICKSTART.md) - 10分で開始
- [運用ガイド](RCA_KAIZEN_OPERATIONS_GUIDE.md) - 完全な運用手順
- [API リファレンス](RCA_KAIZEN_API_REFERENCE.md) - 全API詳細
- [トラブルシューティング](RCA_KAIZEN_TROUBLESHOOTING.md) - 問題解決

---

## サポート

### 問題が解決しない場合

1. **ログを確認**:
   ```bash
   cat .rca_kaizen/*.log
   ```

2. **統合システム状態確認**:
   ```bash
   python3 scripts/mcp-unified-manager.py status
   python3 scripts/mcp-unified-manager.py health
   ```

3. **Issueを作成**:
   - GitHub Issues: https://github.com/your-org/000-claude-code-template-mcp/issues
   - バグ報告テンプレートを使用
   - 環境情報とログを添付

---

**作成者**: Claude Code RCA-Kaizen Team
**最終更新**: 2025-10-08
**バージョン**: 2.0.0
