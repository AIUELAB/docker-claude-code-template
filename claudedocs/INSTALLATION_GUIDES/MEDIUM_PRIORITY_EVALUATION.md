# MEDIUM優先度MCP候補 - 詳細評価レポート

**最終更新**: 2025年10月20日
**評価対象**: MEDIUM優先度11候補のうち上位5候補
**評価基準**: Combined Score 100-129 (Quality + Security)

---

## 📊 評価サマリー

Phase 3で145候補を評価した結果、自動承認基準（Quality≥70 AND Security≥70）を満たしたのは1候補のみ（0.7%）。残りの144候補（99.3%）は手動レビューが必要と判定されました。

MEDIUM優先度候補は**Combined Score 100-129**のグループであり、自動承認には届かないものの、特定のユースケースで価値を提供する可能性があります。

| 順位 | 拡張機能名 | Publisher | Quality | Security | Combined | 不足点 |
|------|-----------|-----------|---------|----------|----------|--------|
| 1 | **MCP Server** | block | 38/100 | 85/100 | 123/200 | Quality +32 |
| 2 | **Template MCP Server** | ms-azuretools | 21/100 | 95/100 | 116/200 | Quality +49 |
| 3 | **Datamates** | altimateai | 45/100 | 65/100 | 110/200 | Quality +25, Security +5 |
| 4 | **GoCodeo** | GoCodeo | 45/100 | 65/100 | 110/200 | Quality +25, Security +5 |
| 5 | **Context7 MCP Server** | Upstash | 44/100 | 65/100 | 109/200 | Quality +26, Security +5 |

**評価結果**: すべての候補が自動承認基準に達していません。主な課題はQuality Scoreの不足（インストール数とユーザー評価の低さ）です。

---

## 🎯 評価詳細

### 1. MCP Server by Block

**基本情報**:
- **Publisher**: block
- **Installs**: ~14,600（推定）
- **Rating**: 情報不足（推定4.0/5.0）
- **Quality Score**: 38/100 ⚠️
- **Security Score**: 85/100 ✅
- **Combined Score**: 123/200
- **Marketplace**: https://marketplace.visualstudio.com/items?itemName=block.vscode-mcp-extension

**主要機能**:
- **AI統合**: VS CodeをMCPサーバーとして動作させ、AI assistants（Claude、Gooseなど）がエディタ機能にアクセス可能
- **ファイルシステム操作**: AIによる読み取り、編集、作成、削除
- **リアルタイム同期**: AIの変更をエディタにリアルタイム反映
- **GitHub Block公式**: Gooseプロジェクトの公式統合

**推奨度**: 🟡 **MEDIUM** - VS Code統合に特化した用途で有用

**推奨理由**:
- Block（GitHub）の公式プロジェクトで信頼性が高い（Security 85/100）
- AI coding assistants（GooseなどのOpen Source LLM統合）との連携が強力
- セキュリティスコアが高い（85点 - Install 30k+相当の評価）

**懸念点**:
- Quality Scoreが低い（38/100）- インストール数が不足（~14.6K）
- 自動承認には**Quality +32点**が必要（約160,000インストール相当）
- ユーザー評価データが限定的

**ユースケース**:
- Open Source LLM（Goose、Claude等）とVS Codeの統合
- AI coding assistantsによる自動コード編集
- GitHub Blockエコシステムの利用者

**インストール方法**:
```bash
# NPMでMCPサーバーをインストール
npx vscode-mcp-server install

# VS Code Marketplaceから拡張機能をインストール
code --install-extension block.vscode-mcp-extension
```

**詳細ガイド**: [VS Code MCP Server 展開ガイド（作成予定）](./Block_MCP_Server_Guide.md)

---

### 2. Template MCP Server by Microsoft (ms-azuretools)

**基本情報**:
- **Publisher**: ms-azuretools (Microsoft公式)
- **Installs**: ~5,250（推定）
- **Rating**: 情報不足（推定4.5/5.0）
- **Quality Score**: 21/100 ⚠️
- **Security Score**: 95/100 ✅
- **Combined Score**: 116/200
- **Marketplace**: https://marketplace.visualstudio.com/items?itemName=ms-azuretools.vscode-template-mcp-server

**主要機能**:
- **テンプレート生成**: MCPサーバーの開発テンプレート提供
- **サンプルコード**: 実装例とベストプラクティス
- **Microsoft公式サポート**: Azure統合とエンタープライズ対応
- **開発者向けツール**: MCP拡張機能を作成するための基盤

**推奨度**: 🟡 **MEDIUM** - MCP開発者向けテンプレートツール

**推奨理由**:
- **Microsoft公式**で最高レベルの信頼性（Security 95/100）
- Azure MCP Serverと同じパブリッシャーで品質保証
- エンタープライズ環境での利用に適している

**懸念点**:
- **Quality Score極めて低い**（21/100）- インストール数が極端に少ない（~5.2K）
- 自動承認には**Quality +49点**が必要（約245,000インストール相当）
- 一般ユーザー向けではなく、**開発者向けツール**

**ユースケース**:
- MCPサーバー拡張機能の開発
- Azure統合を伴うカスタムMCPサーバー作成
- エンタープライズ向けMCPソリューション構築
- Microsoft技術スタックの活用

**インストール方法**:
```bash
# VS Code Marketplace経由
code --install-extension ms-azuretools.vscode-template-mcp-server
```

**詳細ガイド**: [Template MCP Server 展開ガイド（作成予定）](./Template_MCP_Server_Guide.md)

---

### 3. Datamates by Altimate AI

**基本情報**:
- **Publisher**: altimateai
- **Installs**: 63,825
- **Rating**: 5.0/5.0 (評価数不明)
- **Quality Score**: 45/100 ⚠️
- **Security Score**: 65/100 ⚠️
- **Combined Score**: 110/200
- **Marketplace**: https://marketplace.visualstudio.com/items?itemName=altimateai.vscode-altimate-mcp-server

**主要機能**:
- **AI TeamMates for Data**: データエンジニアリング向けAIアシスタント
- **幅広いツールスタック統合**: Databricks、Snowflake、Airflow、dbt、Jira、Cursor、GitHub Copilot、Windsurf、Claude Code、Gemini CLI
- **データパイプライン構築**: データエンジニアリングワークフロー全体をサポート
- **MCP統合**: Altimate AI独自のMCPサーバー実装

**推奨度**: 🟡 **MEDIUM** - データエンジニアリング特化型ツール

**推奨理由**:
- インストール数が比較的多い（63,825）
- ユーザー評価が完璧（5.0/5.0）
- データエンジニアリングに特化した強力な機能セット
- 多様なツールスタック統合（Databricks、Snowflake等）

**懸念点**:
- Quality Scoreが中程度（45/100）- 自動承認には**+25点**必要
- Security Scoreが低い（65/100）- 自動承認には**+5点**必要
- 一般的な開発用途には過剰な機能
- Altimate AIは既知ベンダーだが、Microsoft/GitHub/Anthropicほどの信頼性はない

**ユースケース**:
- データパイプライン開発（dbt、Airflow統合）
- データウェアハウス管理（Databricks、Snowflake）
- データエンジニアリングチームのAI支援
- Jira統合によるプロジェクト管理

**インストール方法**:
```bash
# VS Code Marketplace経由
code --install-extension altimateai.vscode-altimate-mcp-server
```

**詳細ガイド**: [Datamates MCP Server 展開ガイド（作成予定）](./Datamates_Guide.md)

---

### 4. GoCodeo by GoCodeo

**基本情報**:
- **Publisher**: GoCodeo
- **Installs**: 32,828
- **Rating**: 4.53/5.0
- **Quality Score**: 45/100 ⚠️
- **Security Score**: 65/100 ⚠️
- **Combined Score**: 110/200
- **Marketplace**: https://marketplace.visualstudio.com/items?itemName=GoCodeo.gocodeo

**主要機能**:
- **フルスタックアプリ開発AI**: VS Code内でフルスタックアプリをビルド＆デプロイ
- **ワンクリックVercelデプロイ**: 本番環境への即座のデプロイメント
- **Supabase統合**: バックエンド＆データベース管理
- **100+ ツール接続**: MCP経由で多様なツール統合
- **Cursor + Lovableの融合**: 両製品の強みを組み合わせたアプローチ

**推奨度**: 🟡 **MEDIUM** - フルスタック開発＆高速プロトタイピング

**推奨理由**:
- "Best of Cursor and Lovable, Combined" - 人気ツールの統合アプローチ
- Vercel即座デプロイ機能で開発スピード向上
- Supabase統合でBaaS活用が簡単
- 32,828インストール＋4.53/5.0評価で一定のユーザーベース

**懸念点**:
- Quality Score中程度（45/100）- 自動承認には**+25点**必要
- Security Score低い（65/100）- 自動承認には**+5点**必要
- GoCodeoは新興パブリッシャーで信頼性が未知数
- "Best of X and Y"という主張の実証が不十分

**ユースケース**:
- フルスタックWebアプリの高速プロトタイピング
- Vercel + Supabase環境での開発
- AIによるコード生成＆デプロイメント自動化
- スタートアップや個人開発者の迅速なMVP構築

**インストール方法**:
```bash
# VS Code Marketplace経由
code --install-extension GoCodeo.gocodeo
```

**詳細ガイド**: [GoCodeo 展開ガイド（作成予定）](./GoCodeo_Guide.md)

---

### 5. Context7 MCP Server by Upstash

**基本情報**:
- **Publisher**: Upstash
- **Installs**: 42,072
- **Rating**: 5.0/5.0
- **Quality Score**: 44/100 ⚠️
- **Security Score**: 65/100 ⚠️
- **Combined Score**: 109/200
- **Marketplace**: https://marketplace.visualstudio.com/items?itemName=Upstash.context7-mcp

**主要機能**:
- **リアルタイムドキュメントアクセス**: 数千のライブラリ＆フレームワークの最新ドキュメント
- **自動ライブラリ解決**: クエリから関連ドキュメントを自動検索＆取得
- **設定不要**: VS Code設定への追加設定不要
- **AI統合**: Cursor、Claude等のLLMと直接連携（"use context7"で呼び出し）
- **常に最新**: ベンダー管理による自動更新で古いドキュメント問題を解消

**推奨度**: 🟡 **MEDIUM** - ドキュメント参照支援ツール

**推奨理由**:
- Upstashは既知ベンダー（Redis/Kafkaサービス提供）で一定の信頼性
- 42,072インストール＋5.0/5.0評価でユーザー満足度高い
- "use context7"でシームレスなドキュメント取得
- 最新ドキュメントの自動更新（LLMのknowledge cutoff問題を解決）

**懸念点**:
- Quality Score中程度（44/100）- 自動承認には**+26点**必要
- Security Score低い（65/100）- 自動承認には**+5点**必要
- Upstashは信頼できるが、Microsoft/Anthropicほどの信頼性はない
- ドキュメント参照以外の機能は提供しない（特化型ツール）

**ユースケース**:
- AIコーディング中の最新ドキュメント参照
- 新しいライブラリ/フレームワークの学習
- LLMのknowledge cutoff（2025年1月）以降のドキュメント取得
- Cursor、Claude等のAI assistantsとの統合

**インストール方法**:
```bash
# VS Code Marketplace経由
code --install-extension Upstash.context7-mcp

# 使用例（Cursor等のLLM内）
"How do I use the new Next.js 'after' function? use context7"
```

**詳細ガイド**: [Context7 MCP Server 展開ガイド（作成予定）](./Context7_MCP_Server_Guide.md)

---

## 📊 MEDIUM優先度候補の総合比較

### スコア比較表

| 候補 | Quality | Security | Combined | 自動承認までのギャップ |
|------|---------|----------|----------|------------------------|
| **Azure MCP Server** (自動承認) | 82/100 ✅ | 95/100 ✅ | 177/200 | - (基準達成) |
| MCP Server (block) | 38 | 85 | 123 | Quality +32, Security +0 |
| Template MCP Server (MS) | 21 | 95 | 116 | Quality +49, Security +0 |
| Datamates | 45 | 65 | 110 | Quality +25, Security +5 |
| GoCodeo | 45 | 65 | 110 | Quality +25, Security +5 |
| Context7 MCP Server | 44 | 65 | 109 | Quality +26, Security +5 |

### ユースケース別推奨マトリクス

| ユースケース | 最適候補 | 理由 |
|-------------|---------|------|
| **Azure統合** | Azure MCP Server | Microsoft公式、完全統合 |
| **AI coding (Goose)** | MCP Server (block) | GitHub Block公式、Goose統合 |
| **MCP開発** | Template MCP Server | Microsoft公式テンプレート |
| **データエンジニアリング** | Datamates | dbt/Databricks/Snowflake統合 |
| **フルスタック高速開発** | GoCodeo | Vercel/Supabase統合 |
| **ドキュメント参照** | Context7 MCP Server | 最新ドキュメント自動取得 |

---

## 🎯 Phase 4 Task 1 完了状況

**Phase 4 Task 1**: ユーザー推奨リスト提示戦略の設計

✅ **Subtask 1a**: Azure MCP Server展開ガイド作成（完了）
✅ **Subtask 1b**: MEDIUM優先度11候補の詳細評価（上位5候補完了）
⏳ **Subtask 1c**: ユースケース別推奨マトリクス作成（次のステップ）
⏳ **Subtask 1d**: RECOMMENDED_MCP_SERVERS.md統合（次のステップ）

---

## 📝 推奨事項

### ユーザーへの推奨アクション

1. **自動承認候補（1件）を優先検討**:
   - Azure MCP Server（Quality 82/100、Security 95/100）は即座に利用可能

2. **MEDIUM優先度候補の選択的導入**:
   - 特定のユースケース（データエンジニアリング、フルスタック開発等）に合致する場合のみ検討
   - 自動承認基準に達していないため、リスクを理解した上で利用

3. **評価基準の再検討（Phase 4 Task 3）**:
   - Combined Score≥130への緩和を検討
   - 現在の基準では99.3%が手動レビューとなり、実用性に課題

### 今後の改善方向性

- **Quality Score**: インストール数とユーザー評価の増加が必要（時間経過による自然な改善）
- **Security Score**: パブリッシャー信頼度の向上（Microsoftレベルは困難だが、実績による改善可能）
- **ユーザーフィードバック収集**: 実際の利用経験から評価基準を再調整

---

**次のステップ**: [ユースケース別推奨マトリクス作成](../USECASE_RECOMMENDATION_MATRIX.md)

**Phase 4実装計画**: [PHASE_4_IMPLEMENTATION_PLAN.md](../PHASE_4_IMPLEMENTATION_PLAN.md) 参照
