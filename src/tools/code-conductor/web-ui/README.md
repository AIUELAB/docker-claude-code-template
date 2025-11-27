# Code Conductor Web UI

Code Conductorのレビュー結果を可視化するWebダッシュボードです。

## アーキテクチャ

```
web-ui/
├── server/          # バックエンドAPIサーバー（Fastify + TypeScript）
│   ├── index.ts           # サーバーエントリーポイント
│   ├── routes/            # APIルート
│   │   ├── logs.ts       # ログAPI
│   │   ├── stats.ts      # 統計API
│   │   └── stream.ts     # Server-Sent Events
│   └── services/          # ビジネスロジック
│       ├── logReader.ts  # ログファイル読み取り
│       ├── logWatcher.ts # ファイル監視（chokidar）
│       └── statsCalculator.ts # 統計計算
├── client/         # フロントエンド（React + Vite）※Phase 15-2で実装予定
└── shared/         # 共通型定義
```

## Phase 15-1: バックエンドAPI ✅ 完了

### 実装済み機能

#### APIエンドポイント

| エンドポイント | メソッド | 説明 |
|--------------|---------|------|
| `/health` | GET | ヘルスチェック |
| `/` | GET | API情報 |
| `/api/logs` | GET | ログ一覧取得 |
| `/api/logs/:id` | GET | 個別ログ詳細 |
| `/api/logs/cache` | DELETE | キャッシュクリア |
| `/api/stats` | GET | 統計情報 |
| `/api/stream` | GET | リアルタイム更新（SSE） |

#### サービス

- **LogReader**: ログファイルの読み取り、キャッシュ管理（LRU 100エントリ）
- **LogWatcher**: chokidarによるファイル監視、リアルタイムイベント通知
- **StatsCalculator**: 統計計算（成功率、実行時間、コンセンサス分布）

#### 主な機能

- ✅ ログファイルの一覧取得
- ✅ 個別ログの詳細取得
- ✅ LRUキャッシュ（最大100エントリ）
- ✅ ファイル監視によるリアルタイム更新
- ✅ Server-Sent Events（SSE）ストリーミング
- ✅ CORS対応
- ✅ グレースフルシャットダウン
- ✅ ヘルスチェック

## セットアップ

### 前提条件

- Node.js 18+
- TypeScript 5+
- Code Conductorが実行され、ログファイルが存在すること

### インストール

```bash
cd web-ui/server
npm install
```

### 開発モード

```bash
npm run dev
```

サーバーが起動します: `http://localhost:3001`

### ビルド

```bash
npm run build
```

### 本番環境

```bash
npm start
```

## 環境変数

`.env`ファイルを作成して設定できます：

```bash
# サーバー設定
PORT=3001
HOST=0.0.0.0
LOG_LEVEL=info

# CORS設定
CORS_ORIGIN=http://localhost:5173
```

## API使用例

### ログ一覧取得

```bash
curl http://localhost:3001/api/logs
```

**レスポンス例**:
```json
{
  "logs": [
    {
      "id": "2025-10-30T12-27-31-975Z-types_ts",
      "filePath": "types.ts",
      "timestamp": "2025-10-30T12:27:31.975Z",
      "status": "success",
      "consensusLevel": "full",
      "applied": true,
      "executionTime": 54200
    }
  ],
  "total": 1
}
```

### 個別ログ取得

```bash
curl http://localhost:3001/api/logs/2025-10-30T12-27-31-975Z-types_ts
```

**レスポンス**: 完全な`ConductorResult`オブジェクト

### 統計情報

```bash
curl http://localhost:3001/api/stats
```

**レスポンス例**:
```json
{
  "totalFiles": 42,
  "successCount": 36,
  "errorCount": 3,
  "skippedCount": 3,
  "successRate": 85.71,
  "avgExecutionTime": 58300,
  "appliedCount": 18,
  "consensusDistribution": {
    "full": 27,
    "partial": 10,
    "none": 5
  }
}
```

### リアルタイム更新（SSE）

```bash
curl -N http://localhost:3001/api/stream
```

**イベント形式**:
```
data: {"type":"connected"}

data: {"type":"new_log","data":{...}}
```

**JavaScriptでの使用例**:
```javascript
const eventSource = new EventSource('http://localhost:3001/api/stream');

eventSource.onmessage = (event) => {
  const data = JSON.parse(event.data);

  if (data.type === 'connected') {
    console.log('Connected to SSE stream');
  } else if (data.type === 'new_log') {
    console.log('New log received:', data.data);
  }
};

eventSource.onerror = (error) => {
  console.error('SSE error:', error);
};
```

## テクノロジースタック

- **Fastify 4**: 高速なWebフレームワーク
- **TypeScript 5**: 型安全な開発
- **chokidar 4**: ファイルシステム監視
- **@fastify/cors**: CORS対応
- **tsx**: TypeScript実行環境

## ディレクトリ構造

```
server/
├── index.ts              # エントリーポイント
├── package.json          # 依存関係
├── tsconfig.json         # TypeScript設定
├── routes/               # APIルート
│   ├── logs.ts          # ログエンドポイント
│   ├── stats.ts         # 統計エンドポイント
│   └── stream.ts        # SSEエンドポイント
└── services/            # ビジネスロジック
    ├── logReader.ts     # ログ読み取り（133行）
    ├── logWatcher.ts    # ファイル監視（67行）
    └── statsCalculator.ts # 統計計算（72行）
```

## 次のステップ

### Phase 15-2: フロントエンド基盤開発（予定）

- [ ] Vite + React + TypeScriptセットアップ
- [ ] TailwindCSS + shadcn/uiセットアップ
- [ ] ログ一覧コンポーネント
- [ ] リアルタイム更新機能
- [ ] フィルタリング & ページネーション

### Phase 15-3: 高度な可視化開発（予定）

- [ ] ログ詳細モーダル
- [ ] Unified Diff表示
- [ ] コンセンサス分析グラフ
- [ ] リスク評価ダッシュボード
- [ ] エクスポート機能

## トラブルシューティング

### ログファイルが見つからない

**問題**: `GET /api/logs`が空配列を返す

**解決策**:
1. Code Conductorを実行してログを生成:
   ```bash
   cd ../..  # code-conductorディレクトリへ
   npm run conductor
   ```
2. ログディレクトリが存在することを確認:
   ```bash
   ls -la ../logs/code-conductor/
   ```

### CORSエラー

**問題**: フロントエンドからAPIにアクセスできない

**解決策**: 環境変数でCORS_ORIGINを設定
```bash
export CORS_ORIGIN=http://localhost:5173
npm run dev
```

### ポート衝突

**問題**: ポート3001が既に使用されている

**解決策**: 別のポートを使用
```bash
export PORT=3002
npm run dev
```

## ライセンス

MIT

## 貢献

Phase 15-2, Phase 15-3の実装にご協力いただける方は大歓迎です！
