# Tech Auto-Adopter 使用ガイド

## 概要

**Tech Auto-Adopter**は、最新のテクノロジー、TIPS、ツールを自動的に発見・評価・導入するシステムです。

## 特徴

- 📡 **自動収集**: Zenn、Qiita、GitHub等から最新技術情報を収集
- 📊 **AI評価**: 人気度、品質、セキュリティ、適合性を自動スコアリング
- 🚀 **自動導入**: 評価が高い技術を自動的にプロジェクトに統合（開発中）
- 📈 **学習機能**: 導入結果から学習し、評価精度を継続的に改善

## インストール

```bash
# 依存関係インストール
pip install httpx

# 実行権限付与
chmod +x scripts/tech-discover.py
```

## 使い方

### 1. 最新技術の発見・評価

```bash
# 最新技術を発見して評価
python3 scripts/tech-discover.py discover

# 出力例:
# 🚀 Tech Auto-Adopter - 技術発見システム
# ============================================================
#
# 📡 Phase 1: 技術情報収集中...
# 📰 Crawling Zenn...
# ✅ Found 15 relevant Zenn articles
# 📰 Crawling Qiita...
# ✅ Found 8 Qiita articles
# 📰 Crawling GitHub Trending (python)...
# ✅ Found 12 GitHub repositories
# ✅ Crawl complete: 35 articles discovered
#
# 📊 Phase 2: 評価中...
# ============================================================
# 📈 評価結果トップ10
# ============================================================
#
# 1. 🔥 claude-ops: MCP memoryの便利な使い方
#    URL: https://zenn.dev/pppp303/articles/claude-ops-mcp-memory
#    ソース: zenn
#    スコア: 85.3/100
#    └─ 人気度: 78.0
#    └─ 品質: 90.0
#    └─ セキュリティ: 90.0
#    └─ 適合性: 95.0
#    ✅ 導入推奨
```

### 2. 導入候補の確認

```bash
# 評価スコアが高い導入候補を表示
python3 scripts/tech-discover.py candidates

# 出力例:
# 🎯 導入候補一覧
# ============================================================
#
# 1. claude-ops: MCP memoryの便利な使い方
#    URL: https://zenn.dev/pppp303/articles/claude-ops-mcp-memory
#    スコア: 85.3/100
#    カテゴリ: mcp_server
#
# 2. Pythonの新しいパッケージマネージャーuv
#    URL: https://zenn.dev/user/articles/uv-package-manager
#    スコア: 82.1/100
#    カテゴリ: dev_tool
```

### 3. 自動導入（開発中）

```bash
# 高評価の技術を自動導入
python3 scripts/tech-discover.py adopt
```

## 評価基準

Tech Auto-Adopterは、以下の4つの観点から技術を評価します：

### 1. 人気度スコア (25%)
- いいね数/スター数
- フォーク数
- コメント数
- コミュニティの反応

### 2. 品質スコア (30%)
- ドキュメント完成度
- コード品質
- テストカバレッジ
- 更新頻度

### 3. セキュリティスコア (20%)
- 既知の脆弱性
- 依存関係のリスク
- ライセンス互換性
- ソースの信頼性

### 4. 適合性スコア (25%)
- AIUELABプロジェクトとの相性
- 技術スタックの一致度
- 既存システムとの互換性
- 導入コスト

**総合スコア70点以上が導入推奨**

## 監視対象ソース

### 技術記事プラットフォーム
- **Zenn** - トレンド記事、MCP/Claude関連
- **Qiita** - Python/AI/DevOps関連
- **Dev.to** - AI/ML関連Publication

### パッケージエコシステム
- **PyPI** - 新着Pythonパッケージ
- **npm** - MCP server新着
- **GitHub Trending** - Python/TypeScript/Go

### コミュニティ（今後対応予定）
- Hacker News
- Reddit (r/programming, r/Python等)

## 設定

評価基準のカスタマイズは `src/tech_auto_adopter/evaluator.py` で可能です。

```python
# 例: MCPサーバーを最優先にする
category_scores = {
    TechCategory.MCP_SERVER: 100.0,  # 最高優先度
    TechCategory.PYTHON_PACKAGE: 90.0,
    # ...
}
```

## 出力ファイル

- `.tech_cache/latest_evaluations.json` - 最新の評価結果
- `.tech_cache/adoption_history.json` - 導入履歴（自動生成）

## トラブルシューティング

### API制限エラー
```
RateLimitError: Too many requests
```

→ 一定時間待ってから再実行してください。

### 記事が見つからない
```
❌ 記事が見つかりませんでした
```

→ インターネット接続を確認してください。
→ キーワードが関連性の高い記事に絞られている可能性があります。

## ロードマップ

### Phase 1: 情報収集 ✅
- [x] Zenn API統合
- [x] Qiita API統合
- [x] GitHub Trending統合
- [ ] PyPI/npm統合
- [ ] Hacker News統合

### Phase 2: 評価システム ✅
- [x] 自動メトリクス評価
- [ ] AI評価（Claude + Codex協議）
- [ ] セキュリティスキャン統合

### Phase 3: 自動導入 🚧
- [ ] サンドボックステスト
- [ ] 自動PR作成
- [ ] ドキュメント自動生成

### Phase 4: 学習・最適化 📅
- [ ] 導入結果の学習
- [ ] 評価アルゴリズム改善
- [ ] RCA-Kaizen統合

## 参考例

提示いただいた記事を例に、実際の評価フローを示します：

### 入力
```
記事URL: https://zenn.dev/pppp303/articles/claude-ops-mcp-memory
タイトル: claude-ops: MCP memoryの便利な使い方
タグ: MCP, Claude, AI
```

### 評価プロセス
```
1. 情報収集
   ✓ Zennから記事メタデータ取得
   ✓ いいね数: 50
   ✓ カテゴリ: MCP Server

2. 自動評価
   ✓ 人気度: 78/100 (いいね数から算出)
   ✓ 品質: 90/100 (タイトル・説明文の質)
   ✓ セキュリティ: 90/100 (信頼できるソース)
   ✓ 適合性: 95/100 (MCPサーバーは最優先)

   総合スコア: 85.3/100 ✅

3. 判定
   → 導入推奨！
```

### 自動導入アクション（今後実装）
```
1. GitHubからclone
2. サンドボックスでテスト
3. mcp_unified_config.yamlに追加
4. ドキュメント生成
5. PR作成
```

## 貢献

バグ報告や機能リクエストは、GitHubのIssueでお願いします。

## ライセンス

MIT License
