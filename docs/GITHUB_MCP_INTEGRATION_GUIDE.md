# GitHub MCP統合ガイド - Phase 6実装ガイド

## 📋 概要

このガイドでは、Tech Auto-Adopter News CrawlerシステムのPhase 5で作成した採用ワークフローに、GitHub MCP toolsを統合して完全自動化する方法を説明します。

**ステータス**: 設計完了・実装待機中
**前提条件**: Phase 5完了（採用ワークフローエンジン）

## 🎯 Phase 6の目標

### 実装内容

1. **GitHub Issue自動作成** - 採用記事のIssue自動生成
2. **GitHub PR自動作成** - ドキュメント追加のPR自動作成
3. **ブランチ管理** - 記事ごとの専用ブランチ作成
4. **自動レビューリクエスト** - チームメンバーへの通知

### 期待される成果

✅ **完全自動化**: 記事発見→評価→ドキュメント生成→GitHub連携まで完全自動
✅ **品質保証**: PR経由でのドキュメント追加により品質管理
✅ **チーム協働**: レビュープロセスの自動化

## 🏗️ アーキテクチャ

### システムフロー

```
NewsArticle + TechEvaluation
    ↓
AdoptionWorkflowEngine.process_candidate()
    ↓
GitHubIntegration
    ↓
    ├─→ create_issue()
    │   └─ mcp__github__create_issue(...)
    │
    └─→ create_pr()
        ├─ mcp__github__create_branch(...)
        ├─ mcp__github__create_or_update_file(...)
        └─ mcp__github__create_pull_request(...)
```

### 利用可能なGitHub MCP Tools

| Tool | 用途 | パラメータ |
|------|------|----------|
| `mcp__github__create_issue` | Issue作成 | owner, repo, title, body, labels |
| `mcp__github__create_branch` | ブランチ作成 | owner, repo, branch, from_branch |
| `mcp__github__create_or_update_file` | ファイル作成/更新 | owner, repo, path, content, message, branch |
| `mcp__github__create_pull_request` | PR作成 | owner, repo, title, body, head, base |
| `mcp__github__get_me` | ユーザー情報取得 | なし |

## 🔧 環境設定

### 必要な環境変数

```bash
# .envまたは.env.mcpに追加
GITHUB_OWNER=your-organization      # GitHubオーナー名
GITHUB_REPO=your-repository         # リポジトリ名
GITHUB_TOKEN=ghp_xxxxxxxxxxxxx      # Personal Access Token
```

### GitHub PATの作成

1. GitHub Settings → Developer settings → Personal access tokens → Tokens (classic)
2. "Generate new token (classic)"をクリック
3. 以下の権限を付与:
   - `repo` (Full control of private repositories)
   - `workflow` (Update GitHub Action workflows)
4. トークンを生成してコピー
5. `.env.mcp`ファイルに`GITHUB_TOKEN=...`として保存

## 📝 実装例

### 1. Issue作成の実装

**現在のプレースホルダー**: `github_integration.py:52-93`

```python
def create_issue(
    self,
    article: NewsArticle,
    evaluation: TechEvaluation
) -> Optional[str]:
    # Issue情報生成
    title = f"[Tech Article] {article.title}"
    body = self._generate_issue_body(article, evaluation)
    labels = self._determine_labels(article, evaluation)

    # TODO: GitHub MCP toolsを使用してIssue作成
    # 現在はプレースホルダー
    issue_url = f"https://github.com/{self.repo_owner}/{self.repo_name}/issues/XXX"

    return issue_url
```

**実装すべき内容**:

```python
def create_issue(
    self,
    article: NewsArticle,
    evaluation: TechEvaluation
) -> Optional[str]:
    # Issue情報生成
    title = f"[Tech Article] {article.title}"
    body = self._generate_issue_body(article, evaluation)
    labels = self._determine_labels(article, evaluation)

    logger.info(f"📝 Creating GitHub Issue: {title[:50]}...")
    logger.info(f"   Repository: {self.repo_owner}/{self.repo_name}")
    logger.info(f"   Labels: {', '.join(labels)}")

    try:
        # ⭐ GitHub MCP toolsを使用
        result = mcp__github__create_issue(
            owner=self.repo_owner,
            repo=self.repo_name,
            title=title,
            body=body,
            labels=labels
        )

        issue_url = result['html_url']
        logger.info(f"✅ GitHub Issue created: {issue_url}")
        return issue_url

    except Exception as e:
        logger.error(f"❌ Issue creation failed: {e}")
        return None
```

### 2. PR作成の実装

**現在のプレースホルダー**: `github_integration.py:95-146`

```python
def create_pr(
    self,
    article: NewsArticle,
    evaluation: TechEvaluation,
    document_path: str,
    branch_name: Optional[str] = None
) -> Optional[str]:
    # ブランチ名生成
    if not branch_name:
        date_str = datetime.now().strftime("%Y%m%d")
        safe_title = self._sanitize_branch_name(article.title)
        branch_name = f"tech-article/{article.site}/{date_str}/{safe_title}"

    # PRタイトル・本文生成
    pr_title = f"Add tech article: {article.title}"
    pr_body = self._generate_pr_body(article, evaluation, document_path)

    # TODO: GitHub MCP toolsを使用してPR作成
    # 1. ブランチ作成
    # 2. ファイルコミット
    # 3. PR作成
    pr_url = f"https://github.com/{self.repo_owner}/{self.repo_name}/pull/XXX"

    return pr_url
```

**実装すべき内容**:

```python
def create_pr(
    self,
    article: NewsArticle,
    evaluation: TechEvaluation,
    document_path: str,
    branch_name: Optional[str] = None
) -> Optional[str]:
    # ブランチ名生成
    if not branch_name:
        date_str = datetime.now().strftime("%Y%m%d")
        safe_title = self._sanitize_branch_name(article.title)
        branch_name = f"tech-article/{article.site}/{date_str}/{safe_title}"

    # PRタイトル・本文生成
    pr_title = f"Add tech article: {article.title}"
    pr_body = self._generate_pr_body(article, evaluation, document_path)

    logger.info(f"📝 Creating GitHub PR: {pr_title[:50]}...")
    logger.info(f"   Repository: {self.repo_owner}/{self.repo_name}")
    logger.info(f"   Branch: {branch_name}")

    try:
        # Step 1: ブランチ作成
        logger.info(f"  → Creating branch: {branch_name}")
        mcp__github__create_branch(
            owner=self.repo_owner,
            repo=self.repo_name,
            branch=branch_name
        )

        # Step 2: ファイルコミット
        logger.info(f"  → Committing file: {document_path}")

        # ファイル内容を読み込み
        with open(document_path, 'r', encoding='utf-8') as f:
            file_content = f.read()

        mcp__github__create_or_update_file(
            owner=self.repo_owner,
            repo=self.repo_name,
            path=document_path,
            content=file_content,
            message=f"Add tech article: {article.title}",
            branch=branch_name
        )

        # Step 3: PR作成
        logger.info(f"  → Creating pull request")
        result = mcp__github__create_pull_request(
            owner=self.repo_owner,
            repo=self.repo_name,
            title=pr_title,
            body=pr_body,
            head=branch_name,
            base="main"  # デフォルトブランチ
        )

        pr_url = result['html_url']
        logger.info(f"✅ GitHub PR created: {pr_url}")
        return pr_url

    except Exception as e:
        logger.error(f"❌ PR creation failed: {e}")
        return None
```

## 🧪 テスト手順

### 手動テスト

```bash
# 1. 環境変数設定
export GITHUB_OWNER="your-org"
export GITHUB_REPO="your-repo"
export GITHUB_TOKEN="ghp_xxxxxxxxxxxxx"

# 2. テストスクリプト実行
python scripts/test-github-integration.py
```

### テストスクリプトの作成

```python
#!/usr/bin/env python3
"""
GitHub MCP Integration テストスクリプト
"""

import asyncio
from datetime import datetime
from src.tech_auto_adopter.news_crawler.github_integration import GitHubIntegration
from src.tech_auto_adopter.news_crawler.models import NewsArticle
from src.tech_auto_adopter.models import TechArticle, TechEvaluation, TechSource, TechCategory

async def test_github_integration():
    # テスト用記事作成
    test_article = NewsArticle(
        canonical_url="https://test.example.com/test-article",
        url="https://test.example.com/test-article",
        site="test",
        lang="en",
        title="Test Article for GitHub Integration",
        summary="This is a test article for GitHub MCP integration.",
        content_text="Full content...",
        tags=["test", "github", "mcp"],
        published_at=datetime.now(),
        fetched_at=datetime.now(),
    )

    # テスト用評価作成
    tech_article = TechArticle(
        title=test_article.title,
        url=test_article.canonical_url,
        source=TechSource.GITHUB,
        category=TechCategory.DEV_TOOL,
        description=test_article.summary or "",
        content=test_article.content_text or "",
        tags=test_article.tags or [],
        published_at=test_article.published_at,
        discovered_at=test_article.fetched_at,
    )

    test_evaluation = TechEvaluation(
        article=tech_article,
        popularity_score=85.0,
        quality_score=90.0,
        security_score=80.0,
        compatibility_score=88.0,
        ai_evaluation={
            'summary': 'Test evaluation',
            'pros': ['Good test'],
            'cons': []
        },
        ai_recommendation='Approved for testing'
    )

    # GitHub統合初期化
    github = GitHubIntegration(
        enable_pr=False,  # テスト時はPRを無効化
        enable_issue=True
    )

    print("\n=== Testing GitHub Issue Creation ===\n")
    issue_url = github.create_issue(test_article, test_evaluation)

    if issue_url:
        print(f"✅ Issue created: {issue_url}")
    else:
        print("❌ Issue creation failed")

if __name__ == '__main__':
    asyncio.run(test_github_integration())
```

## 📊 実装ロードマップ

### Phase 6.1: Issue作成実装（優先度: 高）

- [x] Issue作成ロジック設計
- [ ] `create_issue()`メソッド実装
- [ ] エラーハンドリング追加
- [ ] テストスクリプト作成
- [ ] 手動テスト実行

### Phase 6.2: PR作成実装（優先度: 高）

- [x] PR作成フロー設計
- [ ] ブランチ作成実装
- [ ] ファイルコミット実装
- [ ] PR作成実装
- [ ] テストスクリプト作成
- [ ] 手動テスト実行

### Phase 6.3: 統合テスト（優先度: 中）

- [ ] E2Eテストスクリプト作成
- [ ] エラーケーステスト
- [ ] リトライロジック実装
- [ ] ログ強化

### Phase 6.4: 本番運用準備（優先度: 中）

- [ ] 環境変数バリデーション
- [ ] エラー通知システム統合
- [ ] ドキュメント更新
- [ ] 運用ガイド作成

## 🔍 トラブルシューティング

### Issue/PR作成が失敗する

**原因**: GitHub Token権限不足

**解決策**:
1. PATの権限を確認（`repo`権限が必要）
2. トークンの有効期限を確認
3. リポジトリのアクセス権限を確認

### ブランチ作成が失敗する

**原因**: ブランチ名の衝突または無効な文字

**解決策**:
1. `_sanitize_branch_name()`でブランチ名を検証
2. 既存ブランチとの衝突チェック
3. タイムスタンプ追加で一意性確保

### ファイルコミットが失敗する

**原因**: パス不正またはエンコーディング問題

**解決策**:
1. ファイルパスを絶対パスで指定
2. UTF-8エンコーディング確認
3. ファイルサイズ制限確認（1MB以下推奨）

## 📚 関連ドキュメント

- [Phase 5: 自動採用フロー完了レポート](ADOPTION_WORKFLOW_PHASE5_COMPLETION.md)
- [統合MCP管理ガイド](UNIFIED_MCP_GUIDE.md)
- [GitHub MCP Server公式ドキュメント](https://github.com/modelcontextprotocol/servers/tree/main/src/github)

## 🎯 次のステップ

Phase 6完了後の拡張候補：

1. **自動レビューリクエスト** - チームメンバーへの自動アサイン
2. **CI/CD統合** - GitHub Actionsでの自動テスト
3. **ラベル管理** - リポジトリ固有のラベル自動作成
4. **マイルストーン設定** - 記事カテゴリ別のマイルストーン
5. **統計ダッシュボード** - Issue/PR作成状況の可視化

---

**作成日**: 2025年11月2日
**ステータス**: 実装ガイド完成・実装待機中
**システム**: Tech Auto-Adopter News Crawler System
