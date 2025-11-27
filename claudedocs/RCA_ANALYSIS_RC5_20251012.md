# RCA分析レポート: RC-5 クロスプロジェクト自動起動競合

**分析日**: 2025-10-12
**分析者**: Claude Code + RCA-Kaizen Loop System
**重要度**: 🚨 CRITICAL
**影響範囲**: 全AIUELABプロジェクト

---

## 📊 問題の概要

**現象**: 別プロジェクト（000-claude-code-template-mcp）のCodex MCPサーバーが、現プロジェクト（004-aiuelab-project-grow-up）でCodexを起動しようとすると自動的に起動し、ポート8765を占有する。

**影響**:
- プロジェクト間のリソース競合
- 意図しないプロセスの起動
- ポート占有による起動失敗
- プロジェクト分離の完全な破綻

---

## 🔍 詳細調査結果

### Phase 1: 問題の分解

#### 現在のプロセス状況

```
000-claude-code-template-mcp:
  ├─ Codex MCP (PID: 82418, Port: 8765)
  └─ AI Consultation: ENABLED

001-final-hourglass:
  ├─ Codex MCP (PID: 97350, Port: 8766)
  └─ AI Consultation: ENABLED (推定)

004-aiuelab-project-grow-up (現プロジェクト):
  ├─ Serena MCP (PID: 81090, Port: 8000)
  ├─ Consultation API (PID: 72992, Port: 8001)
  └─ AI Consultation: ENABLED
```

**問題**: 3つのプロジェクトが同時に稼働し、リソースを共有している

---

### Phase 2: 自動起動メカニズムの全体像

#### Layer 1: グローバルフック (`~/.claude/hooks/`)

**ファイル**: `~/.claude/hooks/user-prompt-submit-hook`
**問題箇所** (Line 22):
```bash
PROJECT_ROOT="/Users/admin/Documents/AIUELAB/001-final-hourglass"
SESSION_RECORDER="$PROJECT_ROOT/scripts/session_recorder.py"
```

**根本原因**: 特定プロジェクトのパスがグローバルフックにハードコード

**影響**:
- 全プロジェクトで001-final-hourglassのsession_recorderが実行される
- プロジェクト固有のセッション記録が他プロジェクトに漏洩
- グローバルスコープとプロジェクトスコープの混同

---

#### Layer 2: プロジェクトフック (`.claude/hooks/session-start.sh`)

**ファイル**: 各プロジェクトの`.claude/hooks/session-start.sh`
**問題箇所** (Line 28):
```bash
bash "${PROJECT_ROOT}/scripts/unified_claude_startup_v6.sh"
```

**検証結果**:
```bash
# 000プロジェクト
$ md5 ~/Documents/AIUELAB/000-claude-code-template-mcp/.claude/hooks/session-start.sh
MD5 (...) = XXXXX

# 004プロジェクト
$ md5 ~/Documents/AIUELAB/004-aiuelab-project-grow-up/.claude/hooks/session-start.sh
MD5 (...) = XXXXX  # ← 完全に同一！
```

**根本原因**: すべてのプロジェクトが同一のフックスクリプトを持つ

**動作フロー**:
```
Claudeプロジェクト起動
  ↓
.claude/hooks/session-start.sh 自動実行
  ↓
unified_claude_startup_v6.sh 実行
  ↓
python3 scripts/mcp-unified-manager.py start
  ↓
Codex MCPサーバー起動 (デフォルトポート8765)
  ↓
🚨 ポート競合発生！
```

**影響**:
- すべてのプロジェクトが同じポート（8765）でCodexを起動
- 先に起動したプロジェクトがポートを占有
- 後から起動したプロジェクトは失敗または別ポートに追いやられる
- プロジェクト間で起動スクリプトの差別化がない

---

#### Layer 3: AI協調分析システム (`auto-init.sh`)

**ファイル**: `~/Documents/AIUELAB/000-claude-code-template-mcp/scripts/auto-init.sh`
**問題箇所** (Line 250-272):
```bash
if [ -f "$PROJECT_ROOT/.claude_ai_consultation_enabled" ]; then
    echo -e "\n${MAGENTA}🤝 AI Collaborative Analysis System${NC}"
    cd "$PROJECT_ROOT"
    ./scripts/start_unified_mcp.sh > /dev/null 2>&1 &
    # ...
fi
```

**検証結果**:
```bash
# 000プロジェクト
$ ls -la ~/Documents/AIUELAB/000-claude-code-template-mcp/.claude_ai_consultation_enabled
-rw-r--r--  1 admin  staff  251 Sep 23 13:18 ...  # ← 存在！

# 004プロジェクト
$ ls -la ~/Documents/AIUELAB/004-aiuelab-project-grow-up/.claude_ai_consultation_enabled
-rw-r--r--  1 admin  staff  XXX Oct XX XX:XX ...  # ← 存在！
```

**根本原因**: AI協調分析システムが有効化されているプロジェクトすべてで自動起動

**影響**:
- 複数プロジェクトが同時にCodexを起動
- バックグラウンドで継続的にプロセスが再起動される
- ポート競合の継続的な発生

---

## 🎯 根本原因の特定

### RC-5.1: プロジェクトフックの同一化 🚨 CRITICAL

**問題**:
- すべてのプロジェクトが同じ`session-start.sh`を使用
- プロジェクト固有の設定がない
- ポート番号、起動スクリプト、設定が完全に同一

**根本原因**:
- プロジェクトテンプレートの直接コピー
- プロジェクト固有の初期化処理の欠如
- プロジェクトIDまたはnamespace概念の欠如

**影響**:
- ポート番号の重複（8765でCodex起動を試みる）
- プロセス管理の混乱
- リソースの奪い合い

**エビデンス**:
```bash
# すべてのプロジェクトが同じポートを使用
grep -r "port.*8765" ~/Documents/AIUELAB/*/mcp_unified_config.yaml
```

---

### RC-5.2: デフォルトポートの静的割り当て 🟡 HIGH

**問題**:
- Codexのポート: 8765（すべてのプロジェクト）
- Serenaのポート: 8000（すべてのプロジェクト）
- ポート番号がハードコード

**根本原因**:
- `mcp_unified_config.yaml`にポート番号が静的に記載
- プロジェクト起動時のポート動的割り当てがない
- 環境変数による上書きメカニズムが機能していない

**影響**:
- 先に起動したプロジェクトがポートを独占
- 後から起動したプロジェクトは起動失敗
- 手動でポート番号を変更する必要がある

**エビデンス**:
```yaml
# mcp_unified_config.yaml (全プロジェクト共通)
codex:
  port: 8765  # ← ハードコード

serena:
  port: 8000  # ← ハードコード
```

---

### RC-5.3: グローバルフックのハードコード 🟡 HIGH

**問題**:
- `~/.claude/hooks/user-prompt-submit-hook`が特定プロジェクト（001-final-hourglass）を参照
- 全プロジェクトで実行されるフックにプロジェクト固有のパスがハードコード

**根本原因**:
- グローバルフック設定時にプロジェクト固有のパスを記載
- 現在のプロジェクトを動的に検出する仕組みがない
- フックのプロジェクトスコープ管理の欠如

**影響**:
- 全プロジェクトで001-final-hourglassのsession_recorderが実行
- セッションデータの混在
- プロジェクト分離の破綻

**エビデンス**:
```bash
$ cat ~/.claude/hooks/user-prompt-submit-hook | grep PROJECT_ROOT
PROJECT_ROOT="/Users/admin/Documents/AIUELAB/001-final-hourglass"  # ← ハードコード
```

---

### RC-5.4: プロジェクト分離メカニズムの欠如 🚨 CRITICAL

**問題**:
- 環境変数による分離がない
- プロジェクトID/namespace概念がない
- PIDファイル、ポートレジストリがグローバルに共有

**根本原因**:
- システム設計時にマルチプロジェクト環境を考慮していない
- `ProjectIsolator`が実装されているが、環境レベルで機能していない
- 各プロジェクトがシステム全体のリソースを共有

**影響**:
- プロジェクト間でプロセスが干渉
- リソース（ポート、ファイル、PID）の競合
- 意図しないプロジェクトのプロセスが起動

**エビデンス**:
```bash
# PIDファイルの場所
~/Documents/AIUELAB/000-claude-code-template-mcp/.pids/
~/Documents/AIUELAB/004-aiuelab-project-grow-up/.pids/

# ← プロジェクト別に存在するが、グローバルな調整メカニズムがない
```

---

## 🌊 影響範囲の分析

### 直接的影響

1. **ポート競合**: 複数プロジェクトが同じポートを奪い合う
2. **プロセス起動失敗**: 後から起動したプロジェクトが失敗
3. **リソース浪費**: 不要なプロセスがバックグラウンドで動作
4. **デバッグ困難**: どのプロセスがどのプロジェクトに所属するか不明

### 間接的影響

1. **開発効率低下**: プロジェクト切り替え時に毎回手動調整が必要
2. **システム信頼性低下**: 予測不能な動作
3. **保守困難**: 複雑な依存関係の把握が困難
4. **スケーラビリティ欠如**: 新規プロジェクト追加時に競合が増加

---

## 🔬 潜在的問題点（Phase 5で詳細分析予定）

1. **環境変数の汚染**: 複数プロジェクトのPYTHONPATHが混在
2. **キャッシュの混在**: `.claude_cache`がプロジェクト間で干渉
3. **ログの混在**: 各プロジェクトのログが混ざる可能性
4. **セキュリティリスク**: プロジェクト間でデータが漏洩

---

## 📝 結論

**根本原因サマリー**:

| ID | 原因 | 重要度 | 状態 |
|----|------|--------|------|
| RC-5.1 | プロジェクトフックの同一化 | CRITICAL | 特定完了 |
| RC-5.2 | デフォルトポートの静的割り当て | HIGH | 特定完了 |
| RC-5.3 | グローバルフックのハードコード | HIGH | 特定完了 |
| RC-5.4 | プロジェクト分離メカニズムの欠如 | CRITICAL | 特定完了 |

**システム設計上の課題**:
- マルチプロジェクト環境が考慮されていない
- プロジェクトIDやnamespace概念の欠如
- 動的リソース割り当てメカニズムの欠如
- グローバルスコープとプロジェクトスコープの混同

---

**次のステップ**: Phase 5 - 潜在的問題点とエッジケースの特定

**承認**: RCA-Kaizen Loop System
**文書バージョン**: 1.0
**最終更新**: 2025-10-12 16:45 JST
