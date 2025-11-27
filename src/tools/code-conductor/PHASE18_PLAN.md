# Phase 18 実装計画書

**フェーズ**: UI高度機能実装
**開始日時**: 2025-10-31 09:30
**ステータス**: 計画策定完了、実装待機中

---

## 現在の実装状況

### ✅ 完成済み（Phase 15-17）

#### サーバーサイド (Fastify + TypeScript)
- ✅ `/health` - ヘルスチェック
- ✅ `/api/logs` - ログ一覧取得
- ✅ `/api/logs/:id` - ログ詳細取得（未使用）
- ✅ `/api/stats` - 統計情報取得
- ✅ `/api/stream` - SSEリアルタイム更新

#### クライアントサイド (Vite + React + TypeScript)
- ✅ `App.tsx` - メインレイアウト、Header、Footer
- ✅ `LogList.tsx` - ログ一覧表示（基本）
- ✅ `useLogList.tsx` - ログ取得Hook
- ✅ `useStats.tsx` - 統計取得Hook
- ✅ `useSSE.tsx` - SSE接続Hook

#### 型定義
- ✅ `ConductorResult` - 完全なログ構造
- ✅ `LogEntry` - 一覧表示用簡易型
- ✅ `Stats` - 統計情報型

---

## Phase 18 実装タスク

### 18-1: ログ詳細モーダル実装 ⏳

**目的**: Alpha/Betaレビュー、Arbiter判定、Guardrailチェックを表示

#### 新規コンポーネント
1. **`LogDetailModal.tsx`**
   - モーダルダイアログ
   - タブ切り替え（レビュー/Arbiter/Guardrail/メタデータ）
   - 閉じるボタン、オーバーレイクリック

2. **`ReviewPanel.tsx`**
   - Alpha/Betaレビュー表示
   - 提案リスト（severity別色分け）
   - confidence表示

3. **`ArbiterPanel.tsx`**
   - 判定結果（full/partial/none consensus）
   - 共通提案/対立提案/独自提案
   - 推奨事項

4. **`GuardrailPanel.tsx`**
   - チェック結果リスト
   - リスクスコア（0-1をパーセント表示）
   - 合格/不合格バッジ

#### API拡張
- ✅ `GET /api/logs/:id` - 既に実装済み（Phase 15-2）
- 動作確認のみ必要

#### 推定工数
- コンポーネント作成: 2-3時間
- スタイリング: 1時間
- テスト: 30分

---

### 18-2: フィルタリング機能実装 ⏳

**目的**: ステータス、コンセンサス、適用状態による絞り込み

#### 新規コンポーネント
1. **`FilterBar.tsx`**
   - ドロップダウン: Status (All/Success/Error/Skipped)
   - ドロップダウン: Consensus (All/Full/Partial/None)
   - ドロップダウン: Applied (All/Applied/Not Applied)
   - リセットボタン

2. **`FilterContext.tsx`**
   - フィルター状態管理
   - useReducer or useState
   - フィルター適用ロジック

#### 実装方針
- クライアントサイドフィルタリング（APIは変更なし）
- `data.logs.filter()` でリアルタイム絞り込み
- URL Query Params での状態保持（オプション）

#### 推定工数
- コンポーネント作成: 1-2時間
- ロジック実装: 1時間
- テスト: 30分

---

### 18-3: ソート機能実装 ⏳

**目的**: タイムスタンプ、実行時間、ファイルパス順のソート

#### 新規コンポーネント
1. **`SortControls.tsx`**
   - ドロップダウン: Sort By (Timestamp/ExecutionTime/FilePath)
   - ドロップダウン: Order (Asc/Desc)

2. **ソートロジック**
   - `Array.prototype.sort()` の活用
   - 複数ソートキーの対応

#### 実装方針
- テーブルヘッダーにソートアイコン（▲▼）
- クリックでソート切り替え
- FilterContextと統合

#### 推定工数
- コンポーネント作成: 1時間
- ロジック実装: 1時間
- テスト: 30分

---

### 18-4: SSEリアルタイム更新確認 ⏳

**目的**: 新規ログファイル作成時の自動UI反映

#### 確認項目
1. **SSE接続確認**
   - `useSSE` Hookの動作確認
   - 接続ステータスインジケーター

2. **新規ログ追加テスト**
   - 手動でログファイル作成
   - UIに自動反映されるか確認
   - リストが先頭に追加されるか

3. **エラーハンドリング**
   - SSE切断時の再接続
   - エラーメッセージ表示

#### 実装方針
- `useSSE` Hookを `useLogList` と連携
- イベント受信時に `queryClient.invalidateQueries()` 実行
- トースト通知（オプション）

#### 推定工数
- 動作確認: 30分
- 修正（必要な場合）: 1時間

---

## 技術スタック

### フロントエンド
- **React 18** - UIライブラリ
- **TypeScript** - 型安全性
- **TanStack Query (React Query)** - データ取得・キャッシング
- **Tailwind CSS** - スタイリング
- **Vite** - ビルドツール

### バックエンド
- **Fastify** - Webフレームワーク
- **TypeScript** - 型安全性
- **Node.js** - ランタイム
- **tsx** - TypeScript実行

### 開発ツール
- **ESLint** - リント
- **Prettier** - フォーマット

---

## ファイル構造（Phase 18完了後）

```
client/
├── src/
│   ├── components/
│   │   ├── LogList.tsx (既存)
│   │   ├── LogDetailModal.tsx (新規)
│   │   ├── ReviewPanel.tsx (新規)
│   │   ├── ArbiterPanel.tsx (新規)
│   │   ├── GuardrailPanel.tsx (新規)
│   │   ├── FilterBar.tsx (新規)
│   │   └── SortControls.tsx (新規)
│   ├── hooks/
│   │   ├── useLogList.tsx (既存)
│   │   ├── useStats.tsx (既存)
│   │   ├── useSSE.tsx (既存)
│   │   ├── useLogDetail.tsx (新規)
│   │   └── useFilters.tsx (新規)
│   ├── lib/
│   │   ├── types.ts (既存)
│   │   ├── utils.ts (既存)
│   │   └── api.ts (既存)
│   └── App.tsx (既存)
```

---

## 実装優先順位

### P0: 必須（Phase 18コア機能）
1. ログ詳細モーダル
2. フィルタリング機能
3. ソート機能

### P1: 推奨（ユーザビリティ向上）
4. SSEリアルタイム更新確認
5. トースト通知
6. ローディング状態の改善

### P2: オプション（将来実装）
7. ダークモード
8. エクスポート機能（JSON/CSV）
9. ログ検索機能
10. ページネーション

---

## 成功基準

### Phase 18-1: ログ詳細モーダル
- [ ] ログ行クリックでモーダル表示
- [ ] Alpha/Betaレビュー内容を表示
- [ ] Arbiter判定を表示
- [ ] Guardrailチェック結果を表示
- [ ] モーダル外クリックで閉じる

### Phase 18-2: フィルタリング
- [ ] ステータスでフィルター可能
- [ ] コンセンサスレベルでフィルター可能
- [ ] 適用状態でフィルター可能
- [ ] リセットボタンで全解除

### Phase 18-3: ソート
- [ ] タイムスタンプでソート
- [ ] 実行時間でソート
- [ ] ファイルパスでソート
- [ ] 昇順/降順切り替え

### Phase 18-4: SSEリアルタイム更新
- [ ] 新規ログ作成時に自動反映
- [ ] 接続ステータス正確表示
- [ ] エラー時の適切なフィードバック

---

## 既知の課題

### 軽微な問題
1. **ログ読み込み件数の差異**
   - 現象: 5件のJSONファイルが存在するが、APIは4件のみ返す
   - 影響度: 低
   - 対応: Phase 18で調査

2. **consensusLevel値の解析**
   - 現象: すべて`"none"`と表示される
   - 影響度: 低（表示のみ）
   - 対応: LogReaderロジック確認

---

## 次のステップ

### 即座に実行可能
1. ログ詳細モーダルのプロトタイプ作成
2. FilterBarコンポーネントのスケルトン作成
3. ソートロジックの実装

### Phase 19への準備
- 本番環境変数設定
- セキュリティヘッダー追加
- エラーログ集約システム

---

**Phase 18 計画書作成完了**
**ステータス**: 実装準備完了
**次のアクション**: Phase 18-1実装開始または継続確認
