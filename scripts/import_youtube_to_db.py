#!/usr/bin/env python3
"""
YouTube discoveries キャッシュをデータベースにインポート

.tech_cache/youtube_discoveries.jsonl から YouTube動画データを読み込み、
discoveryテーブルに保存します。
"""

import asyncio
import json
import sys
from datetime import datetime
from pathlib import Path
import uuid

# プロジェクトルートをパスに追加
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from sqlalchemy import select
from src.tech_auto_adopter.web.models_db import Discovery
from src.tech_auto_adopter.web.database import get_db, init_db


async def import_youtube_discoveries():
    """YouTube discoveries をデータベースにインポート"""

    # データベース初期化
    await init_db()
    print("✅ Database initialized")

    # キャッシュファイル読み込み
    cache_file = project_root / ".tech_cache" / "youtube_discoveries.jsonl"
    if not cache_file.exists():
        print(f"❌ Cache file not found: {cache_file}")
        return

    discoveries = []
    with open(cache_file, 'r', encoding='utf-8') as f:
        for line in f:
            if line.strip():
                discoveries.append(json.loads(line))

    print(f"📊 Found {len(discoveries)} YouTube discoveries in cache")

    # データベースに保存
    imported = 0
    skipped = 0

    async for session in get_db():
        for video_data in discoveries:
            # URL重複チェック
            url = video_data['url']
            result = await session.execute(
                select(Discovery).where(Discovery.url == url)
            )
            existing = result.scalar_one_or_none()

            if existing:
                print(f"⏭️  Skip (exists): {video_data['title'][:50]}...")
                skipped += 1
                continue

            # YouTube動画をDiscoveryとして保存
            # sourceは "youtube" に統一（sourceGroups対応）
            discovery = Discovery(
                id=str(uuid.uuid4()),
                title=video_data['title'],
                url=url,
                source='youtube',  # sourceGroupsの'youtube'に対応
                category='dev_tool',  # デフォルトカテゴリ
                description=video_data.get('description', ''),
                package_name=video_data.get('channel'),  # チャンネル名をpackage_nameに
                github_url=None,
                github_stars=0,
                documentation_url=None,
                discovered_at=datetime.fromisoformat(
                    video_data['discovered_at'].replace('Z', '+00:00')
                ),
                evaluated_at=None,
                popularity_score=0.0,  # YouTube動画は別途評価が必要
                quality_score=0.0,
                security_score=0.0,
                compatibility_score=0.0,
                total_score=0.0,
                status='discovered',
                # 翻訳フィールド（Phase 1-3対応: 初期値は空文字列）
                title_ja='',
                description_ja='',
                description_summary_ja='',
                translated_at=None
            )

            session.add(discovery)
            imported += 1
            print(f"✅ Import: {video_data['title'][:60]}...")

        await session.commit()
        print(f"\n📦 Summary:")
        print(f"   Imported: {imported}")
        print(f"   Skipped: {skipped}")
        print(f"   Total: {len(discoveries)}")
        break


if __name__ == '__main__':
    asyncio.run(import_youtube_discoveries())
