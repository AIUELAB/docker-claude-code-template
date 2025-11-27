# プロファイル切り替えガイド

**バージョン**: 1.0.0
**最終更新**: 2025年10月12日
**対象**: Claude Code Template MCP v3.0+

---

## 📖 目次

1. [概要](#概要)
2. [プロファイル比較](#プロファイル比較)
3. [使用シナリオ](#使用シナリオ)
4. [ステップバイステップガイド](#ステップバイステップガイド)
5. [自動推奨システム](#自動推奨システム)
6. [設定リファレンス](#設定リファレンス)
7. [トラブルシューティング](#トラブルシューティング)
8. [高度なトピック](#高度なトピック)
9. [FAQ](#faq)

---

## 概要

### プロファイル切り替えとは？

プロファイル切り替えは、プロジェクトの**使用状況**や**エラー頻度**に応じて、適切なシステム構成を自動選択する機能です。

```
標準プロファイル (standard)     高度プロファイル (advanced)
        ↓                              ↓
unified_claude_startup_v5.sh    unified_claude_startup_v6.sh
        ↓                              ↓
UnifiedMCPManager + 基本        standard + RCA-Kaizen Loop
```

### なぜプロファイル切り替えが必要？

**問題**: 常に全機能を起動すると...
- ⚠️ 起動が遅い（30-45秒）
- ⚠️ リソース消費が多い
- ⚠️ 安定稼働時に不要な機能が動作

**解決**: プロファイルで最適化
- ✅ 通常時は軽量なstandardプロファイル
- ✅ トラブル時は高度なadvancedプロファイル
- ✅ 自動推奨で最適なタイミングで切り替え

---

## プロファイル比較

### standard（標準プロファイル）- 推奨

**スクリプト**: `scripts/unified_claude_startup_v5.sh`

**構成**:
```
┌─────────────────────────────────────────┐
│ UnifiedMCPManager v5.0                  │
│  ├─ Serena MCP (port 8000)             │
│  └─ Codex MCP (port 8765)              │
├─────────────────────────────────────────┤
│ PDCAガーディアン                         │
│  └─ リアルタイム品質監視（185ルール）    │
├─────────────────────────────────────────┤
│ AI協調分析システム                       │
│  └─ Claude Code + Codex MCP協議        │
├─────────────────────────────────────────┤
│ セッション記録・復元システム             │
│  └─ クラッシュ時の自動復元              │
└─────────────────────────────────────────┘
```

**特徴**:
- ⚡ **起動時間**: 5-10秒
- 💾 **メモリ使用量**: 200-300MB
- 🎯 **推奨用途**: 通常開発・安定稼働時
- ✅ **メリット**: 高速起動、低リソース消費
- ⚠️ **制限**: 自動問題追跡なし

---

### advanced（高度プロファイル）- 開発者向け

**スクリプト**: `scripts/unified_claude_startup_v6.sh`

**構成**:
```
┌─────────────────────────────────────────┐
│ UnifiedMCPManager v5.0                  │
│  ├─ Serena MCP (port 8000)             │
│  └─ Codex MCP (port 8765)              │
├─────────────────────────────────────────┤
│ PDCAガーディアン                         │
│  └─ リアルタイム品質監視（185ルール）    │
├─────────────────────────────────────────┤
│ AI協調分析システム                       │
│  └─ Claude Code + Codex MCP協議        │
├─────────────────────────────────────────┤
│ セッション記録・復元システム             │
│  └─ クラッシュ時の自動復元              │
├─────────────────────────────────────────┤
│ RCA-Kaizen Loop v2.0.0 ★NEW★           │
│  ├─ 自動問題追跡・分類                  │
│  ├─ ML予測エンジン（95%精度）           │
│  ├─ ナレッジグラフ構築                  │
│  ├─ 自動ポストモーテム生成              │
│  └─ 回帰テスト自動化                    │
└─────────────────────────────────────────┘
```

**特徴**:
- ⚡ **起動時間**: 12-15秒
- 💾 **メモリ使用量**: 400-600MB
- 🎯 **推奨用途**: トラブル多発時・根本原因分析時
- ✅ **メリット**: 自動問題追跡、学習ベース推奨
- ⚠️ **制限**: 起動が遅い、リソース消費多い

---

### 機能比較表

| 機能 | standard | advanced | 説明 |
|------|----------|----------|------|
| **UnifiedMCPManager** | ✅ | ✅ | MCPサーバー統合管理 |
| **Serena MCP** | ✅ | ✅ | 高度なコード操作 |
| **Codex MCP** | ✅ | ✅ | AI協調分析 |
| **PDCAガーディアン** | ✅ | ✅ | 品質ルール監視（185ルール） |
| **AI協調分析** | ✅ | ✅ | Claude + Codex協議 |
| **セッション記録** | ✅ | ✅ | クラッシュ復元機能 |
| **RCA-Kaizen Loop** | ❌ | ✅ | 自動問題追跡・学習 |
| **ML予測エンジン** | ❌ | ✅ | 95%精度の問題予測 |
| **ナレッジグラフ** | ❌ | ✅ | 問題の関連性可視化 |
| **自動ポストモーテム** | ❌ | ✅ | インシデント分析自動生成 |
| **回帰テスト自動化** | ❌ | ✅ | 再発防止テスト生成 |
| **起動時間** | 5-10秒 | 12-15秒 | - |
| **メモリ使用量** | 200-300MB | 400-600MB | - |

---

## 使用シナリオ

### シナリオ1: 新規プロジェクト開始

**状況**: プロジェクトを初めて起動

**推奨プロファイル**: `standard`

**理由**:
- 初期段階では問題が少ない
- 高速起動で開発効率重視
- 必要に応じて後からadvancedに切り替え可能

**手順**:
```bash
# デフォルトでstandardプロファイル
./scripts/unified_claude_startup.sh
```

---

### シナリオ2: エラーが頻発している

**状況**:
- エラーが5回以上発生
- 再起動を3回以上実行
- 原因不明の問題が続く

**推奨プロファイル**: `advanced`

**理由**:
- RCA-Kaizen Loopで自動問題追跡
- MLエンジンで根本原因を特定
- ナレッジグラフで関連問題を可視化

**手順**:
```bash
# advancedに切り替え
./scripts/switch-profile.sh advanced

# 次回起動から有効
./scripts/unified_claude_startup.sh
```

---

### シナリオ3: 24時間以上安定稼働

**状況**:
- 24時間以上エラーなし
- 再起動なし
- システムが安定している

**推奨プロファイル**: `standard`

**理由**:
- RCA-Kaizen Loopが不要
- リソース節約
- 高速起動で開発効率向上

**手順**:
```bash
# standardに戻す
./scripts/switch-profile.sh standard

# 次回起動から有効
./scripts/unified_claude_startup.sh
```

---

### シナリオ4: 重大な問題の調査

**状況**:
- 本番環境で問題発生
- 根本原因を特定する必要がある
- 詳細なログと分析が必要

**推奨プロファイル**: `advanced`（一時的）

**理由**:
- 自動ポストモーテム生成
- 詳細なログ収集
- ML予測による原因特定

**手順**:
```bash
# 一時的にadvanced起動
./scripts/unified_claude_startup_v6.sh

# 調査完了後は手動でstandardに戻す
./scripts/switch-profile.sh standard
```

---

## ステップバイステップガイド

### 初めてのプロファイル切り替え

#### ステップ1: 現在のプロファイル確認

```bash
./scripts/switch-profile.sh status
```

**出力例**:
```
======================================================================
プロファイルステータス
======================================================================
現在のプロファイル: standard
自動切り替え: 有効
稼働時間: 12.5 時間

統計:
  エラー: 2 回
  再起動: 0 回
  RCA問題: 0 件

閾値:
  エラー: 5 回
  再起動: 3 回
  RCA問題: 10 件
======================================================================
```

---

#### ステップ2: プロファイル切り替え

```bash
# advancedに切り替え
./scripts/switch-profile.sh advanced
```

**出力例**:
```
🔄 プロファイル切り替え中...

✅ プロファイル切り替え: standard → advanced
   理由: Manual switch via script

📝 .superclaude.json を更新中...
✅ .superclaude.json 更新完了

📋 次回起動時に使用されるスクリプト:
  ./scripts/unified_claude_startup_v6.sh
  （RCA-Kaizen Loop完全統合版）

💡 ヒント:
  • 現在稼働中のシステムは影響を受けません
  • 次回起動時から新しいプロファイルが適用されます
  • 今すぐ適用するには:
    1. ./scripts/stop_ai_collaboration.sh
    2. ./scripts/unified_claude_startup_v6.sh
```

---

#### ステップ3: システム再起動（オプション）

**今すぐ適用したい場合**:

```bash
# 既存システムを停止
./scripts/stop_ai_collaboration.sh

# 新しいプロファイルで起動
./scripts/unified_claude_startup.sh
```

**次回起動時に適用したい場合**:
- 何もしない（次回自動的に適用されます）

---

#### ステップ4: 切り替え確認

```bash
# システム状態確認
./scripts/check_system_health.sh

# プロファイル確認
./scripts/switch-profile.sh status
```

---

### 自動推奨に従う

#### ステップ1: 推奨メッセージの確認

エラーが閾値を超えると、自動的に推奨メッセージが表示されます：

```
======================================================================
🤖 プロファイル自動切り替え推奨
======================================================================
現在: standard
推奨: advanced

理由:
  • エラー 5 回（閾値: 5）
  • 再起動 3 回（閾値: 3）

advancedプロファイルでは:
  ✨ RCA-Kaizen Loop自動追跡
  🔄 より詳細なエラー分析
  💡 繰り返し問題の自動検出
  📊 学習ベースの推奨アクション

切り替え:
  ./scripts/switch-profile.sh advanced
======================================================================
```

---

#### ステップ2: 推奨に従う

```bash
# 推奨通りに切り替え
./scripts/switch-profile.sh advanced

# システム再起動
./scripts/stop_ai_collaboration.sh
./scripts/unified_claude_startup.sh
```

---

#### ステップ3: 効果の確認

```bash
# 数時間後にステータス確認
./scripts/switch-profile.sh status

# RCA-Kaizen Loopの分析結果確認
cat .kairos/SESSION_LOG.md
```

---

## 自動推奨システム

### 推奨アルゴリズム

```python
# standard → advanced 推奨条件
if current_profile == "standard":
    if error_count >= 5:           # エラー閾値
        recommend("advanced")
    if restart_count >= 3:         # 再起動閾値
        recommend("advanced")
    if rca_issues >= 10:           # RCA問題閾値
        recommend("advanced")

# advanced → standard 推奨条件
if current_profile == "advanced":
    if uptime_hours >= 24 and error_count < 2 and restart_count == 0:
        recommend("standard")
```

---

### 閾値のカスタマイズ

`.superclaude.json`で閾値を変更可能：

```json
{
  "startup_profile": "standard",
  "auto_profile_switch": {
    "enabled": true,
    "error_threshold": 5,      // デフォルト: 5
    "restart_threshold": 3,    // デフォルト: 3
    "rca_threshold": 10        // デフォルト: 10
  }
}
```

**例: より早くadvancedに切り替えたい場合**:

```json
{
  "auto_profile_switch": {
    "enabled": true,
    "error_threshold": 3,      // 3回エラーで推奨
    "restart_threshold": 2,    // 2回再起動で推奨
    "rca_threshold": 5         // 5件問題で推奨
  }
}
```

---

### 自動切り替えの無効化

```bash
# 自動推奨を無効化
python3 scripts/profile_manager.py auto-off

# 自動推奨を有効化
python3 scripts/profile_manager.py auto-on
```

---

## 設定リファレンス

### `.superclaude.json`

```json
{
  "project_name": "Claude Code Template MCP",
  "project_path": ".",

  "startup_profile": "standard",  // または "advanced"

  "auto_profile_switch": {
    "enabled": true,              // 自動推奨の有効/無効
    "error_threshold": 5,         // エラー閾値
    "restart_threshold": 3,       // 再起動閾値
    "rca_threshold": 10           // RCA問題閾値
  },

  // ... その他の設定
}
```

---

### `.profile_config.json`（自動生成）

ProfileManagerが自動的に作成・管理するファイル：

```json
{
  "current_profile": "standard",
  "auto_switch_enabled": true,
  "error_threshold": 5,
  "restart_threshold": 3,
  "rca_threshold": 10,
  "stats": {
    "profile": "standard",
    "start_time": "2025-10-12T10:00:00",
    "error_count": 2,
    "restart_count": 0,
    "session_duration_minutes": 120.5,
    "rca_issues_detected": 0,
    "last_switch_reason": null
  }
}
```

**注意**: このファイルは手動で編集しないでください。ProfileManagerが管理します。

---

## トラブルシューティング

### 問題1: プロファイルが切り替わらない

**症状**: `switch-profile.sh`を実行しても次回起動時に反映されない

**原因**: `.superclaude.json`が更新されていない

**解決策**:
```bash
# .superclaude.jsonの確認
cat .superclaude.json | grep startup_profile

# 手動で編集（jqがインストールされていない場合）
vi .superclaude.json
# "startup_profile": "advanced" に変更
```

---

### 問題2: 統計がリセットされる

**症状**: `profile_manager.py status`を実行すると毎回エラー数が0

**原因**: `.profile_config.json`が削除または破損

**解決策**:
```bash
# ProfileManagerを再初期化
python3 scripts/profile_manager.py switch --profile standard --reason "Reset"

# 統計を手動で記録
python3 scripts/profile_manager.py error    # エラー記録
python3 scripts/profile_manager.py restart  # 再起動記録
```

---

### 問題3: 自動推奨が表示されない

**症状**: エラーが閾値を超えても推奨メッセージが出ない

**原因**: 自動切り替えが無効化されている

**解決策**:
```bash
# 自動切り替え状態確認
python3 scripts/profile_manager.py status

# 自動切り替えを有効化
python3 scripts/profile_manager.py auto-on
```

---

### 問題4: v5/v6スクリプトが見つからない

**症状**: `unified_claude_startup.sh`実行時にエラー

```
❌ エラー: unified_claude_startup_v5.sh が見つかりません
```

**原因**: スクリプトファイルが削除または移動

**解決策**:
```bash
# ファイルの存在確認
ls -l scripts/unified_claude_startup_v*.sh

# Gitからリストア
git checkout scripts/unified_claude_startup_v5.sh
git checkout scripts/unified_claude_startup_v6.sh
```

---

### 問題5: 起動が極端に遅い

**症状**: advancedプロファイルで起動に30秒以上かかる

**原因**: RCA-Kaizen Loopの初期化に時間がかかっている

**解決策**:
```bash
# 一時的にstandardプロファイルを使用
./scripts/unified_claude_startup_v5.sh

# RCA-Kaizen Loopのキャッシュをクリア
rm -rf .kairos/cache/

# 再度advancedで起動
./scripts/unified_claude_startup_v6.sh
```

---

## 高度なトピック

### CI/CDでのプロファイル制御

#### GitHub Actions例

```yaml
name: CI with Profile Control

on: [push, pull_request]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2

      # 常にstandardプロファイルを使用
      - name: Set Standard Profile
        run: |
          python3 scripts/profile_manager.py switch --profile standard --reason "CI environment"

      # システム起動
      - name: Start Systems
        run: ./scripts/unified_claude_startup.sh

      # テスト実行
      - name: Run Tests
        run: pytest tests/
```

---

### 環境変数での制御

```bash
# 環境変数でプロファイルをオーバーライド
export CLAUDE_PROFILE=advanced
./scripts/unified_claude_startup.sh
```

**実装** (`unified_claude_startup.sh`に追加):

```bash
# 環境変数チェック
if [ -n "$CLAUDE_PROFILE" ]; then
    PROFILE="$CLAUDE_PROFILE"
    echo "環境変数でプロファイルをオーバーライド: $PROFILE"
fi
```

---

### プロファイル切り替えフック

#### 前処理フック

`scripts/hooks/pre-profile-switch.sh`:

```bash
#!/bin/bash
# プロファイル切り替え前に実行

NEW_PROFILE=$1
OLD_PROFILE=$2

echo "プロファイル切り替え前処理: $OLD_PROFILE → $NEW_PROFILE"

# 例: 統計のバックアップ
cp .profile_config.json .profile_config.json.backup
```

#### 後処理フック

`scripts/hooks/post-profile-switch.sh`:

```bash
#!/bin/bash
# プロファイル切り替え後に実行

NEW_PROFILE=$1

echo "プロファイル切り替え後処理: $NEW_PROFILE"

# 例: Slackに通知
curl -X POST -H 'Content-type: application/json' \
  --data "{\"text\":\"Profile switched to $NEW_PROFILE\"}" \
  $SLACK_WEBHOOK_URL
```

---

### 複数プロジェクトでの管理

#### プロジェクトごとの設定

```bash
# プロジェクトA
cd /path/to/project-a
cat .superclaude.json
# {"startup_profile": "standard", ...}

# プロジェクトB
cd /path/to/project-b
cat .superclaude.json
# {"startup_profile": "advanced", ...}
```

#### グローバル設定の無効化

```bash
# プロジェクトローカルの設定を優先
export CLAUDE_USE_LOCAL_PROFILE=true
./scripts/unified_claude_startup.sh
```

---

## FAQ

### Q1: プロファイルはいつ切り替えるべき？

**A**: 以下の状況で切り替えを検討してください：

- **standard → advanced**:
  - エラーが頻発（5回以上）
  - 再起動が必要（3回以上）
  - 問題の根本原因が不明
  - 詳細な分析が必要

- **advanced → standard**:
  - 24時間以上安定稼働
  - エラーが少ない（2回未満）
  - 高速起動が必要
  - リソース節約が必要

---

### Q2: 自動推奨を無視してもいい？

**A**: はい、推奨は強制ではありません。

- 推奨メッセージは参考情報です
- 手動で切り替え判断してください
- 自動推奨を無効化することも可能

---

### Q3: 両方のプロファイルを同時に使えない？

**A**: いいえ、同時には使えません。

- 一度に一つのプロファイルのみ有効
- 理由: ポート競合、リソース競合を防ぐため
- 複数プロジェクトでは個別に設定可能

---

### Q4: プロファイル切り替えでデータは失われる？

**A**: いいえ、データは保持されます。

- セッションログ: `.kairos/SESSION_LOG.md`に保存
- プロジェクトメモリ: Serena MCPで永続化
- 統計情報: `.profile_config.json`に保存

---

### Q5: カスタムプロファイルを作成できる？

**A**: 現在は標準とadvancedのみですが、拡張可能です。

**実装例** (`custom`プロファイル):

1. `scripts/unified_claude_startup_custom.sh`を作成
2. `.superclaude.json`に追加:
   ```json
   {
     "startup_profile": "custom",
     "custom_profile": {
       "enable_rca": false,
       "enable_pdca": true,
       "enable_codex": true
     }
   }
   ```
3. `unified_claude_startup.sh`に分岐追加:
   ```bash
   "custom")
       exec bash "${SCRIPT_DIR}/unified_claude_startup_custom.sh" "$@"
       ;;
   ```

---

### Q6: プロファイル切り替えは危険？

**A**: いいえ、安全です。

- 既存システムに影響なし（次回起動から適用）
- いつでも元に戻せる
- データ損失なし
- ロールバック可能

---

### Q7: 本番環境で使える？

**A**: はい、推奨します。

**ベストプラクティス**:
- 本番環境: standardプロファイル（安定性優先）
- 開発環境: advancedプロファイル（詳細分析）
- トラブル時: 一時的にadvancedに切り替え

---

### Q8: 統計はどこに保存される？

**A**: `.profile_config.json`に保存されます。

```bash
# 統計の確認
cat .profile_config.json

# 統計のリセット
python3 scripts/profile_manager.py switch --profile standard --reason "Reset stats"
```

---

### Q9: プロファイル切り替えのオーバーヘッドは？

**A**: ほぼゼロです。

- 切り替え処理: 1秒未満
- 次回起動時の検出: 0.5秒未満
- メモリオーバーヘッド: 数KB

---

### Q10: 他のテンプレートプロジェクトにも使える？

**A**: はい、移植可能です。

**必要なファイル**:
1. `scripts/profile_manager.py`
2. `scripts/switch-profile.sh`
3. `scripts/unified_claude_startup.sh`（修正版）
4. `.superclaude.json`（プロファイル設定追加）

**移植手順**:
```bash
# ファイルをコピー
cp -r scripts/profile_manager.py /path/to/other-project/scripts/
cp -r scripts/switch-profile.sh /path/to/other-project/scripts/

# .superclaude.jsonに設定追加
vi /path/to/other-project/.superclaude.json
```

---

## まとめ

### プロファイル切り替えのメリット

✅ **効率性**: 状況に応じた最適な構成
✅ **自動化**: 手動判断不要（自動推奨）
✅ **柔軟性**: いつでも切り替え可能
✅ **安全性**: データ損失なし、ロールバック可能
✅ **拡張性**: カスタムプロファイル作成可能

### 推奨ワークフロー

```
1. プロジェクト開始
   ↓
2. standardプロファイルで開発
   ↓
3. エラー頻発時に自動推奨
   ↓
4. advancedに切り替え
   ↓
5. 問題解決後、統計確認
   ↓
6. 安定したらstandardに戻す
```

### 次のステップ

- **実践**: まずは`switch-profile.sh status`でステータス確認
- **試行**: `switch-profile.sh advanced`で切り替え試行
- **監視**: 自動推奨メッセージに注目
- **最適化**: 閾値を調整してプロジェクトに最適化

---

## 関連ドキュメント

- [CLAUDE.md](/Users/admin/Documents/AIUELAB/000-claude-code-template-mcp/CLAUDE.md) - プロファイル機能の概要
- [CLEANUP_SUMMARY.md](/Users/admin/Documents/AIUELAB/000-claude-code-template-mcp/docs/CLEANUP_SUMMARY.md) - プロジェクト整理とプロファイル機能
- [README.md](/Users/admin/Documents/AIUELAB/000-claude-code-template-mcp/README.md) - プロジェクト全体ドキュメント

---

**質問・フィードバック**: GitHub Issues または プロジェクト内 `docs/reports/` にレポート追加

**最終更新**: 2025年10月12日
**バージョン**: 1.0.0
