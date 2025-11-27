#!/usr/bin/env python3
"""
PR自動作成エンジン - GitHub APIを使用した自動PR生成
"""

import logging
import os
import subprocess
from datetime import datetime
from pathlib import Path

import httpx

from .models import AdoptionResult, TechEvaluation
from .tests.test_runner import ComprehensiveTestResult

logger = logging.getLogger(__name__)


class PRCreator:
    """
    PR自動作成エンジン

    GitHub APIを使用して導入PRを自動生成
    """

    def __init__(
        self,
        project_root: str = ".",
        github_token: str | None = None,
        repo_owner: str | None = None,
        repo_name: str | None = None,
    ) -> None:
        """
        初期化

        Args:
            project_root: プロジェクトルート
            github_token: GitHubトークン（環境変数から取得可能）
            repo_owner: リポジトリオーナー
            repo_name: リポジトリ名
        """
        self.project_root = Path(project_root)
        self.github_token = github_token or os.getenv("GITHUB_TOKEN") or os.getenv("GITHUB_PAT")
        self.repo_owner = repo_owner or self._detect_repo_owner()
        self.repo_name = repo_name or self._detect_repo_name()

        # 統計情報
        self.stats = {
            "prs_created": 0,
            "prs_failed": 0,
            "branches_created": 0,
        }

    def _detect_repo_owner(self) -> str:
        """Gitリポジトリからオーナーを検出"""
        # 最小パーツ数（owner/repoの場合は2）
        MIN_URL_PARTS = 2

        try:
            result = subprocess.run(
                ["git", "remote", "get-url", "origin"],
                capture_output=True,
                text=True,
                check=True,
                cwd=self.project_root,
            )
            remote_url = result.stdout.strip()

            # git@github.com:owner/repo.git or https://github.com/owner/repo.git
            if "github.com" in remote_url:
                parts = remote_url.replace(".git", "").split("/")
                if len(parts) >= MIN_URL_PARTS:
                    return parts[-2].split(":")[-1]
        except Exception as e:
            logger.warning(f"Failed to detect repo owner: {e}")

        return "unknown"

    def _detect_repo_name(self) -> str:
        """Gitリポジトリからリポジトリ名を検出"""
        try:
            result = subprocess.run(
                ["git", "remote", "get-url", "origin"],
                capture_output=True,
                text=True,
                check=True,
                cwd=self.project_root,
            )
            remote_url = result.stdout.strip()

            # git@github.com:owner/repo.git or https://github.com/owner/repo.git
            if "github.com" in remote_url:
                parts = remote_url.replace(".git", "").split("/")
                if len(parts) >= 1:
                    return parts[-1]
        except Exception as e:
            logger.warning(f"Failed to detect repo name: {e}")

        return "unknown"

    async def create_adoption_pr(
        self,
        evaluation: TechEvaluation,
        test_results: ComprehensiveTestResult,
        docs_content: str = "",
    ) -> AdoptionResult:
        """
        導入PRを自動作成

        Args:
            evaluation: 技術評価結果
            test_results: 包括的テスト結果
            docs_content: 生成されたドキュメント

        Returns:
            導入結果（PRのURL含む）
        """
        logger.info(f"🚀 Creating adoption PR for: {evaluation.article.title}")

        result = AdoptionResult(evaluation=evaluation)

        try:
            # 1. ブランチ作成
            branch_name = await self._create_branch(evaluation)
            result.status = "testing"

            # 2. 変更をコミット
            await self._commit_changes(evaluation, test_results, docs_content)
            result.integration_completed = True

            # 3. GitHub APIでPR作成
            pr_data = await self._create_github_pr(evaluation, test_results, branch_name)

            if pr_data:
                result.pr_created = True
                result.pr_url = pr_data.get("html_url")
                result.pr_number = pr_data.get("number")
                result.status = "integrated"
                self.stats["prs_created"] += 1

                logger.info(f"✅ PR created: {result.pr_url}")
            else:
                result.status = "failed"
                result.error_message = "Failed to create GitHub PR"
                self.stats["prs_failed"] += 1

        except Exception as e:
            logger.error(f"❌ Failed to create PR: {e}")
            result.status = "failed"
            result.error_message = str(e)
            self.stats["prs_failed"] += 1

        return result

    async def _create_branch(self, evaluation: TechEvaluation) -> str:
        """
        新しいブランチを作成

        Args:
            evaluation: 技術評価結果

        Returns:
            作成されたブランチ名
        """
        package_name = evaluation.article.package_name or evaluation.article.title
        safe_name = package_name.lower().replace(" ", "-").replace("/", "-")
        timestamp = datetime.now().strftime("%Y%m%d-%H%M%S")
        branch_name = f"feat/tech-adopt-{safe_name}-{timestamp}"

        logger.info(f"📝 Creating branch: {branch_name}")

        try:
            # 現在のブランチを確認
            subprocess.run(  # noqa: ASYNC101
                ["git", "checkout", "-b", branch_name],
                check=True,
                cwd=self.project_root,
                capture_output=True,
            )

            self.stats["branches_created"] += 1
            logger.info(f"✅ Branch created: {branch_name}")

            return branch_name

        except subprocess.CalledProcessError as e:
            logger.error(f"Failed to create branch: {e}")
            raise

    async def _commit_changes(
        self,
        evaluation: TechEvaluation,
        test_results: ComprehensiveTestResult,
        docs_content: str,
    ) -> None:
        """
        変更をコミット

        Args:
            evaluation: 技術評価結果
            test_results: テスト結果
            docs_content: ドキュメント内容
        """
        logger.info("📝 Committing changes...")

        try:
            # requirements.txtを更新
            await self._update_requirements(evaluation)

            # ドキュメントを作成
            if docs_content:
                docs_path = self.project_root / "docs" / "tech_adoptions"
                docs_path.mkdir(parents=True, exist_ok=True)

                package_name = evaluation.article.package_name or "package"
                doc_file = docs_path / f"{package_name}.md"
                doc_file.write_text(docs_content, encoding="utf-8")

                logger.info(f"📄 Created documentation: {doc_file}")

            # Git add
            subprocess.run(  # noqa: ASYNC101
                ["git", "add", "."],
                check=True,
                cwd=self.project_root,
                capture_output=True,
            )

            # コミットメッセージ作成
            commit_message = self._generate_commit_message(evaluation, test_results)

            # Git commit
            subprocess.run(  # noqa: ASYNC101
                ["git", "commit", "-m", commit_message],
                check=True,
                cwd=self.project_root,
                capture_output=True,
            )

            logger.info("✅ Changes committed")

        except subprocess.CalledProcessError as e:
            logger.error(f"Failed to commit changes: {e}")
            raise

    async def _update_requirements(self, evaluation: TechEvaluation) -> None:
        """
        requirements.txtを更新

        Args:
            evaluation: 技術評価結果
        """
        requirements_file = self.project_root / "requirements.txt"

        if not requirements_file.exists():
            logger.warning("requirements.txt not found, skipping update")
            return

        package_name = evaluation.article.package_name
        package_version = evaluation.article.package_version

        if not package_name:
            logger.warning("Package name not found, skipping requirements update")
            return

        # 既存の内容を読み込み
        content = requirements_file.read_text()
        lines = content.splitlines()

        # 新しいパッケージを追加
        package_spec = f"{package_name}=={package_version}" if package_version else package_name

        # 既に存在するかチェック
        if any(package_name in line for line in lines):
            logger.info(f"Package {package_name} already in requirements.txt")
            return

        # 追加
        lines.append(package_spec)
        requirements_file.write_text("\n".join(lines) + "\n", encoding="utf-8")

        logger.info(f"✅ Added {package_spec} to requirements.txt")

    def _generate_commit_message(
        self,
        evaluation: TechEvaluation,
        test_results: ComprehensiveTestResult,
    ) -> str:
        """
        コミットメッセージを生成

        Args:
            evaluation: 技術評価結果
            test_results: テスト結果

        Returns:
            コミットメッセージ
        """
        package_name = evaluation.article.package_name or evaluation.article.title
        score = evaluation.total_score

        message = f"""feat(tech-adoption): Add {package_name}

Tech Auto-Adopter automatic adoption

Evaluation Score: {score:.1f}/100
- Popularity: {evaluation.popularity_score:.1f}/100
- Quality: {evaluation.quality_score:.1f}/100
- Security: {evaluation.security_score:.1f}/100
- Compatibility: {evaluation.compatibility_score:.1f}/100

Test Results:
✅ Sandbox: {'PASSED' if test_results.sandbox_result.success else 'FAILED'}
✅ Compatibility: {'PASSED' if test_results.compatibility_result.compatible else 'FAILED'}
✅ Performance: {'ACCEPTABLE' if test_results.performance_metrics.is_acceptable else 'NEEDS REVIEW'}

Source: {evaluation.article.url}

🤖 Generated by Tech Auto-Adopter
"""
        return message

    async def _create_github_pr(
        self,
        evaluation: TechEvaluation,
        test_results: ComprehensiveTestResult,
        branch_name: str,
    ) -> dict | None:
        """
        GitHub APIでPRを作成

        Args:
            evaluation: 技術評価結果
            test_results: テスト結果
            branch_name: ブランチ名

        Returns:
            PR情報（辞書形式）
        """
        if not self.github_token:
            logger.warning("GitHub token not found, skipping PR creation")
            return None

        logger.info("🔄 Creating GitHub PR...")

        # まずブランチをプッシュ
        try:
            subprocess.run(  # noqa: ASYNC101
                ["git", "push", "-u", "origin", branch_name],
                check=True,
                cwd=self.project_root,
                capture_output=True,
            )
            logger.info(f"✅ Pushed branch: {branch_name}")
        except subprocess.CalledProcessError as e:
            logger.error(f"Failed to push branch: {e}")
            return None

        # PR作成
        pr_body = self._generate_pr_body(evaluation, test_results)
        package_name = evaluation.article.package_name or evaluation.article.title

        pr_data = {
            "title": f"🚀 Tech Auto-Adopter: Add {package_name}",
            "body": pr_body,
            "head": branch_name,
            "base": "main",
        }

        url = f"https://api.github.com/repos/{self.repo_owner}/{self.repo_name}/pulls"
        headers = {
            "Authorization": f"token {self.github_token}",
            "Accept": "application/vnd.github.v3+json",
        }

        try:
            async with httpx.AsyncClient(timeout=30.0) as client:
                response = await client.post(url, json=pr_data, headers=headers)
                response.raise_for_status()
                return response.json()

        except httpx.HTTPStatusError as e:
            logger.error(f"GitHub API error: {e.response.status_code} - {e.response.text}")
            return None
        except Exception as e:
            logger.error(f"Failed to create PR: {e}")
            return None

    def _generate_pr_body(
        self,
        evaluation: TechEvaluation,
        test_results: ComprehensiveTestResult,
    ) -> str:
        """
        PR本文を生成

        Args:
            evaluation: 技術評価結果
            test_results: テスト結果

        Returns:
            PR本文（Markdown形式）
        """
        article = evaluation.article
        package_name = article.package_name or article.title

        # テスト結果のステータス
        sandbox_status = "✅" if test_results.sandbox_result.success else "❌"
        compat_status = "✅" if test_results.compatibility_result.compatible else "⚠️"
        perf_status = "✅" if test_results.performance_metrics.is_acceptable else "⚠️"

        body = f"""# 🚀 Tech Auto-Adopter: {package_name} 導入提案

## 📊 評価結果

| 項目 | スコア |
|------|--------|
| 人気度 | {evaluation.popularity_score:.1f}/100 |
| 品質 | {evaluation.quality_score:.1f}/100 |
| セキュリティ | {evaluation.security_score:.1f}/100 |
| 適合性 | {evaluation.compatibility_score:.1f}/100 |
| **総合** | **{evaluation.total_score:.1f}/100** {'✅' if evaluation.should_adopt else '⚠️'} |

## 🔍 発見情報

- **ソース**: {article.source.value} ([記事リンク]({article.url}))
- **カテゴリ**: {article.category.value if article.category else 'N/A'}
- **発見日時**: {article.discovered_at.strftime('%Y-%m-%d %H:%M:%S')}
"""

        if article.github_url:
            body += f"- **GitHub**: {article.github_url}\n"
            if article.github_stars > 0:
                body += f"- **GitHubスター**: {article.github_stars} ⭐\n"

        body += f"""
## 🧪 テスト結果

### サンドボックステスト
{sandbox_status} インストール・インポート: {test_results.sandbox_result.message}
- 実行時間: {test_results.sandbox_result.duration:.2f}秒

### 互換性チェック
{compat_status} 既存依存関係との互換性: {test_results.compatibility_result.message}
"""

        if test_results.compatibility_result.conflicts:
            body += "\n**⚠️ 競合検出:**\n"
            for conflict in test_results.compatibility_result.conflicts:
                body += f"- {conflict}\n"

        if test_results.compatibility_result.warnings:
            body += "\n**警告:**\n"
            for warning in test_results.compatibility_result.warnings:
                body += f"- {warning}\n"

        body += f"""
### パフォーマンステスト
{perf_status} パフォーマンス影響
- インポート時間: {test_results.performance_metrics.import_time:.3f}秒
- メモリ使用量: {test_results.performance_metrics.memory_usage:.2f}MB
- パッケージサイズ: {test_results.performance_metrics.package_size:.2f}MB
- 起動オーバーヘッド: {test_results.performance_metrics.startup_overhead:.3f}秒

### 総合判定
- 全テスト合格: {'✅ YES' if test_results.all_tests_passed else '❌ NO'}
- 導入推奨: {'✅ YES' if test_results.adoption_recommended else '⚠️ REVIEW REQUIRED'}
"""

        if test_results.failure_reasons:
            body += "\n**失敗理由:**\n"
            for reason in test_results.failure_reasons:
                body += f"- {reason}\n"

        body += f"""
## 📚 変更内容

### 依存関係
```diff
+ {package_name}=={article.package_version if article.package_version else 'latest'}
```

### 更新ファイル
- [x] requirements.txt 更新
- [x] ドキュメント作成

## 🔗 参考情報

- 記事: {article.url}
"""

        if article.github_url:
            body += f"- GitHub: {article.github_url}\n"

        body += f"""
## ✅ レビューチェックリスト

- [ ] 評価スコアを確認（総合 {evaluation.total_score:.1f}/100）
- [ ] テスト結果を確認（全テスト: {'合格' if test_results.all_tests_passed else '要確認'}）
- [ ] セキュリティリスクを評価
- [ ] ライセンス互換性を確認
- [ ] 使用目的と必要性を検討

---

🤖 Generated by Tech Auto-Adopter
📊 総合評価: {evaluation.total_score:.1f}/100 点
🕐 生成日時: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
"""

        return body

    def get_stats(self) -> dict:
        """統計情報を取得"""
        return {
            **self.stats,
            "success_rate": (
                self.stats["prs_created"] / (self.stats["prs_created"] + self.stats["prs_failed"])
                if (self.stats["prs_created"] + self.stats["prs_failed"]) > 0
                else 0.0
            ),
        }
