# 📚 Claude Code + Codex MCP 協議システム ユーザーガイド

## 🤝 概要

Claude Code + Codex MCP協議システムは、複雑なプログラミングタスクに対して、Claude CodeとCodex MCPサーバーが協力して最適解を提供する革新的なシステムです。

### 主な特徴

- **🔍 自動複雑度分析**: タスクの複雑度を自動判定
- **🤖 デュアル処理**: Claude CodeとCodex MCPの並列協議
- **📊 信頼度評価**: 協議結果の信頼度スコア算出
- **🧠 学習システム**: 過去の結果から継続的改善
- **⚡ 高速処理**: キャッシング&並列処理で最適化
- **📈 リアルタイム監視**: Webダッシュボードで可視化

## 🚀 クイックスタート

### 1. セットアップ

```bash
# 本番環境のセットアップ
./scripts/setup-production-consultation.sh

# 環境変数の設定（.env.mcpファイル）
OPENAI_API_KEY=your_openai_key
ANTHROPIC_API_KEY=your_anthropic_key  # オプション
```

### 2. 基本的な使用方法

#### CLIコマンド

```bash
# タスクの複雑度を分析
./claude-consult analyze "マイクロサービスアーキテクチャの設計"

# 協議を実行
./claude-consult consult "バグの修正: メモリリークの問題を解決"

# ダッシュボードを起動
./claude-consult dashboard

# システムステータス確認
./claude-consult status

# 協議履歴を表示
./claude-consult history --limit 20
```

## 📖 詳細ガイド

### タスク複雑度レベル

システムは以下の5段階でタスクを評価します：

| レベル | 説明 | 協議推奨 |
|--------|------|----------|
| **TRIVIAL** (1) | 単純なタスク | ❌ 不要 |
| **SIMPLE** (2) | シンプルなタスク | ❌ 不要 |
| **MODERATE** (3) | 中程度の複雑さ | ⚠️ 推奨 |
| **COMPLEX** (4) | 複雑なタスク | ✅ 必須 |
| **CRITICAL** (5) | クリティカルなタスク | ✅ 必須＋レビュー |

### 分析モード

協議時に以下のモードを選択できます：

- **SIMPLE**: 基本的な分析
- **DETAILED**: 詳細な分析
- **MULTI_ASPECT**: 複数観点からの分析
- **STEP_BY_STEP**: 段階的な詳細分析

### コマンド詳細

#### `analyze` - タスク分析

```bash
./claude-consult analyze <task> [options]

オプション:
  -v, --verbose    詳細メトリクスを表示

例:
./claude-consult analyze "REST APIのレート制限実装" -v
```

出力例：
```
🔍 タスク分析: REST APIのレート制限実装...
============================================================

📊 複雑度レベル: MODERATE
🎯 信頼度: 65.00%

📈 メトリクス:
  循環的複雑度: 6
  不確実性指標: 1
  エラーキーワード: 0
  リスクレベル: 0.42

💡 協議推奨: ✅ はい
🔧 推奨分析モード: step_by_step

理由:
  • High complexity: 6
  • Moderate risk level: 0.42
```

#### `consult` - 協議実行

```bash
./claude-consult consult <task> [options]

オプション:
  --mode {simple,detailed,multi_aspect,step_by_step}
      分析モード（デフォルト: 自動選択）
  --profile {safe,default,powerful}
      Codexプロファイル（デフォルト: default）

例:
./claude-consult consult "データベースクエリの最適化" --mode detailed
```

#### `dashboard` - Webダッシュボード

```bash
./claude-consult dashboard
```

ブラウザで `http://localhost:8000` にアクセスすると、以下の情報を確認できます：

- リアルタイム協議状況
- パフォーマンスメトリクス
- 複雑度分布
- 協議ログ

### Pythonからの使用

```python
import asyncio
from claude_code_auto_consultation import IntegratedConsultationSystem

async def main():
    system = IntegratedConsultationSystem()

    # タスクを処理（自動協議あり）
    result, consultation = await system.process_task(
        "複雑なバグの修正",
        context={'files_count': 10, 'lines_of_code': 2000},
        auto_consult=True
    )

    if consultation:
        print(f"協議結果: {consultation.confidence:.2%} 信頼度")

asyncio.run(main())
```

## 🔧 設定ファイル

### consultation_config.json

```json
{
  "system": {
    "auto_consultation": true,
    "complexity_thresholds": {
      "risk_level": 0.4,
      "uncertainty": 2,
      "error_keywords": 2,
      "complexity": 5,
      "files": 5,
      "lines": 500
    }
  },
  "codex": {
    "profiles": {
      "safe": {"max_tokens": 2000, "temperature": 0.3},
      "default": {"max_tokens": 4000, "temperature": 0.5},
      "powerful": {"max_tokens": 8000, "temperature": 0.7}
    }
  },
  "dashboard": {
    "port": 8000,
    "host": "0.0.0.0"
  }
}
```

## 📊 パフォーマンス最適化

### キャッシング戦略

- **LRU**: 最近使用されたアイテムを優先
- **TTL**: 時間ベースの有効期限
- **ADAPTIVE**: 使用頻度と経過時間を考慮（推奨）

### 並列処理

最大5つのタスクを同時処理可能：

```python
# 複数タスクの並列実行
tasks = [
    ("タスク1の説明", {}),
    ("タスク2の説明", {}),
    ("タスク3の説明", {})
]

results = await system.execute_parallel(tasks, max_concurrent=5)
```

## 🏥 ヘルスチェック

システムの健全性を確認：

```bash
./health_check.sh
```

出力例：
```
🏥 協議システム ヘルスチェック
================================
Python モジュール: ✅ OK
ダッシュボード: ✅ 稼働中
Codex MCP: ✅ 利用可能
ディスク容量: ✅ 十分（使用率: 45%）
```

## 🐛 トラブルシューティング

### よくある問題と解決方法

#### 1. Codex MCPが見つからない

```bash
# インストール
npm install -g @openai/codex

# または、ローカルインストール
cd mcp-servers/codex
npm install
```

#### 2. APIキーエラー

```bash
# .env.mcpファイルを確認
cat .env.mcp

# 環境変数を設定
export OPENAI_API_KEY=your_key
```

#### 3. ダッシュボードに接続できない

```bash
# ポートが使用中か確認
lsof -i :8000

# 別のポートで起動
python src/consultation_dashboard.py --port 8080
```

#### 4. キャッシュのクリア

```python
from consultation_optimizer import OptimizedCache

cache = OptimizedCache()
cache.clear()
print("キャッシュをクリアしました")
```

## 📈 学習システム

システムは協議結果から学習し、継続的に改善します：

### 学習データの分析

```python
from claude_code_auto_consultation import LearningSystem

learning = LearningSystem()
analysis = learning.analyze_patterns()

print(f"協議率: {analysis['consultation_rate']:.2%}")
print(f"品質向上: {analysis['quality_improvement']:.2%}")
```

### 推奨事項の取得

```python
recommendations = learning.get_recommendations()
for rec in recommendations:
    print(f"• {rec}")
```

## 🔒 セキュリティ

### APIキーの管理

- APIキーは環境変数または`.env.mcp`ファイルで管理
- 絶対にコードにハードコードしない
- `.gitignore`に`.env*`を追加

### アクセス制御

ダッシュボードのアクセスを制限する場合：

```python
# consultation_config.json
{
  "dashboard": {
    "host": "127.0.0.1",  // ローカルのみ
    "auth": {
      "enabled": true,
      "username": "admin",
      "password_hash": "..."
    }
  }
}
```

## 📝 ベストプラクティス

1. **複雑なタスクには必ず協議を使用**
   - リスクレベル > 0.4
   - ファイル数 > 5
   - コード行数 > 500

2. **適切な分析モードを選択**
   - デバッグ: STEP_BY_STEP
   - アーキテクチャ: MULTI_ASPECT
   - 最適化: DETAILED

3. **定期的にキャッシュをクリア**
   - 月1回程度
   - 大規模な変更後

4. **学習データを活用**
   - 定期的にパターンを分析
   - 推奨事項に従う

## 🆘 サポート

### ログファイル

```bash
# ログの確認
tail -f logs/consultation.log

# エラーログのみ
grep ERROR logs/consultation.log
```

### デバッグモード

```bash
# デバッグ情報を有効化
export DEBUG=true
./claude-consult consult "タスク" --verbose
```

### コミュニティ

- Issue: https://github.com/your-org/project/issues
- Wiki: https://github.com/your-org/project/wiki

## 📋 コマンドリファレンス

| コマンド | 説明 | 例 |
|---------|------|-----|
| `analyze` | タスク複雑度分析 | `./claude-consult analyze "タスク"` |
| `consult` | 協議実行 | `./claude-consult consult "タスク" --mode detailed` |
| `dashboard` | Webダッシュボード起動 | `./claude-consult dashboard` |
| `status` | システムステータス | `./claude-consult status` |
| `history` | 協議履歴表示 | `./claude-consult history --limit 20` |
| `optimize` | 最適化レポート | `./claude-consult optimize` |

## 🎯 使用例

### 例1: バグ修正

```bash
./claude-consult consult "本番環境でメモリリークが発生。24時間でOOM。原因調査と修正" --mode step_by_step
```

### 例2: アーキテクチャ設計

```bash
./claude-consult consult "マイクロサービスアーキテクチャ設計。10万ユーザー対応" --mode multi_aspect --profile powerful
```

### 例3: コード最適化

```bash
./claude-consult consult "データベースクエリのN+1問題を解決" --mode detailed
```

---

© 2025 Claude Code + Codex MCP Consultation System