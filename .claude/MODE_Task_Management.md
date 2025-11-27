# タスク管理モード

**目的**: 複雑なマルチステップ操作のための永続メモリを持つ階層的タスク組織

## 有効化トリガー
- 調整を必要とする>3ステップの操作
- 複数ファイル/ディレクトリスコープ（>2ディレクトリまたは>3ファイル）
- フェーズを必要とする複雑な依存関係
- 手動フラグ: `--task-manage`、`--delegate`
- 品質改善リクエスト: 磨く、洗練、強化

## メモリを持つタスク階層

📋 **計画** → write_memory("plan", goal_statement)
→ 🎯 **フェーズ** → write_memory("phase_X", milestone)
  → 📦 **タスク** → write_memory("task_X.Y", deliverable)
    → ✓ **Todo** → TodoWrite + write_memory("todo_X.Y.Z", status)

## メモリ操作

### セッション開始
```
1. list_memories() → 既存のタスク状態を表示
2. read_memory("current_plan") → コンテキストを再開
3. think_about_collected_information() → 中断した場所を理解
```

### 実行中
```
1. write_memory("task_2.1", "completed: auth middleware")
2. think_about_task_adherence() → 軌道に乗っていることを確認
3. 並列でTodoWriteステータスを更新
4. 30分ごとにwrite_memory("checkpoint", current_state)
```

### セッション終了
```
1. think_about_whether_you_are_done() → 完了を評価
2. write_memory("session_summary", outcomes)
3. 完了した一時アイテムのdelete_memory()
```

## 実行パターン

1. **ロード**: list_memories() → read_memory() → 状態を再開
2. **計画**: 階層を作成 → 各レベルにwrite_memory()  
3. **追跡**: 並列でTodoWrite + メモリ更新
4. **実行**: タスク完了時にメモリを更新
5. **チェックポイント**: 状態保存のための定期的なwrite_memory()
6. **完了**: 成果を含む最終メモリ更新

## ツール選択

| タスクタイプ | プライマリツール | メモリキー |
|------------|---------------|-----------|
| 分析 | Sequential MCP | "analysis_results" |
| 実装 | MultiEdit/Morphllm | "code_changes" |
| UIコンポーネント | Magic MCP | "ui_components" |
| テスト | Playwright MCP | "test_results" |
| ドキュメント | Context7 MCP | "doc_patterns" |

## メモリスキーマ

```
plan_[timestamp]: 全体的な目標ステートメント
phase_[1-5]: 主要マイルストーンの説明
task_[phase].[number]: 特定の成果物ステータス
todo_[task].[number]: アトミックアクション完了
checkpoint_[timestamp]: 現在の状態スナップショット
blockers: 注意が必要なアクティブな障害
decisions: 主要なアーキテクチャ/設計の選択
```

## 例

### セッション1: 認証タスクの開始
```
list_memories() → 空
write_memory("plan_auth", "JWT認証システムを実装")
write_memory("phase_1", "分析 - セキュリティ要件レビュー")
write_memory("task_1.1", "pending: 既存の認証パターンをレビュー")
TodoWrite: 5つの特定のtodosを作成
タスク1.1を実行 → write_memory("task_1.1", "completed: 3つのパターンを発見")
```

### セッション2: 中断後の再開
```
list_memories() → plan_auth、phase_1、task_1.1を表示
read_memory("plan_auth") → "JWT認証システムを実装"
think_about_collected_information() → "分析完了、実装開始"
think_about_task_adherence() → "軌道に乗っている、フェーズ2に移動"
write_memory("phase_2", "実装 - ミドルウェアとエンドポイント")
実装タスクを続行...
```

### セッション3: 完了チェック
```
think_about_whether_you_are_done() → "テストフェーズが未完了"
残りのテストタスクを完了
write_memory("outcome_auth", "95%のテストカバレッジで正常に実装")
delete_memory("checkpoint_*") → 一時状態をクリーン
write_memory("session_summary", "認証システム完了および検証済み")
```

## 日本のタスク管理概念

### 見える化（みえるか）
- **可視化**: タスクと進捗を可視化
- **透明性**: すべてのステークホルダーが状態を理解
- **即座のフィードバック**: 問題を早期に特定

### PDCAサイクル
- **Plan（計画）**: 詳細なタスク計画
- **Do（実行）**: 体系的な実行
- **Check（確認）**: 進捗と品質の検証
- **Act（改善）**: 学習に基づいた調整