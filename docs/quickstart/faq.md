# よくある質問（FAQ）

## Q: 追加で実装すべきMCPサーバーは？

### A: 以下のMCPサーバーがおすすめです

## 📌 既存APIキーで即利用可能

1. **News MCP** - ニュース検索（news_api.txt）
2. **Twitter/X MCP** - ソーシャルメディア連携（X API Keys）
3. **Discord MCP** - Discord Bot操作（Discord Bot Token）
4. **YouTube MCP** - 動画検索・分析（youtube-analyzer-api-key）
5. **Gemini MCP** - Google AI連携（gemini-api-key）
6. **SerpAPI MCP** - 高度なWeb検索（serpapi_API）
7. **n8n MCP** - ワークフロー自動化（n8n-key）
8. **Qiita MCP** - 技術記事投稿（Qiita Access Token）

## 🔥 2025年必須MCPサーバー

### Magic MCP (21st.dev) ⭐️ 最重要
- **用途**: v0.devのようなUI生成をCursorで実現
- **特徴**: 美しいReactコンポーネントを瞬時に生成
- **APIキー**: 不要（無料）

### Morphllm MCP ⭐️ 推奨
- **用途**: 大規模コード変換・リファクタリング
- **特徴**: パターンベースの一括編集
- **APIキー**: 不要（無料）

### Cloudflare MCP Portal (2025年新)
- **用途**: エッジコンピューティング、CDN管理
- **特徴**: Zero Trust セキュリティ統合
- **APIキー**: Cloudflareアカウント必要

## 🛠️ セットアップ方法

```bash
# 追加MCPサーバーの自動セットアップ
./scripts/setup-additional-mcp.sh

# 手動でMCPサーバーをインストール
npm install -g @21st-dev/magic-mcp
npm install -g @modelcontextprotocol/server-news
npm install -g @modelcontextprotocol/server-youtube
```

## 📝 設定ファイルへの追加例

`mcp-config/claude_desktop_config.json`に以下を追加：

```json
"magic": {
  "command": "npx",
  "args": ["-y", "@21st-dev/magic-mcp"],
  "env": {}
},
"news": {
  "command": "npx",
  "args": ["-y", "@modelcontextprotocol/server-news"],
  "env": {
    "NEWS_API_KEY": "${NEWS_API_KEY}"
  }
}
```

## ⚡ パフォーマンス最適化

### 推奨MCPプロファイル

1. **開発用（バランス型）**
   - Serena, GitHub, Magic, Playwright
   - メモリ使用: 中程度
   - 速度: 良好

2. **Swift/iOS開発用**
   - XcodeBuild, SimCtl, Supabase, GitHub
   - メモリ使用: 高
   - 速度: 特化型で高速

3. **最小構成（高速）**
   - Serenaのみ
   - メモリ使用: 低
   - 速度: 最速

## 🔐 セキュリティ注意事項

- APIキーは必ず`.env.mcp`で管理
- GitHubにAPIキーをコミットしない
- 定期的にAPIキーをローテーション

## 🆘 トラブルシューティング

### MCPサーバーが動作しない
1. Claude Desktopを再起動
2. `npm list -g`で インストール確認
3. `.env.mcp`のAPIキー確認

### メモリ不足エラー
1. 不要なMCPサーバーを無効化
2. MCPプロファイルを「minimal」に変更

### 接続タイムアウト
1. ネットワーク接続確認
2. APIキーの有効性確認
3. レート制限の確認
