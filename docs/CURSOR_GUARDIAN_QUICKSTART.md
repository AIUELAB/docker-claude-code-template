# Cursor ガーディアン - クイックスタートガイド

## 5分で始める

### ステップ1: 動作確認（30秒）

```bash
# プロジェクトディレクトリに移動
cd /path/to/004-aiuelab-project-grow-up

# ヘルプを表示
./scripts/cursor-guardian --help

# 起動前チェックを実行
./scripts/cursor-guardian check
```

期待される出力：
```
Cursor 起動前チェックを実行中...

✅ システムは安全です。Cursorを起動できます。

推奨事項:
  ✅ システムは最適な状態です
```

### ステップ2: リアルタイム監視を試す（1分）

```bash
# リアルタイム監視を開始（Ctrl+Cで停止）
./scripts/cursor-guardian monitor
```

表示内容：
- システムCPU/メモリ使用率
- クラッシュリスクスコア
- プロジェクト関連プロセスTOP10
- リアルタイム推奨事項

### ステップ3: デモを実行（2分）

```bash
# 全機能のデモを実行
./scripts/cursor-guardian-demo.sh
```

5つの主要機能を順番に体験できます。

### ステップ4: 日常使用（1分）

#### パターンA: 起動前チェックのみ

```bash
# 毎朝プロジェクト開始時
./scripts/cursor-guardian check && cursor .
```

#### パターンB: 安全起動スクリプト使用

```bash
# チェック + 自動起動
./scripts/cursor-safe-launch.sh
```

#### パターンC: バックグラウンド監視

```bash
# 監視を開始
./scripts/cursor-guardian monitor > /tmp/cursor-guardian.log 2>&1 &

# 作業を続ける...

# 必要に応じてログ確認
tail -f /tmp/cursor-guardian.log
```

### ステップ5: エイリアス設定（オプション）

```bash
# ~/.bashrc または ~/.zshrc に追加
alias cg='cd /path/to/004-aiuelab-project-grow-up && ./scripts/cursor-guardian'
alias cg-check='cd /path/to/004-aiuelab-project-grow-up && ./scripts/cursor-guardian check'
alias cg-monitor='cd /path/to/004-aiuelab-project-grow-up && ./scripts/cursor-guardian monitor'
alias cursor-safe='cd /path/to/004-aiuelab-project-grow-up && ./scripts/cursor-safe-launch.sh'

# 適用
source ~/.bashrc  # または source ~/.zshrc
```

使用例：
```bash
# どこからでも実行可能
cg-check          # 起動前チェック
cg-monitor        # リアルタイム監視
cursor-safe       # 安全起動
```

## よくある使用シーン

### シーン1: 朝一番のプロジェクト起動

```bash
cd /path/to/project
./scripts/cursor-guardian check

# 安全な場合
cursor .

# 警告がある場合
./scripts/cursor-guardian optimize  # 推奨事項を確認
```

### シーン2: Cursorがクラッシュした後

```bash
# 原因調査
./scripts/cursor-guardian top        # 高負荷プロセスを特定
./scripts/cursor-guardian optimize   # 停止推奨プロセスを確認

# 最適化後に再起動
./scripts/cursor-safe-launch.sh
```

### シーン3: 長時間作業中の監視

```bash
# ターミナル1: 作業用
cursor .

# ターミナル2: 監視用
./scripts/cursor-guardian monitor --interval 5
```

### シーン4: チームでの使用

```bash
# プロジェクトREADMEに記載
## Cursor起動前チェック

プロジェクトを開く前に必ず実行してください：

\`\`\`bash
./scripts/cursor-guardian check
\`\`\`

警告が出た場合は最適化を実施：

\`\`\`bash
./scripts/cursor-guardian optimize
\`\`\`
```

## トラブルシューティング

### Q1: "command not found: cursor-guardian"

**A**: 実行権限がないか、パスが間違っています。

```bash
# 実行権限を付与
chmod +x scripts/cursor-guardian
chmod +x scripts/cursor-guardian.py

# フルパスで実行
./scripts/cursor-guardian check
```

### Q2: "ModuleNotFoundError: No module named 'psutil'"

**A**: 依存関係が不足しています。

```bash
pip install psutil rich click
```

### Q3: "常に警告が出る"

**A**: 閾値が厳しい可能性があります。

```bash
# 現在の状態を確認
./scripts/cursor-guardian status

# 閾値を調整（src/resource_monitor/warnings.py）
# THRESHOLDS = {
#     'cpu_percent': 90.0,    # デフォルト: 80.0
#     'memory_percent': 90.0, # デフォルト: 85.0
# }
```

### Q4: "プロセスが検出されない"

**A**: `.mcp_pids/`ディレクトリが古い可能性があります。

```bash
# 古いPIDファイルをクリーンアップ
./scripts/cleanup_stale_pids.sh

# MCPサーバーを再起動
./scripts/unified_claude_startup_v5.sh
```

## 次のステップ

### より詳しく学ぶ

- [詳細マニュアル](CURSOR_GUARDIAN_README.md)
- [統合ガイド](CURSOR_GUARDIAN_INTEGRATION.md)

### カスタマイズ

- 閾値の調整: `src/resource_monitor/warnings.py`
- リスク評価の重み: `src/resource_monitor/analyzer.py`
- 監視間隔の変更: `--interval` オプション

### 統合

- 統合起動スクリプトへの組み込み
- cron/launchdによる定期監視
- Slack/Discord通知の設定

## ヘルプとサポート

```bash
# ヘルプ表示
./scripts/cursor-guardian --help

# コマンド別ヘルプ
./scripts/cursor-guardian check --help
./scripts/cursor-guardian monitor --help
```

---

**所要時間**: 5分
**難易度**: ★☆☆☆☆
**最終更新**: 2025年10月29日
