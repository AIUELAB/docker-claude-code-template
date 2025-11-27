"""
News Crawler データモデル
"""

from dataclasses import dataclass, field
from datetime import datetime
from typing import Optional
import hashlib


@dataclass
class NewsArticle:
    """ニュース記事モデル（既存DBスキーマに対応）"""

    # 基本情報
    canonical_url: str
    url: str
    site: str  # 'openai', 'cursor', 'anthropic'
    lang: str  # 'ja', 'en'
    title: str

    # コンテンツ
    summary: Optional[str] = None
    content_text: Optional[str] = None
    content_html: Optional[str] = None

    # メタデータ
    author: Optional[str] = None
    tags: list[str] = field(default_factory=list)
    published_at: Optional[datetime] = None
    updated_at: Optional[datetime] = None

    # 画像・メタ
    hero_image_url: Optional[str] = None
    og_meta: dict = field(default_factory=dict)
    twitter_meta: dict = field(default_factory=dict)

    # 読了時間（推定）
    reading_time: Optional[int] = None

    # ハッシュ（重複検出用）
    hash_content: Optional[str] = None
    hash_main: Optional[str] = None

    # HTTP キャッシュ
    etag: Optional[str] = None
    last_modified: Optional[str] = None

    # メタ情報
    source_type: str = 'rss'  # 'rss', 'sitemap', 'html', 'api'
    extraction_confidence: float = 1.0
    fetched_at: datetime = field(default_factory=datetime.now)

    def generate_id(self) -> str:
        """記事IDを生成（canonical_urlのハッシュ）"""
        return hashlib.sha256(self.canonical_url.encode()).hexdigest()[:32]

    def generate_hashes(self):
        """コンテンツハッシュを生成"""
        import re

        # content_textがある場合の通常処理
        if self.content_text:
            # 正規化（空白統一、小文字化）
            normalized = re.sub(r'\s+', ' ', self.content_text).strip().lower()
            self.hash_content = hashlib.sha256(normalized.encode()).hexdigest()

            # 主要部分ハッシュ（タイトル+要約+先頭500文字）
            main_text = f"{self.title} {self.summary or ''} {normalized[:500]}"
            self.hash_main = hashlib.sha256(main_text.encode()).hexdigest()
        else:
            # content_textがない場合のフォールバック
            # タイトル+要約+URLからハッシュ生成
            fallback_text = f"{self.title} {self.summary or ''} {self.canonical_url}"
            normalized = re.sub(r'\s+', ' ', fallback_text).strip().lower()
            self.hash_content = hashlib.sha256(normalized.encode()).hexdigest()
            self.hash_main = hashlib.sha256(f"{self.title} {self.summary or ''}".encode()).hexdigest()

    def estimate_reading_time(self):
        """読了時間を推定"""
        if not self.content_text:
            return

        # 日本語：600文字/分、英語：200単語/分
        if self.lang == 'ja':
            chars = len(self.content_text)
            self.reading_time = max(1, chars // 600)
        else:
            words = len(self.content_text.split())
            self.reading_time = max(1, words // 200)

    def to_db_dict(self) -> dict:
        """DB保存用の辞書に変換"""
        import json

        return {
            'id': self.generate_id(),
            'canonical_url': self.canonical_url,
            'url': self.url,
            'site': self.site,
            'lang': self.lang,
            'title': self.title,
            'author': self.author,
            'tags': json.dumps(self.tags) if self.tags else '[]',
            'published_at': self.published_at.isoformat() if self.published_at else None,
            'updated_at': self.updated_at.isoformat() if self.updated_at else None,
            'fetched_at': self.fetched_at.isoformat(),
            'summary': self.summary,
            'content_text': self.content_text,
            'content_html': self.content_html,
            'hero_image_url': self.hero_image_url,
            'og_meta': json.dumps(self.og_meta) if self.og_meta else '{}',
            'twitter_meta': json.dumps(self.twitter_meta) if self.twitter_meta else '{}',
            'reading_time': self.reading_time,
            'hash_content': self.hash_content,
            'hash_main': self.hash_main,
            'etag': self.etag,
            'last_modified': self.last_modified,
            'source_type': self.source_type,
            'extraction_confidence': self.extraction_confidence,
            'created_at': datetime.now().isoformat()
        }


@dataclass
class CrawlResult:
    """クローリング結果"""

    site: str
    success: bool
    articles_found: int = 0
    articles_new: int = 0
    articles_updated: int = 0
    articles_skipped: int = 0
    errors: list[str] = field(default_factory=list)
    duration_seconds: float = 0.0

    def to_dict(self) -> dict:
        """辞書形式に変換"""
        return {
            'site': self.site,
            'success': self.success,
            'articles_found': self.articles_found,
            'articles_new': self.articles_new,
            'articles_updated': self.articles_updated,
            'articles_skipped': self.articles_skipped,
            'errors': self.errors,
            'duration_seconds': self.duration_seconds
        }
