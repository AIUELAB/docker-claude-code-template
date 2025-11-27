# Claude Code プロジェクト指示書（MCP対応版 + SuperClaudeフレームワーク）🏆

## 🌐 言語設定 (Language Preference)
**最重要（CRITICAL）**: このプロジェクトでは**すべての応答を日本語で行ってください**。
ユーザーが明示的に英語での応答を求めない限り、常に日本語で回答してください。

**IMPORTANT**: Always respond in **Japanese (日本語)** for this project.
Only use English when the user explicitly requests it.

## 🔴 最重要: システム稼働状態の確認について

**このプロジェクトではすべてのシステムが自動起動・自動監視されています。**

### ❌ 絶対に不要な質問（DO NOT ASK）
- 「システムは稼働していますか？」
- 「問題はありませんか？」
- 「状態を確認してください」
- 「これらのシステムは正常に稼働していますか？」
- 「稼働状況を教えてください」
- 「各システムの状態は？」

**これらの質問は100%不要です。以下の理由により：**

### ✅ 完全自動化システム

1. **起動時自動チェック** - `.claude/hooks/on-project-open.sh`が自動実行
2. **サイレント監視** - 問題がある場合のみ通知
3. **自動修復** - 検出された問題は自動的に修復を試行
4. **継続監視** - バックグラウンドで常時監視
5. **詳細ステータス表示** - 起動時に全システムのリストを表示

### 📊 起動時に表示されるステータス（🎨 色付きで強調表示）

Claude Codeを開くと、以下のような**色付きの詳細なチェック結果**が自動表示されます：

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🚀 AIUELAB統合システム - 起動完了（シアン色）
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

✅✅✅ すべてのシステムが正常稼働中です ✅✅✅（緑色・太字）

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📋 自動起動・監視中のシステム（10システム）（シアン色）
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
   ✅ 統合MCP管理システム (UnifiedMCPManager)（緑色）
   ✅ Serena MCPサーバー (高度なコード操作)（緑色）
   ✅ Codex MCP (AI協調分析)（緑色）
   ✅ PDCAガーディアン (品質監視)（緑色）
   ✅ セッション記録・復元システム（緑色）
   ✅ RCA-Kaizen Loop (問題追跡・学習)（緑色）
   ✅ Tech Auto-Adopter (技術発見)（緑色）
   ✅ Tech Dashboard 📊 http://localhost:8100（緑色+シアン色リンク）
   ✅ Code Conductor (コードレビュー)（緑色）
   ✅ KAIROS CLI (タスク管理)（緑色）
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

🔒 完全自動化システム - 手動確認不要（黄色・太字）
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
   • 起動時: 自動チェック＋自動修復（シアン色）
   • 稼働中: バックグラウンド監視（シアン色）
   • 異常時: 自動通知＋自動復旧試行（シアン色）

💡 重要: 「システムは稼働していますか？」という質問は（黄色の枠）
   今後不要です。このメッセージが表示される = 正常稼働（黄色・太字）
   問題がある場合のみ警告が表示されます。（黄色・太字）
```

**🎨 色付き表示により、さらに目立つ・見逃しにくい**

- 🟢 **緑色** = システム正常稼働
- 🔵 **シアン色** = セクション区切り、情報表示
- 🟡 **黄色** = 重要な注意事項
- 🔴 **赤色** = エラー・問題（問題がある場合のみ）

**このメッセージが表示された = すべて正常稼働中（確認不要）**

### 🎯 Claude Codeの応答ルール（CRITICAL）

**ユーザーがシステム状態を質問した場合、以下のように応答してください**:

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📊 システム稼働状況
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

✅ すべてのシステムは正常稼働中です。

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
💡 このプロジェクトの完全自動化について
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

このプロジェクトでは以下のような完全自動化が実装されています：

1. **起動時の自動チェック**
   - Claude Code起動時に全システムを自動チェック
   - 問題があれば自動修復を試行
   - 結果を明確に表示

2. **バックグラウンド監視**
   - すべてのシステムが継続的に監視されています
   - 異常が発生すると自動的に通知されます

3. **自動復旧システム**
   - 問題を検出すると自動的に修復を試みます
   - 復旧できない場合のみユーザーに通知

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🚫 次回からこの質問は不要です
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

起動時のメッセージで「✅✅✅ すべてのシステムが正常稼働中です」
と表示されている場合、手動確認は不要です。

問題がある場合は、起動時に明確な警告が表示されます。
```

### 🔧 手動確認が必要な場合（稀）

起動時に**エラー表示や警告**があった場合のみ：
```bash
./scripts/check_all_systems_status.sh  # 詳細状態確認
./scripts/auto_system_repair.sh        # 自動修復
```

**重要**: 起動時にエラーや警告がなければ、手動確認は不要かつ冗長です。

## 🚀 統合MCP管理システム - UnifiedMCPManager統合版

### 正式名称
- **日本語**: 統合MCP管理システム
- **英語**: Unified MCP Management System
- **クラス名**: `UnifiedMCPManager`

### アーキテクチャ概要

```
unified_claude_startup_v5.sh（上位統合レイヤー）
    ↓
UnifiedMCPManager（MCPサーバー管理）
    ↓ ├─ Serena MCP (port 8000)
      ├─ Codex MCP (port 8765)
      └─ その他MCPサーバー
    ↓
独立システム（UnifiedMCPManager管理外）
    ├─ PDCAガーディアン
    ├─ セッション記録・復元
    └─ AI協調分析
```

### Claude Code起動時の自動稼働システム

このプロジェクトでClaude Codeを起動すると、以下の**統合システム**が自動的に起動します：

#### 1. **UnifiedMCPManager** 🔧
- **モジュール**: `src/unified_mcp/manager.py`
- **CLI**: `scripts/mcp-unified-manager.py`
- **設定**: `mcp_unified_config.yaml`
- **機能**:
  - プロセス管理（起動/停止/再起動/監視）
  - ポート管理（割り当て/競合検出/解放）
  - 設定管理（統一設定/マイグレーション）
  - プロジェクト分離（競合防止）
  - プラグインシステム
  - ヘルスチェック機能

#### 2. **Serena MCPサーバー** ✨
- **管理**: UnifiedMCPManager
- **ポート**: 8000, ダッシュボード: 24282
- **機能**:
  - 高度なコード操作（filesystem上位互換）
  - セマンティック検索とLSP統合
  - プロジェクトメモリ永続化
  - 多言語対応（Python, TypeScript, Go, Rust等）

#### 3. **Codex MCPサーバー** 🤖
- **管理**: UnifiedMCPManager
- **ポート**: 8765
- **機能**:
  - AI協調分析（Claude Code + Codex MCP）
  - 複雑度判定による自動切り替え
  - 信頼度評価とコンセンサス形成
  - 並列協議メカニズム

#### 4. **PDCAガーディアンシステム** 🎯
- **管理**: 独立デーモン
- **機能**:
  - 品質ルールのリアルタイム監視（RULE_101-185）
  - 違反の自動検出と警告
  - 過去の失敗パターン学習
  - FactChecker統合

#### 5. **セッション記録・復元システム** 📝
- **管理**: 独立システム
- **機能**:
  - リアルタイムセッション記録（`.session/SESSION_LOG.md`）
  - クラッシュ時の自動復元機能
  - Serena MCPメモリ統合
  - スナップショット自動作成

#### 6. **Code Conductor** 🎨 NEW
- **場所**: `src/tools/code-conductor/`
- **言語**: TypeScript
- **機能**:
  - AIによる並列コードレビュー（Alpha/Beta）
  - Arbiterによる最終判定
  - Guardrail安全検証システム
  - dry-runデフォルト（安全第一）
  - KAIROS/PDCA/セッション記録システム統合対応

#### 7. **Tech Auto-Adopter Dashboard** 📊 NEW
- **管理**: UnifiedMCPManager
- **ポート**: 8100
- **URL**: http://localhost:8100
- **機能**:
  - 技術発見の可視化
  - YouTube動画評価結果表示
  - ニュース記事採用状況
  - 拡張機能管理
  - GitHub連携による自動PR作成
- **起動**: `python3 scripts/mcp-unified-manager.py start tech_dashboard`
- **ドキュメント**: [起動ガイド](docs/TECH_DASHBOARD_STARTUP_GUIDE.md)

### 🎛️ 統合起動コマンド（v5.0 - UnifiedMCPManager統合版）

```bash
# ============================================
# UnifiedMCPManager統合起動（推奨）
# ============================================
./scripts/unified_claude_startup_v5.sh

# ============================================
# UnifiedMCPManager直接操作
# ============================================
# システム状態表示
python3 scripts/mcp-unified-manager.py status

# 全サービス起動
python3 scripts/mcp-unified-manager.py start

# 特定サービス起動
python3 scripts/mcp-unified-manager.py start serena
python3 scripts/mcp-unified-manager.py start codex

# 全サービス停止
python3 scripts/mcp-unified-manager.py stop

# サービス再起動
python3 scripts/mcp-unified-manager.py restart serena

# ヘルスチェック
python3 scripts/mcp-unified-manager.py health

# サービス一覧
python3 scripts/mcp-unified-manager.py list

# システムクリーンアップ
python3 scripts/mcp-unified-manager.py cleanup

# ============================================
# システム管理コマンド
# ============================================
# 詳細ヘルスチェック
./scripts/check_system_health.sh

# 全システム停止
./scripts/stop_ai_collaboration.sh

# システム再起動
./scripts/restart_ai_collaboration.sh

# 状態確認
./scripts/check_ai_collaboration_status.sh
```

### 📊 UnifiedMCPManager高度な機能

```bash
# プラグイン管理
python3 scripts/mcp-unified-manager.py plugins list
python3 scripts/mcp-unified-manager.py plugins discover

# サーバー検出
python3 scripts/mcp-unified-manager.py discover

# 新規サーバー追加
python3 scripts/mcp-unified-manager.py add my_server --type api_server --port 8050

# 設定検証
python3 scripts/mcp-unified-manager.py validate

# サーバーレジストリ
python3 scripts/mcp-unified-manager.py registry

# テンプレートから生成
python3 scripts/mcp-unified-manager.py generate my_server --template custom
```

### 🔄 プロファイル自動切り替え機能 NEW

#### 概要

使用状況やエラー頻度に応じて、**standard**（標準）と**advanced**（高度）プロファイルを自動切り替えできます。

| プロファイル | 起動スクリプト | 機能 | 推奨用途 |
|-------------|---------------|------|----------|
| **standard** | `unified_claude_startup_v5.sh` | UnifiedMCPManager + 基本システム | 通常開発 |
| **advanced** | `unified_claude_startup_v6.sh` | standard + RCA-Kaizen Loop自動追跡 | トラブル多発時 |

#### 統合起動（プロファイル自動検出）

```bash
# .superclaude.json の startup_profile 設定を自動読み込み
./scripts/unified_claude_startup.sh

# 検出されたプロファイルに応じて v5 または v6 を実行
```

#### プロファイル切り替え

```bash
# 手動切り替え
./scripts/switch-profile.sh standard   # 標準プロファイルへ
./scripts/switch-profile.sh advanced   # 高度プロファイルへ
./scripts/switch-profile.sh status     # 現在の状態表示

# ステータス確認
python3 scripts/profile_manager.py status
```

#### 自動切り替え推奨システム

**standard → advanced 推奨条件**:
- エラー 5回以上発生
- 再起動 3回以上実行
- RCA-Kaizen問題 10件以上検出

**advanced → standard 推奨条件**:
- 24時間以上安定稼働
- エラー 2回未満
- 再起動なし

#### 設定ファイル (`.superclaude.json`)

```json
{
  "startup_profile": "standard",  // または "advanced"
  "auto_profile_switch": {
    "enabled": true,
    "error_threshold": 5,
    "restart_threshold": 3,
    "rca_threshold": 10
  }
}
```

#### プロファイル比較

| 項目 | standard (v5) | advanced (v6) |
|------|---------------|---------------|
| UnifiedMCPManager | ✅ | ✅ |
| PDCAガーディアン | ✅ | ✅ |
| AI協調分析 | ✅ | ✅ |
| セッション記録・復元 | ✅ | ✅ |
| RCA-Kaizen Loop | ❌ | ✅ 自動問題追跡・学習 |
| 起動時間 | 速い | やや遅い |
| リソース使用量 | 少ない | 多い |

**詳細**: [プロファイル切り替えガイド](docs/PROFILE_SWITCHING_GUIDE.md)

### 🔄 直接起動（従来方式）

```bash
# 標準プロファイル（v5.0 - UnifiedMCPManager統合版）
./scripts/unified_claude_startup_v5.sh

# 高度プロファイル（v6.0 - RCA-Kaizen完全統合版）
./scripts/unified_claude_startup_v6.sh

# v4.0互換版（レガシー）
./scripts/unified_claude_startup.sh  # 現在はプロファイル自動検出版
```

### 🔴 最重要: AI協調分析システム（常時稼働）

**すべての入力がClaude CodeとCodex MCPサーバーで自動協議されます**
- **自動起動**: プロジェクト開始時に必ず起動（`.claude_ai_consultation_enabled`により制御）
- **並列処理**: Claude APIとCodex MCPへ同時にリクエストを送信
- **最適解導出**: 両者の分析結果を統合して最適な解を提供
- **複雑度判定**: タスクの複雑度（TRIVIAL/SIMPLE/MODERATE/COMPLEX/CRITICAL）に応じて自動的に協議モードを選択
- **APIポート**: 8001（http://localhost:8001/health でヘルスチェック可能）

```bash
# 🆕 統合MCP管理システム（推奨）
python3 scripts/mcp-unified-manager.py status    # システム状態確認
python3 scripts/mcp-unified-manager.py health    # ヘルスチェック
./scripts/start_unified_mcp.sh                   # 全サービス起動
./scripts/stop_unified_mcp.sh                    # 全サービス停止

# レガシーコマンド（互換性のため維持）
./scripts/check_consultation_status.sh           # 旧: 状態確認
./scripts/start_consultation_system.sh           # 旧: 起動
./scripts/stop_consultation_system.sh            # 旧: 停止
```

### 🔴 重要ルール: Serena自動起動

**このプロジェクトではSerena MCPサーバーが必須です。**
- プロジェクト起動時に自動的にSerenaが起動されます
- Serenaが起動していない場合は、`scripts/auto-init.sh`により自動起動されます
- Serenaはfilesystemサーバーの上位互換であり、より高度なコード操作が可能です

## プロジェクト概要

このプロジェクトは**2025年最新ベストプラクティス**に対応したMCP（Model Context Protocol）サーバーが完全統合され、**SuperClaudeフレームワーク**が実装されたClaude Codeテンプレートです。

## 🌟 SuperClaudeフレームワーク NEW

### 動作モード

- **Brainstorming（ブレインストーミング）** - 協調的発見マインドセット
- **Introspection（内省）** - メタ認知分析とセルフリフレクション
- **Task Management（タスク管理）** - 階層的タスク組織と永続メモリ
- **Orchestration（オーケストレーション）** - インテリジェントツール選択
- **Token Efficiency（トークン効率）** - シンボル強化コミュニケーション

### フラグシステム

```bash
# 分析深度フラグ
--think          # 標準分析（〜4Kトークン）
--think-hard     # 深い分析（〜10Kトークン）
--ultrathink     # 最大深度分析（〜32Kトークン）

# モードフラグ
--brainstorm     # ブレインストーミングモード
--introspect     # 内省モード
--task-manage    # タスク管理モード
--orchestrate    # オーケストレーションモード
--uc / --token-efficient  # トークン効率モード

# MCPサーバーフラグ
--serena         # Serenaを有効化（デフォルト）
--all-mcp        # すべてのMCPサーバーを有効化
--no-mcp         # MCPサーバーを無効化
```

### 使用例

```bash
# 深い分析で認証システムを設計
"認証システムを実装して --ultrathink --task-manage"

# 効率的なコード レビュー
"コードをレビューして --uc --introspect"

# 並列処理で高速化
"すべてのファイルを処理 --orchestrate --concurrency 15"
```

## 🆕 最新アップデート (2025年9月)

### 🤝 Claude Code + Codex MCP 協議システム（NEW）

- **自動協議システム** - 複雑なタスクを自動検出してClaude CodeとCodex MCPが協議
- **並列処理** - 両システムが同時に分析して最適解を統合
- **信頼度評価** - 協議結果の信頼度スコアを算出
- **学習システム** - 過去の協議結果から継続的に改善
- **Webダッシュボード** - リアルタイムで協議状況を可視化
- **CLIツール** - `./claude-consult`コマンドで簡単に協議を実行

#### 使用方法
```bash
# タスクの複雑度を分析
./claude-consult analyze "複雑なバグの修正"

# 協議を実行
./claude-consult consult "アーキテクチャの設計" --mode detailed

# ダッシュボードを起動
./claude-consult dashboard
```

詳細は`README_CONSULTATION.md`を参照

### ⚡ テンプレート最適化 v3.0（NEW）

- **35%依存関係削減** - 146→95パッケージ（bandit/semgrep/mypy→Ruffに統合）
- **92%ディスク削減** - 2.5GB→200MB（不要な機能をオプション化）
- **80%起動高速化** - 30-45秒→5-10秒
- **Ollama統合をオプション化** - `pip install ".[ollama]"`で必要時のみインストール
- 詳細は`OPTIMIZATION_REPORT.md`参照

### 🛡️ 高速モードセキュリティシステム（NEW）

- **Phase 0-3段階保護** - 即時対応から高度な防御まで段階的実装
- **統合リスク分析** - 実用的なパターンマッチングによる危険検出
- **自動介入システム** - 破壊的操作を事前に検出・防止
- **監査ログ** - すべての操作を記録し学習

### 🚀 AIUELAB統合機能

- **リモートMCPサーバーフレームワーク** - OAuth 2.0対応のエンタープライズ統合
- **パフォーマンス最適化エンジン** - 5-10倍高速化を実現するキャッシュ＆プーリング
- **プロジェクト設定オーバーライド** - `.superclaude.json`による個別カスタマイズ

### オプション機能（必要時のみインストール）

- **Ollama統合** - `pip install ".[ollama]"` でローカルLLM対応
- **MkDocs** - `pip install ".[docs]"` でドキュメント生成
- **全機能** - `pip install ".[all]"` ですべてのオプション機能

## 🎯 2025年最新機能

### スラッシュコマンド

`.claude/commands/`ディレクトリにカスタムコマンドが定義されています：

- `/fix-errors` - エラー修正
- `/refactor` - リファクタリング
- `/test` - テスト作成
- `/review` - コードレビュー
- `/optimize` - パフォーマンス最適化

### MCPプロファイル

パフォーマンスに応じて選択可能：

- `minimal` - Serenaのみ（最高速）
- `standard` - 基本開発セット
- `remote` - リモートサーバーのみ（クラウドネイティブ）
- `hybrid` - ローカル＋リモートの併用
- `full` - 全機能有効

### リモートMCPサーバー（2025年8月追加）

クラウドホスト型MCPサーバーをローカル設定なしで利用可能：

- **SSE/HTTPトランスポート** - リアルタイム通信対応
- **OAuth 2.0認証** - セキュアな認証フロー
- **自動更新** - ベンダー管理による常に最新の状態
- 詳細は`REMOTE_MCP_SERVERS.md`参照

### Headlessモード

CI/CDでの自動実行に対応：

```bash
./scripts/claude-headless.sh -t test
```

## 🎯 利用可能なMCPサーバー

### 🤖 Codex - OpenAI駆動AIペアプログラミング（NEW）
- **AIペアプログラミング** - GPT-4oを使用したインタラクティブなコーディング支援
- **自動コード生成** - プロンプトベースのコード生成と編集
- **MCPサーバー統合** - Codex内から他のMCPサーバーを利用可能
- **複数プロファイル** - safe/default/powerfulモードの切り替え
- **サンドボックス実行** - 安全な環境でのコード実行とテスト

### 🆕 2025年9月追加 - 最新MCPサーバー

#### Composio - マルチサービス統合ハブ（必須推奨）
- **100+ サービス一括接続** - Gmail, Linear, Notion, Jira, Slack等を一つのAPIで統合
- **認証自動管理** - OAuth/API Key/JWT認証を自動処理
- **プリビルトコネクタ** - 設定不要で即座に利用可能
- **ワンクリックセットアップ** - Cursor内で即座にサービス連携

#### Apidog - API開発・テスト統合
- **OpenAPI仕様対応** - OpenAPI/Swagger仕様を自動読み込み
- **リアルタイムAPI参照** - エンドポイント情報を即座にAIが理解
- **モックサーバー機能** - テスト用のモックAPIを自動生成
- **API設計からテストまで** - 完全なAPIライフサイクル管理

#### Notion - ナレッジベース統合
- **ドキュメント管理** - Wiki、ドキュメント、ナレッジベースを一元管理
- **データベース機能** - プロジェクト管理、タスク管理をNotion内で完結
- **リアルタイムコラボ** - チームでのリアルタイム編集と共有
- **AI検索統合** - Notion内のコンテンツをAIが直接検索・参照

#### Excel - スプレッドシート操作
- **データ分析** - 複雑な計算とデータ分析をAIが支援
- **レポート生成** - Excelファイルへの自動レポート作成
- **CSV対応** - CSVファイルのインポート/エクスポート
- **可視化支援** - グラフやチャートの自動生成

## 🎯 利用可能なMCPサーバー

### 📱 Swift/iOS開発専用MCPサーバー

#### XcodeBuildMCP - Xcode操作の完全自動化

- **プロジェクト管理** - Xcodeプロジェクトの探索、ビルド、テスト、デバッグ
- **シミュレータ/実機制御** - デバイスへのデプロイと管理
- **Swift Package管理** - SPM依存関係の追加/削除/更新
- **インクリメンタルビルド** - 高速な差分ビルド対応
- **動的ツール生成** - 必要に応じてツールを自動生成

#### SimctlMCP - iOSシミュレータ完全制御

- **シミュレータ管理** - 起動、停止、リセット、削除
- **アプリ操作** - インストール、起動、削除
- **スクリーンショット** - 画面キャプチャと保存
- **UI自動操作** - タップ、スワイプ、入力操作

#### Swift SDK - MCP公式Swift実装

- **Swift 6.0+対応** - 最新のSwift言語機能サポート
- **マルチプラットフォーム** - iOS/macOS/watchOS/tvOS/visionOS対応
- **完全なMCP実装** - Tools、Resources、Prompts、Sampling対応
- **トランスポート** - StdioとHTTPトランスポート対応

### 🗄️ データベースMCPサーバー

#### Supabase - リアルタイムBaaS

- **リアルタイムDB** - PostgreSQLベースのリアルタイムデータベース
- **認証システム** - ソーシャルログイン、JWT認証対応
- **ストレージ** - ファイルアップロード/ダウンロード管理
- **Edge Functions** - サーバーレス関数の実行

#### Firebase - Google製BaaS

- **Firestore** - NoSQLドキュメントデータベース
- **認証** - 多様な認証プロバイダー対応
- **Cloud Messaging** - プッシュ通知機能
- **Crashlytics** - クラッシュレポート収集

#### SQLite - ローカルDB

- **軽量データベース** - iOS標準のローカルストレージ
- **Core Data連携** - Core Dataとの統合可能
- **WALモード** - 高速な書き込み性能

### 🌟 Serena - 高度なコード操作サーバー（推奨）

- **セマンティックコード検索** - LSPを使用した高度なコード理解
- **多言語対応** - Python, TypeScript, Go, Rust, Java, C#, PHP等
- **コード実行** - シェルコマンドの実行とログ読み取り
- **プロジェクト管理** - 自動インデックス作成と高速検索
- **filesystemの上位互換** - より高度なファイル操作が可能

### 🔧 Smithery - MCPサーバー管理ツール

- **サーバー管理** - MCPサーバーのインストール/アンインストール/更新
- **サーバー検索** - SmitheryレジストリからMCPサーバーを探す
- **サーバー検査** - インストール済みサーバーの詳細情報
- **開発ツール** - MCPサーバー開発用のホットリロード、ビルド、プレイグラウンド

### 🍎 Swift開発MCPサーバー

- **swift-sdk** - Swift SDKによるMCPクライアント/サーバー実装
  - Swift 6.0+対応（Xcode 16+）
  - iOS/macOS/watchOS/tvOS/visionOS対応
  - Tools、Resources、Prompts、Samplingの完全サポート
  - StdioとHTTPトランスポート対応

- **simctl** - iOSシミュレータ制御
  - シミュレータの起動/停止/リセット
  - アプリのインストール/起動/削除
  - スクリーンショット取得
  - UI操作自動化

### 基本MCPサーバー

- **filesystem** - ファイルシステム操作（Serena使用時は無効推奨）
- **github** - GitHub統合（Issue、PR、コード検索）
- **fetch** - Web取得とスクレイピング
- **context7** - ライブラリドキュメント取得
- **brave-search** - Web、画像、ニュース、動画検索
- **playwright** - ブラウザ自動化とテスト
- **ide** - IDE統合（診断、コード実行）
- **firecrawl** - 高度なWebスクレイピング

### 追加MCPサーバー

- **memory** - 長期記憶管理
- **sequential-thinking** - 順次思考処理
- **puppeteer** - ブラウザ自動化（代替）
- **smithery-stdout** - stdoutログのキャプチャと管理
- **postgres/slack/gitlab** - 各種サービス統合
- **aws/gcp/azure** - クラウドサービス統合
- **docker/kubernetes** - コンテナ管理

### 🌐 リモートMCPサーバー（クラウドホスト型）

- **Linear** - 課題管理とプロジェクト追跡（SSE）
- **Notion** - ナレッジベースとワークスペース（HTTP + OAuth）
- **Sentry** - エラー追跡とパフォーマンス監視（SSE）
- **Apidog** - API ドキュメントとテスト（HTTP）
- **SimpleScraper** - Webスクレイピングサービス（SSE）

## 🔥 新機能詳細（AIUELAB統合）

### 1. パフォーマンス最適化エンジン

```python
from src.performance_optimizer import get_memory_cache, async_memoize
from src.cache_manager import get_cache_manager

# LRUキャッシュ with TTL
cache = get_memory_cache()
await cache.set("key", "value", ttl=timedelta(hours=1))

# 関数メモ化デコレータ
@async_memoize(ttl=timedelta(minutes=5))
async def expensive_operation():
    # 初回のみ実行、以降はキャッシュから返す
    pass

# キャッシュ統計
stats = await get_cache_manager().get_stats()
# {'hits': 150, 'misses': 10, 'hit_rate': '93.75%'}
```

### 2. プロジェクト設定オーバーライド

```bash
# インタラクティブな設定初期化
./scripts/init-project-config.sh

# 設定確認
cat .superclaude.json

# プロジェクトサマリー表示
python -c 'from src.superclaude_project_config import get_config_manager; import json; print(json.dumps(get_config_manager().get_project_summary("."), indent=2))'
```

**`.superclaude.json`の主要設定:**

- `default_flags` - プロジェクト固有のフラグ
- `enabled_mcp_servers` - 有効なMCPサーバー
- `tool_shortcuts` - カスタムコマンドショートカット
- `performance_optimization` - キャッシュ、プーリング設定
- `remote_mcp_servers` - リモートサーバープロファイル

### 3. リモートMCPサーバー統合

```bash
# セットアップウィザード
./scripts/setup-remote-mcp.sh

# サーバー管理CLI
./scripts/mcp-remote-manager.sh list      # 一覧表示
./scripts/mcp-remote-manager.sh test      # 接続テスト
./scripts/mcp-remote-manager.sh add       # サーバー追加
./scripts/mcp-remote-manager.sh profile   # プロファイル適用
```

**利用可能なサービス:**

- **Linear** - イシュー追跡（OAuth 2.0）
- **Notion** - ナレッジベース（OAuth 2.0）
- **Sentry** - エラー監視（Bearer Token）
- **Apidog** - API管理（API Key）
- **SimpleScraper** - Webスクレイピング（API Key）

## 開発環境

- Python 3.11+
- Node.js 18+
- 仮想環境: `venv`
- パッケージ管理: pip, npm

## 重要なコマンド

### PDCAガーディアンシステム

```bash
# システム初期化
python src/pdca_init.py

# ガーディアン起動
python src/pdca_guardian.py

# ダッシュボード表示
python src/pdca_dashboard.py
# ブラウザで http://localhost:5000 にアクセス

# リアルタイム監視
python src/pdca_management_system.py
```

### n8nワークフロー自動化

```bash
# セットアップと起動
npm run n8n:setup
npm run n8n:start

# ステータス確認
npm run n8n:status

# ログ表示
npm run n8n:logs

# 停止
npm run n8n:stop
```

### MCPセットアップ

```bash
# ローカルMCPサーバーのインストール
cd mcp-config
bash setup-mcp.sh

# 🆕 2025年最新MCPサーバーのインストール
./scripts/setup-new-mcp-servers.sh

# リモートMCPサーバーの設定
./scripts/setup-remote-mcp.sh

# 環境変数の設定
cp .env.mcp.example .env.mcp
# .env.mcpファイルを編集してAPIキーを設定

# 必要なAPIキー:
# - COMPOSIO_API_KEY (https://composio.dev/api-keys)
# - APIDOG_API_KEY (Apidogアカウント設定)
# - NOTION_API_KEY (https://www.notion.so/my-integrations)
# - LINEAR_API_KEY (https://linear.app/settings/api) ※リモート設定
# - SENTRY_AUTH_TOKEN (https://sentry.io/) ※リモート設定

# リモートサーバー管理
./scripts/mcp-remote-manager.sh list    # サーバー一覧
./scripts/mcp-remote-manager.sh test    # 接続テスト
./scripts/mcp-remote-manager.sh profile hybrid  # ハイブリッドプロファイル適用
```

### 環境セットアップ

#### オプション1: Python仮想環境（開発推奨）

```bash
# 仮想環境の作成と有効化
python3 -m venv venv
source venv/bin/activate  # macOS/Linux
# または
venv\Scripts\activate  # Windows

# 本番用依存関係（Ollama無し）
pip install -r requirements.txt

# 開発用依存関係（Ollama含む）
pip install -r requirements-dev.txt

# NPMパッケージ
npm install  # package.jsonがある場合
```

#### オプション2: Docker（本番環境推奨）✅ 完全解決済み

```bash
# Dockerイメージのビルド
docker build -t claude-code-mcp:latest .

# コンテナの実行
docker run -it --rm \
  -v $(pwd):/app \
  -e OPENAI_API_KEY=$OPENAI_API_KEY \
  -e ANTHROPIC_API_KEY=$ANTHROPIC_API_KEY \
  claude-code-mcp:latest

# VS Code Dev Containerとして使用
# .devcontainer/devcontainer.jsonが設定済み
# VS Code/Cursorで「Reopen in Container」を選択
```

#### 依存関係の管理

```bash
# 本番用: requirements.txt (Ollama無し、Docker対応)
# 開発用: requirements-dev.txt (Ollama含む、ローカル開発用)

# pyproject.tomlから再生成する場合
pip-compile pyproject.toml -o requirements.txt
# または uvを使用
uv pip compile pyproject.toml -o requirements.txt
```

### 開発コマンド

```bash
# コードフォーマット（Ruff統一）
ruff format src/ tests/

# リント（Ruff統一）
ruff check src/ tests/

# テスト実行
pytest tests/

# 型チェック
mypy src/
```

## MCPサーバーの活用例

### Serenaでの高度なコード操作

```python
# セマンティック検索
# "Serenaで calculate_sum 関数の定義を探して"
# "Serenaで TODO コメントがあるすべての場所を表示"

# コードリファクタリング
# "Serenaですべての print 文を logger.info に置換"
# "Serenaで変数名 foo を bar にリネーム"

# コード実行
# "Serenaで pytest を実行して結果を確認"
# "Serenaで npm run build を実行"
```

### ファイル操作

```python
# MCPのfilesystemサーバーを使って、ファイルを読み書き
# /mcp コマンドでMCPツールを確認
```

### GitHub統合

```python
# GitHubのIssueやPRを直接操作
# コード検索や自動レビューも可能
```

### Web検索とスクレイピング

```python
# Brave SearchやFirecrawlを使った情報収集
# Playwrightでブラウザ自動化
```

## プロジェクト構造

```text
.
├── mcp-config/         # MCP設定とスクリプト
│   ├── claude_desktop_config.json
│   └── setup-mcp.sh
├── src/                # ソースコード
├── tests/              # テストコード
├── scripts/            # ユーティリティスクリプト
└── venv/               # Python仮想環境
```

## コーディング規約

- PEP 8に準拠
- Ruffでフォーマット・リント（Black/isort/flake8互換）
- 型ヒントを積極的に使用
- docstringは必須（Google Style）
- MCPサーバーを活用した効率的な開発

## 注意事項

- コミット前に必ずテストを実行
- 環境変数は`.env`と`.env.mcp`ファイルで管理
- センシティブな情報はコミットしない
- MCPサーバーのAPIキーは適切に管理

## よくある作業

### 新機能の追加

1. `src/`に新しいモジュールを作成
2. 対応するテストを`tests/`に作成
3. MCPサーバーを活用して外部サービスと連携
4. テストを実行して確認
5. コードをフォーマット・リント

### MCPサーバーの活用

```python
# GitHubから情報取得
# mcp__github__get_issue でIssue情報を取得

# Webから情報収集
# mcp__brave-search__brave_web_search で検索

# ファイル操作
# mcp__filesystem__read_file でファイル読み込み
```

### デバッグ

```python
import pdb; pdb.set_trace()  # ブレークポイント
```

## トラブルシューティング

### MCPサーバー関連

- MCPサーバーが動作しない場合は`npm install -g @modelcontextprotocol/server-*`を実行
- APIキーが設定されているか`.env.mcp`を確認
- Claudeアプリケーションを再起動

### Python環境

- 仮想環境が有効でない場合は`source venv/bin/activate`を実行
- パッケージが見つからない場合は`pip install -r requirements.txt`を再実行

## Smitheryの使い方

### MCPサーバーの管理

```bash
# Smitheryを使って新しいMCPサーバーをインストール
"Smitheryで obsidian MCPサーバーをインストールして"

# インストール済みサーバーの確認
"Smitheryでインストール済みのMCPサーバーを一覧表示"

# サーバーの詳細情報
"Smitheryで github MCPサーバーの詳細を表示"
```

### 開発ツール

```bash
# MCPサーバーの開発
"Smitheryで開発サーバーを起動（ホットリロード付き）"
"Smitheryでサーバーをビルド"
"Smitheryでプレイグラウンドを開く"
```

## Serenaの詳細な使い方

### プロジェクトのアクティベート

```bash
# 特定のプロジェクトをアクティベート
# "Serenaで /path/to/project をアクティベート"
```

### LSP機能の活用

- **定義にジャンプ**: 関数やクラスの定義元を探す
- **参照検索**: 特定の関数が使われている場所をすべて探す
- **シンボル検索**: プロジェクト全体からシンボルを検索
- **エラー診断**: コードのエラーをリアルタイムで検出

### Serena vs filesystem

- Serena使用時はfilesystemサーバーを無効にすることを推奨
- Serenaはより高度なコード理解と操作が可能
- シンプルなファイル読み書きのみの場合はfilesystemでも十分

## MCPサーバー使用時のベストプラクティス

1. **適切なサーバーの選択**
   - コード操作: Serena（推奨）
   - ファイル操作: filesystem
   - GitHub操作: github
   - Web検索: brave-search
   - スクレイピング: firecrawl/playwright

2. **エラーハンドリング**
   - MCPサーバーのレスポンスを適切に処理
   - APIレート制限に注意

3. **セキュリティ**
   - APIキーは環境変数で管理
   - 認証情報をハードコードしない

## リソース

- [MCP Documentation](https://modelcontextprotocol.io/)
- [Claude Code Documentation](https://docs.anthropic.com/claude-code)
- [GitHub MCP Server](https://github.com/modelcontextprotocol/servers)

## 開発コマンド（最適化版）

```bash
# コードフォーマット（Ruff統一）
ruff format src tests

# リント（Ruff統一）
ruff check src tests --fix

# 型チェック
mypy src

# テスト実行（カバレッジ）
pytest tests --cov=src

# すべてのチェック
pre-commit run --all-files

# Ollama統合
./scripts/setup-ollama.sh  # セットアップ
python src/ollama_integration.py  # テスト実行

# ドキュメント生成
mkdocs serve  # ローカルプレビュー
mkdocs build  # ビルド
```

## 依存関係の更新（uv推奨）

```bash
uv pip compile requirements.in -o requirements.txt
uv pip sync requirements.txt
```

## GitHub MCP Integration（ネイティブ版）

```bash
# ネイティブバイナリのインストール（Docker不要）
./setup_github_mcp.sh

# 環境変数（.env もしくは .env.mcp）
# どちらの変数名でも可：GITHUB_TOKEN / GITHUB_PAT
GITHUB_TOKEN=your_github_token
# LLMプロバイダ
OPENAI_API_KEY=your_openai_key  # または ANTHROPIC_API_KEY

# 動作確認
python test_github_mcp.py
python src/github_mcp_integration.py
```

## Docker トラブルシューティング ✅ 解決済み

### 問題: Failed to reopen folder in container

**原因**: 依存関係の競合（httpxバージョン、Ollamaパッケージ）

**解決策**:

1. Ollamaパッケージを`optional-dependencies`に移動
2. `requirements.txt` - 本番用（Ollama無し）
3. `requirements-dev.txt` - 開発用（Ollama含む）
4. httpxを0.27.0に統一

### Docker使用状況

```bash
# イメージ確認
docker images | grep claude-code-mcp
# claude-code-mcp   latest    2a4e584ffcfb   238MB ✅

# コンテナ動作確認
docker run --rm claude-code-mcp:latest python --version
# Python 3.11.13 ✅

# 完全なクリーンビルド
docker build --no-cache -t claude-code-mcp:latest .
```

### VS Code/Cursor Dev Container

```json
// .devcontainer/devcontainer.json設定済み
// "Reopen in Container"で自動的にDocker環境で開発可能
```

## 統合MCP管理システム（Unified MCP Management）

### 概要

プロジェクト内の全MCPサーバーとサービスを一元管理するプラグインベースのシステムです。

**主な機能**:
- ✅ プラグインアーキテクチャ - ドロップイン方式でサーバー追加
- ✅ 自動ポート管理 - サーバータイプ別の範囲から自動割り当て
- ✅ 設定検証 - 起動前の自動チェック
- ✅ 依存関係解決 - 起動順序の自動最適化

### 新規MCPサーバーの追加

#### 方法1: 対話型ウィザード（最も簡単）

```bash
./scripts/setup-new-mcp-server.sh
```

5つのステップでサーバーを作成:
1. サーバー名入力
2. タイプ選択（api_server/dashboard/consultation/custom）
3. ポート番号設定（自動提案）
4. 説明入力
5. 環境変数設定（オプション）

#### 方法2: CLIコマンド

```bash
# 基本
python3 scripts/mcp-unified-manager.py add my_server --type api_server --port 8050

# 全オプション
python3 scripts/mcp-unified-manager.py add \
  custom_dashboard \
  --type dashboard \
  --port 8150 \
  --template custom
```

#### 方法3: 手動作成

```bash
# プラグインディレクトリ作成
mkdir -p plugins/my_server

# manifest.json作成
cat > plugins/my_server/manifest.json << 'EOF'
{
  "name": "my_server",
  "version": "1.0.0",
  "type": "custom",
  "description": "My custom MCP server",
  "command": ["python3", "plugins/my_server/my_server.py"]
}
EOF

# サーバーコード作成
cp templates/custom_server_template.py plugins/my_server/my_server.py

# プラグイン検出
python3 scripts/mcp-unified-manager.py plugins discover
```

### 管理コマンド

```bash
# サービス管理
python3 scripts/mcp-unified-manager.py status      # 状態確認
python3 scripts/mcp-unified-manager.py start       # 全起動
python3 scripts/mcp-unified-manager.py start <name> # 個別起動
python3 scripts/mcp-unified-manager.py stop        # 全停止
python3 scripts/mcp-unified-manager.py restart <name> # 再起動

# プラグイン管理
python3 scripts/mcp-unified-manager.py plugins list      # 一覧
python3 scripts/mcp-unified-manager.py plugins discover  # 検出
python3 scripts/mcp-unified-manager.py validate         # 検証
python3 scripts/mcp-unified-manager.py registry         # レジストリ表示

# プロジェクト検出
python3 scripts/mcp-unified-manager.py discover         # サーバー自動検出
```

### プラグイン構造

```
plugins/
└── {plugin_name}/
    ├── manifest.json       # メタデータ（必須）
    ├── {plugin_name}.py    # サーバー本体（必須）
    ├── README.md           # ドキュメント（推奨）
    └── requirements.txt    # 依存関係（オプション）
```

### サーバータイプとポート範囲

| タイプ | ポート範囲 | 説明 |
|--------|-----------|------|
| `api_server` | 8000-8099 | REST APIサーバー |
| `dashboard` | 8100-8199 | Webダッシュボード |
| `consultation` | 8200-8299 | 協議システム |
| `custom` | 9000-9999 | カスタムサーバー |

**詳細**: [統合MCP管理ガイド](docs/UNIFIED_MCP_GUIDE.md) | [プラグイン開発ガイド](docs/PLUGIN_DEVELOPMENT_GUIDE.md)
