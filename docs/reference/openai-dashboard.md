# OpenAI コストダッシュボード セットアップ

## 📦 依存関係のインストール

ダッシュボードには追加のPythonパッケージが必要です：

```bash
pip install streamlit plotly pandas
```

または、`requirements-dashboard.txt`から一括インストール：

```bash
pip install -r requirements-dashboard.txt
```

## 🚀 起動方法

### 方法1: CLIスクリプト（推奨）

```bash
./bin/openai-cost-dashboard
```

### 方法2: Streamlit直接起動

```bash
streamlit run src/openai_cost_dashboard.py --server.port=8501
```

### 方法3: Pythonモジュールとして起動

```bash
python -m streamlit run src/openai_cost_dashboard.py
```

## 🌐 アクセス

ブラウザで以下のURLにアクセス：

```
http://localhost:8501
```

## ⚙️ 設定

### サイドバー設定項目

| 項目 | 説明 | デフォルト |
|------|------|-----------|
| プロジェクトルート | コストデータベースの場所 | カレントディレクトリ |
| 表示期間 | グラフ表示期間 | 24時間 |
| 月間予算 | 予算監視の基準額（USD） | $100 |
| 自動更新 | 30秒ごとの自動リフレッシュ | OFF |

### ポート変更

デフォルトのポート8501が使用中の場合：

```bash
streamlit run src/openai_cost_dashboard.py --server.port=8502
```

## 📊 ダッシュボード機能

### 1. 予算状況カード

4つのメトリクス:
- 月間予算（USD）
- 使用額（USD + JPY）
- 残額（USD + JPY）
- 使用率（プログレスバー付き）

### 2. コスト推移グラフ

- 時系列での累積コスト表示
- ホバーで詳細表示
- インタラクティブなズーム機能

### 3. モデル別内訳（円グラフ）

- GPT-5 Pro, GPT-4o等のモデル別比率
- クリックで詳細表示
- パーセンテージとラベル表示

### 4. 時間別コスト（棒グラフ）

- 1時間ごとのコスト集計
- ピーク時間の可視化
- ホバーで金額表示

### 5. リクエスト数推移（折れ線グラフ）

- モデル別のリクエスト数推移
- トレンド分析
- 複数モデルの同時表示

### 6. 使用履歴テーブル

- 最新100件のAPI呼び出し履歴
- フィルタリング可能
- ソート機能

### 7. 料金表

- 全モデルの料金一覧
- OpenAI公式サイトへのリンク
- 最新料金の注意書き

## 🔧 トラブルシューティング

### ダッシュボードが起動しない

**原因1**: Streamlitがインストールされていない

```bash
pip install streamlit plotly pandas
```

**原因2**: ポートが使用中

```bash
# 別のポートで起動
streamlit run src/openai_cost_dashboard.py --server.port=8502
```

### データが表示されない

**原因**: データベースにレコードがない

```bash
# テストスクリプトでサンプルデータを生成
python3 scripts/test_openai_cost_system.py
```

### グラフが表示されない

**原因**: Plotlyがインストールされていない

```bash
pip install plotly
```

## 📝 使用例

### 1. 基本的な使い方

```bash
# サンプルデータ作成
python3 scripts/test_openai_cost_system.py

# ダッシュボード起動
./bin/openai-cost-dashboard
```

### 2. 特定期間の分析

1. ダッシュボードを起動
2. サイドバーで「表示期間」を変更
3. グラフが自動更新

### 3. 予算監視

1. サイドバーで「月間予算」を設定
2. 予算状況カードで使用率確認
3. 75%超過でプログレスバーが警告色に

### 4. 自動更新

1. サイドバーで「自動更新（30秒）」をON
2. ダッシュボードが30秒ごとに最新データを表示

## 🎨 カスタマイズ

### テーマ変更

Streamlitの設定ファイル `.streamlit/config.toml` を作成：

```toml
[theme]
primaryColor = "#1f77b4"
backgroundColor = "#ffffff"
secondaryBackgroundColor = "#f0f2f6"
textColor = "#262730"
font = "sans serif"
```

### グラフスタイル変更

`src/openai_cost_dashboard.py`の各グラフ作成関数を編集

## 💡 ヒント

- **データが多い場合**: 表示期間を短くすると表示が高速化
- **予算アラート**: 予算設定すると使用率がリアルタイムで確認可能
- **CSV エクスポート**: 使用履歴テーブルからCSVダウンロード可能
- **フルスクリーンモード**: ブラウザのフルスクリーン機能を使用

## 🔗 関連ドキュメント

- [OpenAI統合ガイド](OPENAI_INTEGRATION_GUIDE.md)
- [使用例](../examples/openai_integration_example.py)
- [テストスクリプト](../scripts/test_openai_cost_system.py)

---

🤖 Generated with [Claude Code](https://claude.com/claude-code)
