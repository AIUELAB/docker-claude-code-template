"""
Documentation Generator - ドキュメント自動生成エンジン

採用記事からMarkdownドキュメントを自動生成します。
"""

import logging
from datetime import datetime
from pathlib import Path
from typing import Optional

from ..models import TechEvaluation
from .models import NewsArticle

logger = logging.getLogger(__name__)


class DocumentationGenerator:
    """ドキュメント生成エンジン"""

    def __init__(
        self,
        output_dir: str = ".claude/resources/tech_articles",
        project_root: str = "."
    ):
        """
        初期化

        Args:
            output_dir: 出力ディレクトリ（プロジェクトルートからの相対パス）
            project_root: プロジェクトルート
        """
        self.project_root = Path(project_root)
        self.output_dir = self.project_root / output_dir
        self.output_dir.mkdir(parents=True, exist_ok=True)

        logger.info(f"✅ Documentation generator initialized: {self.output_dir}")

    def generate(
        self,
        article: NewsArticle,
        evaluation: TechEvaluation
    ) -> str:
        """
        記事からMarkdownドキュメントを生成

        Args:
            article: ニュース記事
            evaluation: 評価結果

        Returns:
            生成されたファイルのパス
        """
        # ファイル名生成（サイト名_日付_タイトル.md）
        date_str = datetime.now().strftime("%Y%m%d")
        safe_title = self._sanitize_filename(article.title)
        filename = f"{article.site}_{date_str}_{safe_title}.md"
        filepath = self.output_dir / filename

        # Markdownコンテンツ生成
        content = self._generate_markdown(article, evaluation)

        # ファイル書き込み
        filepath.write_text(content, encoding='utf-8')

        logger.info(f"✅ Documentation generated: {filepath}")
        return str(filepath)

    def _sanitize_filename(self, title: str, max_length: int = 50) -> str:
        """
        ファイル名として安全な文字列に変換

        Args:
            title: 元のタイトル
            max_length: 最大文字数

        Returns:
            安全なファイル名
        """
        # 使用不可文字を除去
        safe = "".join(c for c in title if c.isalnum() or c in (' ', '-', '_'))
        # 空白をアンダースコアに置換
        safe = safe.replace(' ', '_')
        # 最大長に制限
        safe = safe[:max_length]
        # 末尾のアンダースコアを除去
        safe = safe.rstrip('_')

        return safe if safe else "article"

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
            Markdownテキスト
        """
        # ヘッダー
        markdown = f"# {article.title}\n\n"

        # メタ情報
        markdown += "## メタ情報\n\n"
        markdown += f"- **ソース**: {article.site}\n"
        markdown += f"- **URL**: [{article.canonical_url}]({article.canonical_url})\n"

        if article.author:
            markdown += f"- **著者**: {article.author}\n"

        if article.published_at:
            markdown += f"- **公開日**: {article.published_at.strftime('%Y-%m-%d')}\n"

        markdown += f"- **発見日**: {article.fetched_at.strftime('%Y-%m-%d %H:%M')}\n"

        if article.tags:
            markdown += f"- **タグ**: {', '.join(article.tags)}\n"

        markdown += "\n"

        # 評価スコア
        markdown += "## 評価スコア\n\n"
        markdown += f"- **総合スコア**: {evaluation.total_score:.1f}/100\n"
        markdown += f"  - 人気度: {evaluation.popularity_score:.1f}/100\n"
        markdown += f"  - 品質: {evaluation.quality_score:.1f}/100\n"
        markdown += f"  - セキュリティ: {evaluation.security_score:.1f}/100\n"
        markdown += f"  - 互換性: {evaluation.compatibility_score:.1f}/100\n"
        markdown += f"- **採用推奨**: {'✅ Yes' if evaluation.should_adopt else '⏳ Review Required'}\n"
        markdown += "\n"

        # AI評価（存在する場合）
        if evaluation.ai_evaluation:
            markdown += "## AI評価\n\n"

            # AIレコメンデーション
            if evaluation.ai_recommendation:
                markdown += f"### 推奨事項\n\n{evaluation.ai_recommendation}\n\n"

            # AI評価詳細
            if 'summary' in evaluation.ai_evaluation:
                markdown += f"### 評価サマリー\n\n{evaluation.ai_evaluation['summary']}\n\n"

            if 'pros' in evaluation.ai_evaluation:
                markdown += "### 長所\n\n"
                for pro in evaluation.ai_evaluation['pros']:
                    markdown += f"- {pro}\n"
                markdown += "\n"

            if 'cons' in evaluation.ai_evaluation:
                markdown += "### 短所\n\n"
                for con in evaluation.ai_evaluation['cons']:
                    markdown += f"- {con}\n"
                markdown += "\n"

        # 記事要約
        if article.summary:
            markdown += "## 要約\n\n"
            markdown += f"{article.summary}\n\n"

        # 本文（存在する場合）
        if article.content_text:
            markdown += "## 本文\n\n"
            # 長すぎる場合は省略
            content = article.content_text
            if len(content) > 5000:
                content = content[:5000] + "\n\n...(省略)..."
            markdown += f"{content}\n\n"

        # 画像（存在する場合）
        if article.hero_image_url:
            markdown += "## 画像\n\n"
            markdown += f"![Hero Image]({article.hero_image_url})\n\n"

        # フッター
        markdown += "---\n\n"
        markdown += f"*自動生成日時: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*\n"
        markdown += "*Tech Auto-Adopter News Crawler System*\n"

        return markdown

    def generate_index(self) -> str:
        """
        採用記事の一覧インデックスを生成

        Returns:
            インデックスファイルのパス
        """
        index_path = self.output_dir / "INDEX.md"

        # すべてのMarkdownファイルを取得
        md_files = sorted(self.output_dir.glob("*.md"))
        md_files = [f for f in md_files if f.name != "INDEX.md"]

        # インデックス作成
        content = "# Tech Articles Index\n\n"
        content += f"**Total Articles**: {len(md_files)}\n\n"
        content += "---\n\n"

        # サイト別グループ化
        by_site = {}
        for md_file in md_files:
            site = md_file.name.split('_')[0]
            if site not in by_site:
                by_site[site] = []
            by_site[site].append(md_file)

        for site, files in sorted(by_site.items()):
            content += f"## {site.upper()} ({len(files)} articles)\n\n"
            for md_file in sorted(files, reverse=True):
                # ファイル名から日付とタイトルを抽出
                parts = md_file.stem.split('_')
                if len(parts) >= 3:
                    date = parts[1]
                    title = '_'.join(parts[2:])
                    content += f"- [{title}](./{md_file.name}) - {date}\n"
            content += "\n"

        content += "---\n\n"
        content += f"*更新日時: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}*\n"

        index_path.write_text(content, encoding='utf-8')

        logger.info(f"✅ Index generated: {index_path}")
        return str(index_path)

    def get_stats(self) -> dict:
        """
        ドキュメント生成統計を取得

        Returns:
            統計情報
        """
        md_files = list(self.output_dir.glob("*.md"))
        md_files = [f for f in md_files if f.name != "INDEX.md"]

        # サイト別カウント
        by_site = {}
        for md_file in md_files:
            site = md_file.name.split('_')[0]
            by_site[site] = by_site.get(site, 0) + 1

        return {
            'total_documents': len(md_files),
            'by_site': by_site,
            'output_dir': str(self.output_dir),
        }
