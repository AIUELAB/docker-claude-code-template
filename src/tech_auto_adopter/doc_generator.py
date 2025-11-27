#!/usr/bin/env python3
"""
ドキュメント自動生成エンジン - AI活用によるドキュメント作成
"""

import logging
import os
from datetime import datetime
from pathlib import Path

import httpx

from .models import TechEvaluation
from .tests.test_runner import ComprehensiveTestResult

logger = logging.getLogger(__name__)


class DocGenerator:
    """
    ドキュメント自動生成エンジン

    Claude APIを使用してドキュメントを自動生成
    """

    def __init__(
        self,
        project_root: str = ".",
        anthropic_api_key: str | None = None,
    ) -> None:
        """
        初期化

        Args:
            project_root: プロジェクトルート
            anthropic_api_key: Anthropic APIキー（環境変数から取得可能）
        """
        self.project_root = Path(project_root)
        self.api_key = anthropic_api_key or os.getenv("ANTHROPIC_API_KEY")

        # 統計情報
        self.stats = {
            "docs_generated": 0,
            "examples_generated": 0,
            "api_calls": 0,
        }

    async def generate_complete_docs(
        self,
        evaluation: TechEvaluation,
        test_results: ComprehensiveTestResult,
    ) -> str:
        """
        完全なドキュメントを生成

        Args:
            evaluation: 技術評価結果
            test_results: テスト結果

        Returns:
            生成されたドキュメント（Markdown形式）
        """
        logger.info("📝 Generating complete documentation...")

        try:
            # 使用例を生成（AI活用）
            usage_example = await self._generate_usage_example(evaluation)

            # ドキュメント全体を構築
            doc_content = self._build_documentation(evaluation, test_results, usage_example)

            self.stats["docs_generated"] += 1
            logger.info("✅ Documentation generated successfully")

            return doc_content

        except Exception as e:
            logger.error(f"Failed to generate documentation: {e}")
            return self._build_fallback_documentation(evaluation, test_results)

    async def _generate_usage_example(self, evaluation: TechEvaluation) -> str:
        """
        AI使用して使用例を生成

        Args:
            evaluation: 技術評価結果

        Returns:
            使用例（コード）
        """
        logger.info("🤖 Generating usage example with AI...")

        article = evaluation.article
        package_name = article.package_name or article.title

        if not self.api_key:
            logger.warning("Anthropic API key not found, using fallback example")
            return self._generate_fallback_example(package_name)

        prompt = f"""以下のパッケージの使用例を生成してください：

パッケージ名: {package_name}
説明: {article.description}
カテゴリ: {article.category.value if article.category else 'N/A'}

要件:
1. 基本的な使い方（3-5行のコード）
2. AIUELABプロジェクトへの統合例（簡潔に）
3. エラーハンドリング
4. コメント付きでわかりやすく

Pythonコードブロックで提供してください。コメントは日本語で記述してください。
"""

        try:
            async with httpx.AsyncClient(timeout=60.0) as client:
                response = await client.post(
                    "https://api.anthropic.com/v1/messages",
                    headers={
                        "x-api-key": self.api_key,
                        "anthropic-version": "2023-06-01",
                        "content-type": "application/json",
                    },
                    json={
                        "model": "claude-3-5-sonnet-20241022",
                        "max_tokens": 1024,
                        "messages": [{"role": "user", "content": prompt}],
                    },
                )
                response.raise_for_status()
                data = response.json()

                self.stats["api_calls"] += 1
                self.stats["examples_generated"] += 1

                # Claude APIのレスポンスからコンテンツを抽出
                content = data.get("content", [])
                if content and len(content) > 0:
                    return content[0].get("text", "")

                return self._generate_fallback_example(package_name)

        except Exception as e:
            logger.warning(f"Failed to generate AI example: {e}")
            return self._generate_fallback_example(package_name)

    def _generate_fallback_example(self, package_name: str) -> str:
        """
        フォールバック用の使用例を生成

        Args:
            package_name: パッケージ名

        Returns:
            基本的な使用例
        """
        return f"""```python
# {package_name} 使用例

import {package_name}

# 基本的な使い方
# TODO: パッケージのドキュメントを参照して実装してください

# エラーハンドリング
try:
    # {package_name} の機能を実行
    pass
except Exception as e:
    print(f"Error: {{e}}")
```"""

    def _build_documentation(
        self,
        evaluation: TechEvaluation,
        test_results: ComprehensiveTestResult,
        usage_example: str,
    ) -> str:
        """
        ドキュメント全体を構築

        Args:
            evaluation: 技術評価結果
            test_results: テスト結果
            usage_example: 使用例

        Returns:
            完全なドキュメント
        """
        article = evaluation.article
        package_name = article.package_name or article.title

        doc = f"""# {package_name} - 技術導入ドキュメント

> Tech Auto-Adopter により自動生成
> 生成日時: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}

## 📋 概要

{article.description or '説明なし'}

- **ソース**: {article.source.value}
- **カテゴリ**: {article.category.value if article.category else 'N/A'}
- **発見日時**: {article.discovered_at.strftime('%Y-%m-%d %H:%M:%S')}

## 📊 評価スコア

| 項目 | スコア | 評価 |
|------|--------|------|
| 人気度 | {evaluation.popularity_score:.1f}/100 | {self._get_score_label(evaluation.popularity_score)} |
| 品質 | {evaluation.quality_score:.1f}/100 | {self._get_score_label(evaluation.quality_score)} |
| セキュリティ | {evaluation.security_score:.1f}/100 | {self._get_score_label(evaluation.security_score)} |
| 適合性 | {evaluation.compatibility_score:.1f}/100 | {self._get_score_label(evaluation.compatibility_score)} |
| **総合** | **{evaluation.total_score:.1f}/100** | **{self._get_score_label(evaluation.total_score)}** |

## 🚀 インストール

```bash
pip install {package_name}
```

または requirements.txt に追加:

```
{package_name}=={article.package_version if article.package_version else 'latest'}
```

## 💡 使用例

{usage_example}

## 🧪 テスト結果

### サンドボックステスト
- **ステータス**: {'✅ 成功' if test_results.sandbox_result.success else '❌ 失敗'}
- **メッセージ**: {test_results.sandbox_result.message}
- **実行時間**: {test_results.sandbox_result.duration:.2f}秒

### 互換性チェック
- **ステータス**: {'✅ 互換' if test_results.compatibility_result.compatible else '⚠️ 競合あり'}
- **メッセージ**: {test_results.compatibility_result.message}
"""

        if test_results.compatibility_result.conflicts:
            doc += "\n**競合:**\n"
            for conflict in test_results.compatibility_result.conflicts:
                doc += f"- {conflict}\n"

        if test_results.compatibility_result.warnings:
            doc += "\n**警告:**\n"
            for warning in test_results.compatibility_result.warnings:
                doc += f"- {warning}\n"

        doc += f"""
### パフォーマンステスト
- **インポート時間**: {test_results.performance_metrics.import_time:.3f}秒
- **メモリ使用量**: {test_results.performance_metrics.memory_usage:.2f}MB
- **パッケージサイズ**: {test_results.performance_metrics.package_size:.2f}MB
- **起動オーバーヘッド**: {test_results.performance_metrics.startup_overhead:.3f}秒
- **許容範囲**: {'✅ YES' if test_results.performance_metrics.is_acceptable else '⚠️ NO'}

### 総合判定
- **全テスト合格**: {'✅ YES' if test_results.all_tests_passed else '❌ NO'}
- **導入推奨**: {'✅ YES' if test_results.adoption_recommended else '⚠️ REVIEW REQUIRED'}
"""

        if test_results.failure_reasons:
            doc += "\n**失敗理由:**\n"
            for reason in test_results.failure_reasons:
                doc += f"- {reason}\n"

        doc += f"""
## 🔗 参考リンク

- 記事: {article.url}
"""

        if article.github_url:
            doc += f"- GitHub: {article.github_url}\n"
            if article.github_stars > 0:
                doc += f"  - スター数: {article.github_stars} ⭐\n"
            if article.github_forks > 0:
                doc += f"  - フォーク数: {article.github_forks}\n"

        doc += f"""
## 📝 AI評価コメント

{evaluation.ai_recommendation or '評価コメントなし'}

## ⚠️ 注意事項

- 本ドキュメントは Tech Auto-Adopter により自動生成されました
- 実際の導入前に公式ドキュメントを確認してください
- セキュリティとライセンスを必ず確認してください

---

📊 評価スコア: {evaluation.total_score:.1f}/100
🤖 自動生成: Tech Auto-Adopter
📅 生成日時: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}
"""

        return doc

    def _build_fallback_documentation(
        self,
        evaluation: TechEvaluation,
        test_results: ComprehensiveTestResult,
    ) -> str:
        """
        フォールバック用のドキュメントを生成

        Args:
            evaluation: 技術評価結果
            test_results: テスト結果

        Returns:
            基本的なドキュメント
        """
        return self._build_documentation(
            evaluation,
            test_results,
            self._generate_fallback_example(evaluation.article.package_name or "package"),
        )

    def _get_score_label(self, score: float) -> str:
        """
        スコアからラベルを取得

        Args:
            score: スコア（0-100）

        Returns:
            ラベル
        """
        # スコア評価の閾値
        score_excellent = 80.0
        score_good = 70.0
        score_fair = 60.0
        score_needs_improvement = 50.0

        if score >= score_excellent:
            return "優秀"
        elif score >= score_good:
            return "良好"
        elif score >= score_fair:
            return "可"
        elif score >= score_needs_improvement:
            return "要改善"
        else:
            return "不十分"

    async def update_readme(
        self,
        evaluation: TechEvaluation,
    ) -> None:
        """
        README.mdを更新

        Args:
            evaluation: 技術評価結果
        """
        logger.info("📝 Updating README.md...")

        readme_path = self.project_root / "README.md"

        if not readme_path.exists():
            logger.warning("README.md not found, skipping update")
            return

        try:
            content = readme_path.read_text(encoding="utf-8")
            package_name = evaluation.article.package_name or evaluation.article.title

            # 新規技術セクションを追加
            new_section = f"""
### {package_name}

{evaluation.article.description or '説明なし'}

- **評価スコア**: {evaluation.total_score:.1f}/100
- **カテゴリ**: {evaluation.article.category.value if evaluation.article.category else 'N/A'}
- **ソース**: [{evaluation.article.source.value}]({evaluation.article.url})
"""

            if evaluation.article.github_url:
                new_section += f"- **GitHub**: {evaluation.article.github_url} ⭐{evaluation.article.github_stars}\n"

            # "## 新規導入技術" セクションを探して追加
            if "## 新規導入技術" not in content:
                content += "\n\n## 新規導入技術\n"

            # セクションの後に追加
            lines = content.split("\n")
            new_lines: list[str] = []
            found_section = False

            for line in lines:
                new_lines.append(line)
                if line.strip() == "## 新規導入技術" and not found_section:
                    new_lines.append(new_section)
                    found_section = True

            readme_path.write_text("\n".join(new_lines), encoding="utf-8")
            logger.info("✅ README.md updated")

        except Exception as e:
            logger.error(f"Failed to update README.md: {e}")

    async def generate_changelog_entry(
        self,
        evaluation: TechEvaluation,
    ) -> str:
        """
        CHANGELOGエントリを生成

        Args:
            evaluation: 技術評価結果

        Returns:
            CHANGELOGエントリ（Markdown形式）
        """
        package_name = evaluation.article.package_name or evaluation.article.title
        today = datetime.now().strftime("%Y-%m-%d")

        entry = f"""### Added

- **{package_name}**: {evaluation.article.description or '新技術導入'}
  - 評価スコア: {evaluation.total_score:.1f}/100
  - ソース: [{evaluation.article.source.value}]({evaluation.article.url})
  - 発見日: {today}
  - カテゴリ: {evaluation.article.category.value if evaluation.article.category else 'N/A'}
"""

        return entry

    async def update_changelog(
        self,
        evaluation: TechEvaluation,
    ) -> None:
        """
        CHANGELOG.mdを更新

        Args:
            evaluation: 技術評価結果
        """
        logger.info("📝 Updating CHANGELOG.md...")

        changelog_path = self.project_root / "CHANGELOG.md"

        if not changelog_path.exists():
            logger.warning("CHANGELOG.md not found, creating new one")
            changelog_path.write_text("# Changelog\n\n## [Unreleased]\n\n", encoding="utf-8")

        try:
            content = changelog_path.read_text(encoding="utf-8")
            entry = await self.generate_changelog_entry(evaluation)

            # [Unreleased] セクションを探して追加
            if "## [Unreleased]" in content:
                lines = content.split("\n")
                new_lines: list[str] = []

                for i, line in enumerate(lines):
                    new_lines.append(line)
                    if line.strip() == "## [Unreleased]":
                        # 次の行が空行でない場合は空行を追加
                        if i + 1 < len(lines) and lines[i + 1].strip():
                            new_lines.append("")
                        new_lines.append(entry)

                changelog_path.write_text("\n".join(new_lines), encoding="utf-8")
            else:
                # [Unreleased] セクションがない場合は追加
                content = f"# Changelog\n\n## [Unreleased]\n\n{entry}\n\n{content}"
                changelog_path.write_text(content, encoding="utf-8")

            logger.info("✅ CHANGELOG.md updated")

        except Exception as e:
            logger.error(f"Failed to update CHANGELOG.md: {e}")

    def get_stats(self) -> dict:
        """統計情報を取得"""
        return self.stats.copy()
