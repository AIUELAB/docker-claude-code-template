# OpenAI API統合ガイド

**バージョン**: 1.0.0
**作成日**: 2025-10-08
**対象**: GPT-5 Pro、GPT-4o、Sora 2、gpt-realtime-mini

---

## 📋 目次

1. [概要](#概要)
2. [機能一覧](#機能一覧)
3. [セットアップ](#セットアップ)
4. [基本的な使い方](#基本的な使い方)
5. [コスト管理](#コスト管理)
6. [ダッシュボード](#ダッシュボード)
7. [予算アラート](#予算アラート)
8. [API リファレンス](#apiリファレンス)
9. [トラブルシューティング](#トラブルシューティング)

---

## 概要

OpenAI API統合システムは、GPT-5 Pro等のOpenAI APIをClaude Codeから利用し、**リアルタイムでコストを追跡・可視化**するシステムです。

### 主な特徴

- ✅ **GPT-5 Pro完全対応** - 最新モデルを即座に利用可能
- 💰 **リアルタイムコスト表示** - API呼び出しごとにコストを自動表示
- 📊 **Webダッシュボード** - Streamlit + Plotlyによる美しい可視化
- 🔔 **予算アラート** - 予算超過前に自動通知（デスクトップ通知対応）
- 💾 **SQLiteデータベース** - 全使用履歴を永続化
- 🌐 **USD/JPY自動換算** - 日本円での表示も可能

---

## 機能一覧

### 1. コア統合機能

| 機能 | 説明 | ファイル |
|------|------|---------|
| GPT-5 Pro統合 | 同期・非同期API呼び出し | `src/openai_integration.py` |
| コスト計算 | トークンベースの正確な料金計算 | `src/openai_cost_tracker.py` |
| 使用履歴 | SQLiteによる永続化 | `.openai_cost/usage.db` |

### 2. 可視化機能

| 機能 | 説明 |
|------|------|
| コスト推移グラフ | 時系列での累積コスト表示 |
| モデル別内訳 | 円グラフでモデルごとのコスト比較 |
| 時間別コスト | 1時間ごとのコスト棒グラフ |
| リクエスト数推移 | モデル別リクエスト数の折れ線グラフ |

### 3. アラート機能

| 機能 | 説明 |
|------|------|
| 予算監視 | リアルタイムで予算超過をチェック |
| デスクトップ通知 | macOS通知センター連携 |
| ログアラート | ファイルログへの記録 |
| アラート履歴 | JSONL形式での履歴保存 |

---

## セットアップ

### 1. OpenAI APIキーの取得

1. [OpenAI Platform](https://platform.openai.com/api-keys) にアクセス
2. 「Create new secret key」をクリック
3. APIキーをコピー（後で使用）

### 2. 環境変数の設定

```bash
# .envファイルに追加
echo "OPENAI_API_KEY=sk-proj-..." >> .env
```

または直接環境変数として設定:

```bash
export OPENAI_API_KEY="sk-proj-..."
```

### 3. 依存関係のインストール

```bash
# 基本依存関係
pip install openai

# ダッシュボード用（推奨）
pip install streamlit plotly pandas
```

### 4. 初期化

```python
from src.openai_integration import get_openai_integration

# 初期化（APIキーは環境変数から自動取得）
openai = get_openai_integration(
    show_cost=True,   # コストを表示
    show_jpy=True     # JPY換算も表示
)
```

---

## 基本的な使い方

### 例1: シンプルなGPT-5 Pro呼び出し

```python
from src.openai_integration import get_openai_integration

# 初期化
openai = get_openai_integration(show_cost=True)

# GPT-5 Pro呼び出し
result = openai.gpt5_pro(
    prompt="Pythonで簡単なHTTPサーバーを作る方法は？",
    purpose="Python学習"
)

# 応答取得
print(result['content'])

# コスト確認
print(f"コスト: ${result['usage'].total_cost_usd:.6f}")
```

**出力例**:
```
============================================================
💰 OpenAI API 使用コスト
============================================================
⏰ 時刻: 2025-10-08T10:30:45.123456
🤖 モデル: gpt-5-pro
📊 トークン: 1,250 (入力: 500, 出力: 750)
💵 コスト (USD): $0.105000
💴 コスト (JPY): ¥15.75
📝 用途: Python学習
============================================================
```

### 例2: システムプロンプトの活用

```python
# カスタムシステムプロンプト
system_prompt = """
あなたは親切なプログラミング講師です。
初心者にもわかりやすく、具体例を交えて説明してください。
"""

result = openai.gpt5_pro(
    prompt="リスト内包表記とは？",
    system_prompt=system_prompt,
    temperature=0.7,
    max_tokens=500,
    purpose="教育用"
)
```

### 例3: 非同期並列呼び出し

```python
import asyncio

async def parallel_calls():
    openai = get_openai_integration()

    # 複数プロンプトを並列実行
    prompts = [
        "Pythonの特徴を3つ",
        "Goの特徴を3つ",
        "Rustの特徴を3つ",
    ]

    tasks = [
        openai.gpt5_pro_async(prompt, purpose=f"言語比較 {i+1}")
        for i, prompt in enumerate(prompts)
    ]

    # 並列実行（高速）
    results = await asyncio.gather(*tasks)

    return results

# 実行
results = asyncio.run(parallel_calls())
```

### 例4: GPT-4oとの使い分け

```python
openai = get_openai_integration(show_cost=True)

# GPT-4o（コスト効率重視）
result_4o = openai.gpt4o(
    prompt="簡単な質問",
    purpose="日常的なタスク"
)

# GPT-5 Pro（高精度重視）
result_5 = openai.gpt5_pro(
    prompt="複雑な分析が必要な質問",
    purpose="重要なタスク"
)

# コスト比較
print(f"GPT-4o: ${result_4o['usage'].total_cost_usd:.6f}")
print(f"GPT-5 Pro: ${result_5['usage'].total_cost_usd:.6f}")
```

---

## コスト管理

### コストサマリーの表示

```python
from src.openai_integration import get_openai_integration

openai = get_openai_integration()

# 過去24時間のコストサマリー
openai.show_cost_summary(hours=24)

# 過去1週間（168時間）
openai.show_cost_summary(hours=168)

# 全期間
openai.show_cost_summary(hours=None)
```

**出力例**:
```
============================================================
📊 OpenAI API コストサマリー
============================================================
📅 期間: 2025-10-07T10:00:00 ～ 2025-10-08T10:00:00
🔢 総リクエスト数: 42
📊 総トークン数: 52,500
💵 総コスト (USD): $2.3450
💴 総コスト (JPY): ¥351.75

📈 モデル別内訳:
------------------------------------------------------------
  🤖 gpt-5-pro:
     リクエスト: 15
     トークン: 37,500
     コスト: $1.8750
           ¥281.25

  🤖 gpt-4o:
     リクエスト: 27
     トークン: 15,000
     コスト: $0.4700
           ¥70.50

============================================================
```

### 予算チェック

```python
from src.openai_integration import get_openai_integration

openai = get_openai_integration()

# 月間予算$100でチェック
openai.check_budget(monthly_budget_usd=100.0)
```

**出力例**:
```
============================================================
💰 予算状況チェック
============================================================
📊 月間予算: $100.00 (¥15,000.00)
💵 使用額: $23.4500 (¥3,517.50)
💳 残額: $76.5500 (¥11,482.50)
📈 使用率: 23.45%
🚦 状態: ✅ OK
============================================================
```

---

## ダッシュボード

### 起動方法

```bash
./bin/openai-cost-dashboard
```

ブラウザで `http://localhost:8501` にアクセス

### 機能

#### 1. 予算状況カード

- 月間予算
- 使用額（USD/JPY）
- 残額
- 使用率（プログレスバー）

#### 2. コスト推移グラフ

- X軸: 時刻
- Y軸: 累積コスト（USD）
- ホバーで詳細表示

#### 3. モデル別内訳（円グラフ）

- モデルごとのコスト比率
- クリックで詳細表示

#### 4. 時間別コスト（棒グラフ）

- 1時間ごとのコスト集計
- ピーク時間の把握

#### 5. リクエスト数推移（折れ線グラフ）

- モデル別のリクエスト数
- トレンド分析

#### 6. 使用履歴テーブル

- 時刻、モデル、トークン数、コスト
- 最新100件表示
- 用途フィルタ

#### 7. 料金表

- 全モデルの料金一覧
- OpenAI公式サイトへのリンク

### カスタマイズ

サイドバーで以下を設定可能:

- プロジェクトルート
- 表示期間（1時間〜1週間）
- 月間予算
- 自動更新（30秒）

---

## 予算アラート

### 基本的な使い方

```python
from src.openai_budget_alerts import monitor_budget

# 予算監視（デスクトップ通知有効）
alert = monitor_budget(
    monthly_budget_usd=50.0,
    enable_desktop=True
)

if alert:
    print(f"⚠️ アラート: {alert.message}")
    print(f"レベル: {alert.level}")
    print(f"使用率: {alert.usage_percentage:.1f}%")
```

### アラートレベル

| 使用率 | レベル | アイコン | 説明 |
|--------|--------|---------|------|
| 75%+ | INFO | ⚡ | 注意が必要 |
| 90%+ | WARNING | ⚠️ | 予算超過に注意 |
| 100%+ | CRITICAL | 🚨 | 予算超過 |

### デスクトップ通知

macOS通知センターに自動表示:

```python
from src.openai_budget_alerts import get_alert_manager

manager = get_alert_manager(monthly_budget_usd=100.0)

# デスクトップ通知を有効化
manager.enable_desktop_notifications()

# アラートチェック
manager.check_and_alert()
```

### アラート履歴

```python
from src.openai_budget_alerts import get_alert_manager

manager = get_alert_manager(monthly_budget_usd=100.0)

# 過去24時間のアラート
recent_alerts = manager.get_recent_alerts(hours=24)

for alert in recent_alerts:
    print(f"[{alert.level}] {alert.timestamp}")
    print(f"  {alert.message}")
    print(f"  確認済み: {alert.acknowledged}")

# アラートを確認済みにする
manager.acknowledge_alert(timestamp="2025-10-08T10:30:00")
```

### カスタムアラート閾値

```python
from src.openai_budget_alerts import BudgetAlertManager
from src.openai_cost_tracker import get_cost_tracker

tracker = get_cost_tracker()

# カスタム閾値
manager = BudgetAlertManager(
    tracker=tracker,
    monthly_budget_usd=100.0,
    alert_thresholds={
        "info": 50.0,      # 50%でINFO
        "warning": 80.0,   # 80%でWARNING
        "critical": 95.0   # 95%でCRITICAL
    }
)
```

---

## API リファレンス

### OpenAIIntegration

#### `gpt5_pro(prompt, system_prompt=None, temperature=0.7, max_tokens=None, purpose="")`

GPT-5 Pro呼び出し（同期版）

**引数**:
- `prompt` (str): プロンプト
- `system_prompt` (str, optional): システムプロンプト
- `temperature` (float): 温度パラメータ（0.0-2.0）
- `max_tokens` (int, optional): 最大トークン数
- `purpose` (str): 用途（コスト追跡用）

**返り値**:
```python
{
    "content": str,           # 応答テキスト
    "usage": APIUsage,        # 使用統計
    "raw_response": Response  # 元のレスポンス
}
```

#### `gpt5_pro_async(...)`

非同期版（引数・返り値は同じ）

#### `gpt4o(prompt, system_prompt=None, temperature=0.7, purpose="")`

GPT-4o呼び出し（コスト効率版）

#### `show_cost_summary(hours=24)`

コストサマリー表示

**引数**:
- `hours` (int, optional): 期間（Noneで全期間）

#### `check_budget(monthly_budget_usd)`

予算チェック

**引数**:
- `monthly_budget_usd` (float): 月間予算（USD）

### OpenAICostTracker

#### `calculate_cost(model, input_tokens, output_tokens)`

コスト計算

**返り値**: `(input_cost, output_cost, total_cost)` in USD

#### `record_usage(model, input_tokens, output_tokens, request_id, purpose="", metadata=None)`

使用記録

**返り値**: `APIUsage`

#### `get_summary(hours=None, model=None)`

コストサマリー取得

**返り値**: `CostSummary`

### BudgetAlertManager

#### `check_and_alert(hours=720)`

予算チェックとアラート発行

**返り値**: `BudgetAlert | None`

#### `get_recent_alerts(hours=24, level=None)`

最近のアラート取得

**返り値**: `List[BudgetAlert]`

#### `enable_desktop_notifications()`

デスクトップ通知を有効化

#### `acknowledge_alert(timestamp)`

アラートを確認済みにする

---

## トラブルシューティング

### Q1. APIキーエラー

**エラー**: `ValueError: OpenAI API key not found`

**解決策**:
```bash
# 環境変数を設定
export OPENAI_API_KEY="sk-proj-..."

# または.envファイルに追加
echo "OPENAI_API_KEY=sk-proj-..." >> .env
```

### Q2. インポートエラー

**エラー**: `ModuleNotFoundError: No module named 'openai'`

**解決策**:
```bash
pip install openai
```

### Q3. ダッシュボードが起動しない

**エラー**: `streamlit: command not found`

**解決策**:
```bash
pip install streamlit plotly pandas
```

### Q4. データベースエラー

**エラー**: `sqlite3.OperationalError: unable to open database file`

**解決策**:
```bash
# ディレクトリを作成
mkdir -p .openai_cost

# 権限確認
ls -la .openai_cost
```

### Q5. コストが正確でない

**原因**: 料金表が古い可能性

**解決策**:
1. [OpenAI公式料金表](https://openai.com/pricing)で最新料金を確認
2. `src/openai_cost_tracker.py`の`PRICING`辞書を更新

### Q6. デスクトップ通知が表示されない

**原因**: macOS以外のOSでは未対応

**解決策**:
- カスタムハンドラーを実装:
```python
def custom_alert(alert):
    # Slack通知、メール送信等
    pass

manager.set_custom_handler(AlertChannel.CUSTOM, custom_alert)
```

---

## ベストプラクティス

### 1. 用途の明確化

```python
# ❌ 悪い例
result = openai.gpt5_pro("質問")

# ✅ 良い例
result = openai.gpt5_pro("質問", purpose="顧客サポート - 技術質問")
```

### 2. モデルの使い分け

```python
# シンプルなタスク → GPT-4o（コスト効率）
result = openai.gpt4o("簡単な要約")

# 複雑な分析 → GPT-5 Pro（高精度）
result = openai.gpt5_pro("詳細な分析")
```

### 3. 予算監視の自動化

```python
# 定期実行（例: 1時間ごと）
import schedule

def monitor():
    alert = monitor_budget(
        monthly_budget_usd=100.0,
        enable_desktop=True
    )
    if alert and alert.level == AlertLevel.CRITICAL:
        # 緊急対応（APIキー無効化等）
        pass

schedule.every(1).hour.do(monitor)
```

### 4. エラーハンドリング

```python
try:
    result = openai.gpt5_pro(prompt)
except Exception as e:
    logger.error(f"API呼び出しエラー: {e}")
    # フォールバック処理
```

---

## まとめ

OpenAI API統合システムを使えば:

- ✅ GPT-5 Pro等の最新モデルを簡単に利用
- 💰 コストを完全に把握・管理
- 📊 美しいダッシュボードで可視化
- 🔔 予算超過前に自動アラート

**次のステップ**:
1. `examples/openai_integration_example.py`を実行
2. ダッシュボードで使用状況を確認
3. 予算アラートを設定

**サポート**:
- GitHub Issues: [プロジェクトURL]
- ドキュメント: `docs/`ディレクトリ

---

🤖 Generated with [Claude Code](https://claude.com/claude-code)
