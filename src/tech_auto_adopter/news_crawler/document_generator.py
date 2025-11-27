"""
Document Generator - 記事ドキュメント生成

採用記事をMarkdown形式のドキュメントとして生成します。
"""

import logging
from datetime import datetime
from pathlib import Path
from typing import Optional

from ..models import TechEvaluation
from .models import NewsArticle

logger = logging.getLogger(__name__)


class DocumentGenerator:
    """記事ドキュメント生成クラス"""

    def __init__(self, output_dir: str = ".claude/resources/tech_articles"):
        """
        初期化

        Args:
            output_dir: 出力ディレクトリ
        """
        self.output_dir = Path(output_dir)
        self.output_dir.mkdir(exist_ok=True, parents=True)

        logger.info(f"✅ Document generator initialized: {self.output_dir}")

    def generate_document(
        self,
        article: NewsArticle,
        evaluation: TechEvaluation,
        filename: Optional[str] = None
    ) -> Path:
        """
        記事ドキュメントを生成

        Args:
            article: ニュース記事
            evaluation: 評価結果
            filename: ファイル名（省略時は自動生成）

        Returns:
            生成されたファイルのパス
        """
        # ファイル名生成
        if not filename:
            safe_title = self._sanitize_filename(article.title)
            date_str = datetime.now().strftime("%Y%m%d")
            filename = f"{article.site}_{date_str}_{safe_title}.md"

        filepath = self.output_dir / filename

        # ドキュメント内容生成
        content = self._generate_markdown(article, evaluation)

        # ファイル書き込み
        with open(filepath, 'w', encoding='utf-8') as f:
            f.write(content)

        logger.info(f"✅ Document generated: {filepath}")
        return filepath

    def _generate_markdown(
        self,
        article: NewsArticle,
        evaluation: TechEvaluation
    ) -> str:
        """
        Markdownコンテンツを生成

        Args:
            article: ニュース記事
            evaluation: 評価結果

        Returns:
            Markdown文字列
        """
        # フロントマター
        content = "---\n"
        content += f"title: \"{article.title}\"\n"
        content += f"url: {article.canonical_url}\n"
        content += f"source: {article.site}\n"
        content += f"lang: {article.lang}\n"

        if article.published_at:
            content += f"published_at: {article.published_at.isoformat()}\n"

        content += f"fetched_at: {article.fetched_at.isoformat()}\n"
        content += f"evaluation_score: {evaluation.total_score:.1f}\n"
        content += f"adopted: {evaluation.should_adopt}\n"

        if article.tags:
            content += f"tags:\n"
            for tag in article.tags:
                content += f"  - {tag}\n"

        content += "---\n\n"

        # タイトル
        content += f"# {article.title}\n\n"

        # メタデータセクション
        content += "## 📋 記事情報\n\n"
        content += f"- **ソース**: {article.site}\n"
        content += f"- **URL**: {article.canonical_url}\n"
        content += f"- **言語**: {article.lang}\n"

        if article.author:
            content += f"- **著者**: {article.author}\n"

        if article.published_at:
            content += f"- **公開日**: {article.published_at.strftime('%Y-%m-%d')}\n"

        content += f"- **取得日**: {article.fetched_at.strftime('%Y-%m-%d')}\n"

        if article.reading_time:
            content += f"- **読了時間**: 約{article.reading_time}分\n"

        content += "\n"

        # 評価セクション
        content += "## 📊 評価スコア\n\n"
        content += f"- **総合スコア**: {evaluation.total_score:.1f}/100\n"
        content += f"- **採用判定**: {'✅ 採用推奨' if evaluation.should_adopt else '⏳ 要レビュー'}\n\n"

        content += "### スコア内訳\n\n"
        content += f"- **人気度**: {evaluation.popularity_score:.1f}/100\n"
        content += f"- **品質**: {evaluation.quality_score:.1f}/100\n"
        content += f"- **セキュリティ**: {evaluation.security_score:.1f}/100\n"
        content += f"- **互換性**: {evaluation.compatibility_score:.1f}/100\n\n"

        # 要約セクション
        if article.summary:
            content += "## 📝 要約\n\n"
            content += f"{article.summary}\n\n"

        # 本文セクション
        if article.content_text:
            content += "## 📄 本文\n\n"
            # 最初の1000文字のみ（全文は長すぎる可能性があるため）
            text = article.content_text[:1000]
            if len(article.content_text) > 1000:
                text += "\n\n...(省略)...\n"
            content += f"{text}\n\n"

        # AI評価セクション
        if evaluation.ai_evaluation:
            content += "## 🤖 AI評価\n\n"

            if evaluation.ai_evaluation.get('summary'):
                content += f"**概要**: {evaluation.ai_evaluation['summary']}\n\n"

            if evaluation.ai_evaluation.get('pros'):
                content += "### ✅ 長所\n\n"
                for pro in evaluation.ai_evaluation['pros']:
                    content += f"- {pro}\n"
                content += "\n"

            if evaluation.ai_evaluation.get('cons'):
                content += "### ⚠️ 注意点\n\n"
                for con in evaluation.ai_evaluation['cons']:
                    content += f"- {con}\n"
                content += "\n"

        if evaluation.ai_recommendation:
            content += f"**推奨事項**: {evaluation.ai_recommendation}\n\n"

        # タグセクション
        if article.tags:
            content += "## 🏷️ タグ\n\n"
            content += ", ".join(f"`{tag}`" for tag in article.tags)
            content += "\n\n"

        # フッター
        content += "---\n\n"
        content += f"*このドキュメントは Tech Auto-Adopter News Crawler System により自動生成されました。*\n"
        content += f"*生成日時: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*\n"

        return content

    def _sanitize_filename(self, title: str, max_length: int = 50) -> str:
        """
        ファイル名として安全な文字列に変換

        Args:
            title: 元のタイトル
            max_length: 最大文字数

        Returns:
            安全なファイル名
        """
        # 使用可能文字のみ残す
        safe = "".join(c for c in title if c.isalnum() or c in (' ', '-', '_'))
        # 空白をアンダースコアに置換
        safe = safe.replace(' ', '_')
        # 連続アンダースコアを1つに
        while '__' in safe:
            safe = safe.replace('__', '_')
        # 最大長に制限
        safe = safe[:max_length]
        # 末尾のアンダースコアを除去
        safe = safe.strip('_')

        return safe.lower() if safe else "article"
