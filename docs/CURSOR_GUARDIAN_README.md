# Cursor ガーディアン - クラッシュ防止リソースモニター

## 概要

Cursorエディタのクラッシュを防止するため、プロジェクトのリソース使用状況をリアルタイムで監視し、起動前の安全性チェックを提供するツールです。

## 主な機能

### 1. リアルタイムリソース監視

- **CPU使用率** - システム全体およびプロジェクト関連プロセスのCPU使用状況
- **メモリ使用率** - メモリ使用状況と利用可能メモリ
- **プロセス監視** - プロジェクト関連プロセスの自動検出と監視
- **クラッシュリスク評価** - リアルタイムでクラッシュリスクを評価

### 2. 起動前安全性チェック

- **閾値ベースの判定** - CPU/メモリ/プロセス数の閾値チェック
- **クリティカル問題検出** - 起動を中止すべき危険な状態を検出
- **警告表示** - 注意が必要な状態を警告

### 3. 最適化提案

- **高負荷プロセス特定** - リソースを消費しているプロセスを特定
- **停止推奨プロセス** - 安全に停止できるプロセスをリスト化
- **具体的なアクション** - メモリ解放やプロセス再起動の推奨

## インストール

### 依存関係

すでにプロジェクトの`requirements.txt`に含まれています：

- `psutil` - システムリソース監視
- `rich` - 美しいCLI出力
- `click` - CLIインターフェース

### セットアップ

```bash
# 依存関係は既にインストール済み
# 追加のインストールは不要

# 実行権限の確認
chmod +x scripts/cursor-guardian
chmod +x scripts/cursor-guardian.py
```

## 使用方法

### 基本コマンド

```bash
# リアルタイム監視（デフォルト）
./scripts/cursor-guardian
# または
./scripts/cursor-guardian monitor

# 起動前安全性チェック
./scripts/cursor-guardian check

# 詳細ステータス表示
./scripts/cursor-guardian status

# 最適化推奨アクション
./scripts/cursor-guardian optimize

# 高負荷プロセスTOP10
./scripts/cursor-guardian top
```

### コマンド詳細

#### 1. `monitor` - リアルタイム監視

プロジェクトのリソース使用状況をリアルタイムで監視します。

```bash
# デフォルト（2秒間隔）
./scripts/cursor-guardian monitor

# 監視間隔を変更（5秒）
./scripts/cursor-guardian monitor --interval 5

# 特定のプロジェクトを監視
./scripts/cursor-guardian monitor --project-root /path/to/project
```

**表示内容**:
- システム全体のCPU/メモリ/ディスク使用率
- プロセス数
- クラッシュリスクスコア（0.0-1.0）
- リスクレベル（SAFE / CAUTION / WARNING / CRITICAL）
- プロジェクト関連プロセスTOP10
- 推奨事項

**操作**:
- `Ctrl+C` で終了

#### 2. `check` - 起動前安全性チェック

Cursorを起動する前に、システムが安全な状態かチェックします。

```bash
./scripts/cursor-guardian check
```

**判定基準**:

| 項目 | 警告閾値 | クリティカル閾値 |
|------|----------|-----------------|
| CPU使用率 | 80% | 90% |
| メモリ使用率 | 85% | 90% |
| 利用可能メモリ | 500MB | 200MB |
| プロセス数 | 50個 | 100個 |

**終了コード**:
- `0` - 安全（起動可能）
- `1` - 危険（起動非推奨）

**使用例（起動スクリプトに組み込み）**:
```bash
#!/bin/bash
if ./scripts/cursor-guardian check; then
    echo "Cursorを起動します..."
    cursor .
else
    echo "警告: システムが高負荷です。起動を中止します。"
    exit 1
fi
```

#### 3. `status` - 詳細ステータス表示

システム全体の詳細なステータスを表示します。

```bash
./scripts/cursor-guardian status
```

**表示内容**:
- システム状態（CPU/メモリ/ディスク）
- プロジェクト負荷（プロセス数/合計CPU/合計メモリ）
- リスク評価（スコア/レベル/理由）
- 推奨事項

#### 4. `optimize` - 最適化推奨アクション

システムを最適化するための具体的なアクションを提案します。

```bash
./scripts/cursor-guardian optimize
```

**表示内容**:
- 高CPU使用プロセスの最適化
- メモリ解放の推奨
- ゾンビプロセスのクリーンアップ
- MCPサーバー再起動の推奨
- 停止推奨プロセスのリスト

#### 5. `top` - 高負荷プロセスTOP表示

システム全体で最もリソースを消費しているプロセスを表示します。

```bash
# TOP10を表示（デフォルト）
./scripts/cursor-guardian top

# TOP20を表示
./scripts/cursor-guardian top --limit 20
```

## プロジェクト関連プロセスの検出ロジック

Cursor ガーディアンは以下のプロセスを自動的に検出します：

1. **MCPサーバープロセス** - `.mcp_pids/`ディレクトリ内のPIDファイル
2. **Cursor関連** - プロセス名またはコマンドラインに"cursor"を含む
3. **Python/Node** - プロジェクトパスを含むPython/Nodeプロセス
4. **Serenaサーバー** - コマンドラインに"serena"を含む
5. **Codexサーバー** - コマンドラインに"codex"を含む

## クラッシュリスク評価アルゴリズム

リスクスコア（0.0-1.0）は以下の要素から計算されます：

```
リスクスコア =
    CPU使用率スコア × 0.3 +
    メモリ使用率スコア × 0.4 +
    プロセス数スコア × 0.2 +
    高負荷プロセススコア × 0.1
```

### リスクレベル判定

| スコア | レベル | 説明 |
|--------|--------|------|
| 0.9+ | CRITICAL | 危険域。Cursor起動を中止推奨 |
| 0.7-0.9 | WARNING | 警告域。負荷軽減後に起動推奨 |
| 0.5-0.7 | CAUTION | 注意域。監視しながら起動可能 |
| 0.0-0.5 | SAFE | 安全域。問題なく起動可能 |

## ユースケース

### ケース1: 毎朝の起動前チェック

```bash
# プロジェクト起動前に安全性確認
cd /path/to/project
./scripts/cursor-guardian check

# 安全な場合のみCursorを起動
if [ $? -eq 0 ]; then
    cursor .
fi
```

### ケース2: 長時間作業中の監視

```bash
# バックグラウンドで監視を開始
./scripts/cursor-guardian monitor &

# 作業を継続...
```

### ケース3: クラッシュ後の原因調査

```bash
# 高負荷プロセスを特定
./scripts/cursor-guardian top

# 最適化推奨を確認
./scripts/cursor-guardian optimize
```

### ケース4: CI/CDパイプライン統合

```bash
# .github/workflows/ci.yml
- name: リソースチェック
  run: |
    ./scripts/cursor-guardian check
    if [ $? -ne 0 ]; then
      echo "::warning::システムが高負荷です"
    fi
```

## トラブルシューティング

### 問題: プロセスが検出されない

**原因**: `.mcp_pids/`ディレクトリが存在しないか、PIDファイルが古い

**解決策**:
```bash
# MCPサーバーを再起動
./scripts/stop_unified_mcp.sh
./scripts/start_unified_mcp.sh

# 古いPIDファイルをクリーンアップ
./scripts/cleanup_stale_pids.sh
```

### 問題: 権限エラー

**原因**: プロセス情報へのアクセス権限不足

**解決策**:
```bash
# macOSの場合、ターミナルに完全なディスクアクセス権限を付与
# システム環境設定 > セキュリティとプライバシー > プライバシー > フルディスクアクセス
```

### 問題: CPU使用率が常に高い

**原因**: バックグラウンドプロセスの影響

**解決策**:
```bash
# 高負荷プロセスを特定
./scripts/cursor-guardian top

# 不要なプロセスを停止
# kill -TERM <PID>
```

## パフォーマンス

- **監視オーバーヘッド**: 約1-2% CPU使用率
- **メモリフットプリント**: 約20-30MB
- **更新間隔**: デフォルト2秒（調整可能）

## 設定のカスタマイズ

閾値やリスク評価の重みは以下のファイルで調整できます：

- `src/resource_monitor/warnings.py` - 警告閾値
- `src/resource_monitor/analyzer.py` - リスク評価アルゴリズム

```python
# warnings.py
THRESHOLDS = {
    'cpu_percent': 80.0,        # CPU警告閾値
    'memory_percent': 85.0,     # メモリ警告閾値
    'process_count': 50,        # プロセス数閾値
}

# analyzer.py
WEIGHT_CPU = 0.3               # CPUスコアの重み
WEIGHT_MEMORY = 0.4            # メモリスコアの重み
WEIGHT_PROCESS_COUNT = 0.2     # プロセス数スコアの重み
```

## 将来の拡張予定

- [ ] Webダッシュボード版
- [ ] Slack/Discord通知連携
- [ ] 履歴データの記録・可視化
- [ ] 機械学習によるクラッシュ予測
- [ ] 自動プロセス停止機能（オプション）

## 関連ドキュメント

- [UnifiedMCPガイド](UNIFIED_MCP_GUIDE.md)
- [プロファイル切り替えガイド](PROFILE_SWITCHING_GUIDE.md)
- [セッション復元システム](../README.md)

## ライセンス

このプロジェクトの一部として提供されます。

## 貢献

バグ報告や機能提案は Issue でお願いします。

---

**最終更新**: 2025年10月29日
