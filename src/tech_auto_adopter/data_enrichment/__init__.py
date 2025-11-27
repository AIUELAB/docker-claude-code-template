"""
データ拡充モジュール
GitHub、Qiita、Zenn等のメタデータを取得
"""

from .github_enricher import GitHubEnricher

__all__ = ["GitHubEnricher"]
