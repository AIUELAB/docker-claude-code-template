#!/usr/bin/env python3
"""
発見技術（Discoveries）API エンドポイント（DB統合版）
"""

import logging
from datetime import datetime, timedelta

from fastapi import APIRouter, Depends, HTTPException, Query
from sqlalchemy import and_, func, not_, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..cache import cached
from ..database import get_db
from ..models import DiscoveryResponse, PaginatedDiscoveryResponse, StatsResponse, TechCategoryType, TechSourceType
from ..models_db import Discovery
from ..websocket import ws_manager

logger = logging.getLogger(__name__)


def normalize_source(source: str) -> str:
    """
    ソース値を正規化（未知のソースはOTHERにフォールバック）

    Args:
        source: ソース文字列

    Returns:
        str: 正規化されたソース値
    """
    try:
        # Enum値として検証
        return TechSourceType(source).value
    except ValueError:
        logger.warning(f"Unknown source type: {source}, using OTHER")
        return TechSourceType.OTHER.value


def normalize_category(category: str | None) -> str | None:
    """
    カテゴリ値を正規化（未知のカテゴリはOTHERにフォールバック）

    Args:
        category: カテゴリ文字列

    Returns:
        str | None: 正規化されたカテゴリ値
    """
    if category is None:
        return None
    try:
        # Enum値として検証
        return TechCategoryType(category).value
    except ValueError:
        logger.warning(f"Unknown category type: {category}, using OTHER")
        return TechCategoryType.OTHER.value

router = APIRouter()

# 定数
HIGH_SCORE_THRESHOLD = 80.0  # 高評価スコアの閾値
SCORE_RANGE_LOW = 20  # スコア範囲下限
SCORE_RANGE_MID_LOW = 40  # スコア範囲中低
SCORE_RANGE_MID = 60  # スコア範囲中間
SCORE_RANGE_MID_HIGH = 80  # スコア範囲中高


@router.get("/discoveries", response_model=PaginatedDiscoveryResponse)
@cached(ttl_seconds=60)  # Phase 2: 1分間キャッシュ
async def get_discoveries(
    skip: int = Query(0, ge=0, description="スキップする件数"),
    limit: int = Query(100, ge=1, le=10000, description="取得する件数"),
    # 既存フィルター
    source: str | None = Query(None, description="ソースでフィルタ"),
    min_score: float | None = Query(None, ge=0, le=100, description="最小スコア"),
    status: str | None = Query(None, description="ステータスでフィルタ"),
    # 新規フィルター（Phase 2-1）
    sources: str | None = Query(None, description="複数ソース（カンマ区切り）"),
    max_score: float | None = Query(None, ge=0, le=100, description="最大スコア"),
    category: str | None = Query(None, description="カテゴリでフィルタ"),
    search: str | None = Query(None, description="全文検索（タイトル・説明）"),
    date_from: str | None = Query(None, description="開始日（YYYY-MM-DD）"),
    date_to: str | None = Query(None, description="終了日（YYYY-MM-DD）"),
    sort_by: str = Query("discovered_at", description="ソート項目"),
    sort_order: str = Query("desc", description="ソート順序（asc/desc）"),
    adoptable_only: bool | None = Query(None, description="導入可能な技術のみ表示（ライブラリ・ツール・パッケージ）"),
    db: AsyncSession = Depends(get_db),
) -> PaginatedDiscoveryResponse:
    """
    発見技術一覧を取得（高度なフィルター対応）

    Args:
        skip: スキップする件数
        limit: 取得する件数
        source: 単一ソースフィルタ（後方互換性のため維持）
        min_score: 最小スコアフィルタ
        status: ステータスフィルタ
        sources: 複数ソースフィルタ（カンマ区切り）
        max_score: 最大スコアフィルタ
        category: カテゴリフィルタ
        search: 全文検索クエリ
        date_from: 開始日フィルタ
        date_to: 終了日フィルタ
        sort_by: ソート項目
        sort_order: ソート順序
        db: データベースセッション

    Returns:
        list[DiscoveryResponse]: 発見技術のリスト
    """
    # FastAPIのQueryデフォルト値は直接呼び出した際にQueryオブジェクトになることがあるため、
    # 手動実行時でも動くように文字列のみ処理する
    if not isinstance(sort_by, str):
        sort_by = "discovered_at"
    if not isinstance(sort_order, str):
        sort_order = "desc"

    # クエリ構築
    query = select(Discovery)

    # 基本フィルタリング
    if isinstance(source, str) and source:
        query = query.where(Discovery.source == source)

    # 複数ソースフィルター
    if isinstance(sources, str) and sources:
        source_list = [s.strip() for s in sources.split(",")]
        query = query.where(Discovery.source.in_(source_list))

    # スコア範囲フィルター
    if isinstance(min_score, (int, float)):
        query = query.where(Discovery.total_score >= min_score)
    if isinstance(max_score, (int, float)):
        query = query.where(Discovery.total_score <= max_score)

    # ステータスフィルター
    if isinstance(status, str) and status:
        query = query.where(Discovery.status == status)

    # カテゴリフィルター
    if isinstance(category, str) and category:
        query = query.where(Discovery.category == category)

    # 導入可能な技術のみフィルター（ライブラリ・ツール・パッケージ）
    if isinstance(adoptable_only, bool) and adoptable_only:
        # GitHubソースの実装可能な技術のみ（MCPサーバーカテゴリは除外 - ノイズが多いため）
        query = query.where(
            and_(
                Discovery.source.like('%github%'),
                Discovery.category.in_(['python', 'typescript', 'tool', 'library', 'framework', 'npm_package']),
                Discovery.package_name.isnot(None),
            )
        )

        # ノイズ除去：Gitコミットメッセージ、PRタイトル、テストデータを除外
        query = query.where(
            and_(
                # 一般的なGitコミットパターン
                not_(Discovery.title.like('%Merge%')),
                not_(Discovery.title.like('%pull request%')),
                not_(Discovery.title.like('%upstream/main%')),
                not_(Discovery.title.like('%Mock%')),  # テスト用モックデータ
                not_(Discovery.title.like('chore:%')),  # choreコミット
                not_(Discovery.title.like('Migrate %')),  # マイグレーション
                not_(Discovery.title.like('Update %')),  # 更新系コミット
                not_(Discovery.title.like('Fix %')),  # 修正系コミット
                not_(Discovery.title.like('Bump %')),  # バージョンアップ
                not_(Discovery.title.like('feat:%')),  # featコミット
                not_(Discovery.title.like('refactor:%')),  # refactorコミット
                not_(Discovery.title.like('test:%')),  # testコミット
                not_(Discovery.title.like('ci:%')),  # CIコミット

                # PRパターン
                not_(Discovery.title.like('Add %#%')),  # PRナンバー付き
                not_(Discovery.title.like('Adding %#%')),  # Adding with PR
                not_(Discovery.title.like('%(#%')),  # PR番号を含む
                not_(Discovery.title.like('Add %to README%')),  # READMEへの追加
                not_(Discovery.title.like('Add %to%registry%')),  # レジストリ追加
                not_(Discovery.title.like('Add %to%list%')),  # リスト追加
                not_(Discovery.title.like('Add %server%')),  # サーバー追加系
                not_(Discovery.title.like('Port PR%')),  # Port PR
                not_(Discovery.title.like('Do not %')),  # "Do not"で始まる
                not_(Discovery.title.like('docs:%')),  # docsコミット

                # package_nameの妥当性チェック
                # 1. package_nameが50文字以下（通常のパッケージ名は短い）
                func.length(Discovery.package_name) <= 50,
                # 2. package_nameにスペースを含まない（通常のパッケージ名）
                not_(Discovery.package_name.like('% %')),
            )
        )

    # 全文検索（タイトルと説明）
    if isinstance(search, str) and search:
        search_pattern = f"%{search}%"
        query = query.where(
            (Discovery.title.ilike(search_pattern)) |
            (Discovery.description.ilike(search_pattern))
        )

    # 日付範囲フィルター
    if isinstance(date_from, str) and date_from:
        try:
            date_from_obj = datetime.fromisoformat(date_from)
            query = query.where(Discovery.discovered_at >= date_from_obj)
        except ValueError:
            pass  # 無効な日付形式は無視

    if isinstance(date_to, str) and date_to:
        try:
            date_to_obj = datetime.fromisoformat(date_to)
            query = query.where(Discovery.discovered_at <= date_to_obj)
        except ValueError:
            pass  # 無効な日付形式は無視

    # カウントクエリ（フィルター適用後の総件数を取得）
    count_query = select(func.count()).select_from(query.subquery())
    count_result = await db.execute(count_query)
    total_count = count_result.scalar() or 0

    # ソート
    sort_column = getattr(Discovery, sort_by, Discovery.discovered_at)
    if sort_order.lower() == "asc":
        query = query.order_by(sort_column.asc())
    else:
        query = query.order_by(sort_column.desc())

    # ページング
    query = query.offset(skip).limit(limit)

    # 実行
    result = await db.execute(query)
    discoveries = result.scalars().all()

    # Pydanticモデルに変換（正規化を適用）
    items = []
    for d in discoveries:
        items.append(
            DiscoveryResponse(
                id=d.id,
                title=d.title,
                url=d.url,
                source=normalize_source(d.source),  # type: ignore
                category=normalize_category(d.category),  # type: ignore
                package_name=d.package_name,
                description=d.description,
                total_score=d.total_score,
                popularity_score=d.popularity_score,
                quality_score=d.quality_score,
                security_score=d.security_score,
                compatibility_score=d.compatibility_score,
                github_stars=d.github_stars or 0,
                github_url=d.github_url,
                documentation_url=d.documentation_url,
                status=d.status,  # type: ignore
                discovered_at=d.discovered_at,
                evaluated_at=d.evaluated_at,
                # 翻訳キャッシュ（Phase 1: コスト削減）
                title_ja=d.title_ja,
                description_ja=d.description_ja,
                description_summary_ja=d.description_summary_ja,  # Phase 3: 日本語要約
                translated_at=d.translated_at,
            )
        )

    # ページネーション対応のレスポンスを返す
    return PaginatedDiscoveryResponse(
        items=items,
        total=total_count,
        skip=skip,
        limit=limit,
    )


@router.get("/discoveries/{discovery_id}", response_model=DiscoveryResponse)
async def get_discovery(discovery_id: str, db: AsyncSession = Depends(get_db)) -> DiscoveryResponse:
    """
    特定の発見技術を取得

    Args:
        discovery_id: Discovery ID
        db: データベースセッション

    Returns:
        DiscoveryResponse: 発見技術

    Raises:
        HTTPException: 見つからない場合は404
    """
    result = await db.execute(select(Discovery).where(Discovery.id == discovery_id))
    discovery = result.scalar_one_or_none()

    if not discovery:
        raise HTTPException(status_code=404, detail=f"Discovery {discovery_id} not found")

    return DiscoveryResponse(
        id=discovery.id,
        title=discovery.title,
        url=discovery.url,
        source=normalize_source(discovery.source),  # type: ignore
        category=normalize_category(discovery.category),  # type: ignore
        package_name=discovery.package_name,
        description=discovery.description,
        total_score=discovery.total_score,
        popularity_score=discovery.popularity_score,
        quality_score=discovery.quality_score,
        security_score=discovery.security_score,
        compatibility_score=discovery.compatibility_score,
        github_stars=discovery.github_stars or 0,
        github_url=discovery.github_url,
        documentation_url=discovery.documentation_url,
        status=discovery.status,  # type: ignore
        discovered_at=discovery.discovered_at,
        evaluated_at=discovery.evaluated_at,
        # 翻訳キャッシュ（Phase 1: コスト削減）
        title_ja=discovery.title_ja,
        description_ja=discovery.description_ja,
        translated_at=discovery.translated_at,
    )


@router.post("/discoveries", response_model=DiscoveryResponse, status_code=201)
async def create_discovery(
    discovery: DiscoveryResponse, db: AsyncSession = Depends(get_db)
) -> DiscoveryResponse:
    """
    新しい発見技術を登録

    Args:
        discovery: 発見技術データ
        db: データベースセッション

    Returns:
        DiscoveryResponse: 登録された発見技術

    Raises:
        HTTPException: 既に存在する場合は409
    """
    # 既存チェック
    result = await db.execute(select(Discovery).where(Discovery.id == discovery.id))
    existing = result.scalar_one_or_none()

    if existing:
        raise HTTPException(status_code=409, detail=f"Discovery {discovery.id} already exists")

    # DBモデルに変換
    category_value = (
        discovery.category.value
        if isinstance(discovery.category, TechCategoryType)
        else discovery.category
    ) or TechCategoryType.OTHER.value

    db_discovery = Discovery(
        id=discovery.id,
        title=discovery.title,
        url=discovery.url,
        source=discovery.source,
        category=category_value,
        package_name=discovery.package_name,
        description=discovery.description,
        total_score=discovery.total_score,
        popularity_score=discovery.popularity_score,
        quality_score=discovery.quality_score,
        security_score=discovery.security_score,
        compatibility_score=discovery.compatibility_score,
        github_stars=discovery.github_stars,
        github_url=discovery.github_url,
        documentation_url=discovery.documentation_url,
        status=discovery.status,
        discovered_at=discovery.discovered_at,
        evaluated_at=discovery.evaluated_at,
    )

    db.add(db_discovery)
    await db.commit()
    await db.refresh(db_discovery)

    # WebSocketでブロードキャスト
    await ws_manager.broadcast_discovery(
        {
            "id": db_discovery.id,
            "title": db_discovery.title,
            "source": db_discovery.source,
            "total_score": db_discovery.total_score,
            "discovered_at": db_discovery.discovered_at.isoformat(),
        }
    )

    logger.info(f"New discovery created: {db_discovery.id} - {db_discovery.title}")

    # 🚀 Phase 3: 増分更新 - キャッシュに新規Discoveryを追加
    from ..cache import get_cache
    cache = get_cache()
    updated_count = cache.append_to_cached_list("get_discoveries", discovery, prepend=True)
    if updated_count > 0:
        logger.info(f"✅ {updated_count}個のキャッシュに新規Discoveryを追加しました")

    return discovery


@router.put("/discoveries/{discovery_id}", response_model=DiscoveryResponse)
async def update_discovery(
    discovery_id: str, discovery: DiscoveryResponse, db: AsyncSession = Depends(get_db)
) -> DiscoveryResponse:
    """
    発見技術を更新

    Args:
        discovery_id: Discovery ID
        discovery: 更新する発見技術データ
        db: データベースセッション

    Returns:
        DiscoveryResponse: 更新された発見技術

    Raises:
        HTTPException: 見つからない場合は404
    """
    result = await db.execute(select(Discovery).where(Discovery.id == discovery_id))
    db_discovery = result.scalar_one_or_none()

    if not db_discovery:
        raise HTTPException(status_code=404, detail=f"Discovery {discovery_id} not found")

    # 更新
    db_discovery.title = discovery.title
    db_discovery.url = discovery.url
    db_discovery.source = discovery.source
    category_value = (
        discovery.category.value
        if isinstance(discovery.category, TechCategoryType)
        else discovery.category
    ) or TechCategoryType.OTHER.value

    db_discovery.category = category_value
    db_discovery.package_name = discovery.package_name
    db_discovery.description = discovery.description
    db_discovery.total_score = discovery.total_score
    db_discovery.popularity_score = discovery.popularity_score
    db_discovery.quality_score = discovery.quality_score
    db_discovery.security_score = discovery.security_score
    db_discovery.compatibility_score = discovery.compatibility_score
    db_discovery.github_stars = discovery.github_stars
    db_discovery.github_url = discovery.github_url
    db_discovery.documentation_url = discovery.documentation_url
    db_discovery.status = discovery.status
    db_discovery.evaluated_at = discovery.evaluated_at

    await db.commit()
    await db.refresh(db_discovery)

    logger.info(f"Discovery updated: {discovery_id}")

    return discovery


@router.delete("/discoveries/{discovery_id}", status_code=204)
async def delete_discovery(discovery_id: str, db: AsyncSession = Depends(get_db)) -> None:
    """
    発見技術を削除

    Args:
        discovery_id: Discovery ID
        db: データベースセッション

    Raises:
        HTTPException: 見つからない場合は404
    """
    result = await db.execute(select(Discovery).where(Discovery.id == discovery_id))
    db_discovery = result.scalar_one_or_none()

    if not db_discovery:
        raise HTTPException(status_code=404, detail=f"Discovery {discovery_id} not found")

    await db.delete(db_discovery)
    await db.commit()

    logger.info(f"Discovery deleted: {discovery_id}")


@router.get("/stats", response_model=StatsResponse)
async def get_stats(db: AsyncSession = Depends(get_db)) -> StatsResponse:
    """
    統計情報を取得

    Args:
        db: データベースセッション

    Returns:
        StatsResponse: 統計情報
    """
    # 総発見数
    total_result = await db.execute(select(func.count(Discovery.id)))
    total_discoveries = total_result.scalar() or 0

    # 高スコア数
    high_score_result = await db.execute(
        select(func.count(Discovery.id)).where(Discovery.total_score >= HIGH_SCORE_THRESHOLD)
    )
    high_score_count = high_score_result.scalar() or 0

    # 平均スコア
    avg_score_result = await db.execute(select(func.avg(Discovery.total_score)))
    average_score = avg_score_result.scalar() or 0.0

    # 本日・今週の発見数
    now = datetime.now()
    today_start = now.replace(hour=0, minute=0, second=0, microsecond=0)
    week_ago = now - timedelta(days=7)

    today_result = await db.execute(
        select(func.count(Discovery.id)).where(Discovery.discovered_at >= today_start)
    )
    discoveries_today = today_result.scalar() or 0

    week_result = await db.execute(
        select(func.count(Discovery.id)).where(Discovery.discovered_at >= week_ago)
    )
    discoveries_this_week = week_result.scalar() or 0

    # スコア分布
    score_distribution: dict[str, int] = {
        "0-20": 0,
        "20-40": 0,
        "40-60": 0,
        "60-80": 0,
        "80-100": 0,
    }

    # 各範囲のカウント
    for range_key, min_val, max_val in [
        ("0-20", 0, SCORE_RANGE_LOW),
        ("20-40", SCORE_RANGE_LOW, SCORE_RANGE_MID_LOW),
        ("40-60", SCORE_RANGE_MID_LOW, SCORE_RANGE_MID),
        ("60-80", SCORE_RANGE_MID, SCORE_RANGE_MID_HIGH),
        ("80-100", SCORE_RANGE_MID_HIGH, 100),
    ]:
        count_result = await db.execute(
            select(func.count(Discovery.id)).where(
                Discovery.total_score >= min_val, Discovery.total_score < max_val
            )
        )
        score_distribution[range_key] = count_result.scalar() or 0

    # ソース別カウント
    youtube_result = await db.execute(
        select(func.count(Discovery.id)).where(Discovery.source == "youtube")
    )
    youtube_count = youtube_result.scalar() or 0

    github_result = await db.execute(
        select(func.count(Discovery.id)).where(Discovery.source == "github")
    )
    github_count = github_result.scalar() or 0

    news_result = await db.execute(
        select(func.count(Discovery.id)).where(Discovery.source.in_(["anthropic", "openai_official"]))
    )
    news_count = news_result.scalar() or 0

    # 最近の発見（上位10件）
    recent_result = await db.execute(
        select(Discovery).order_by(Discovery.discovered_at.desc()).limit(10)
    )
    recent_discoveries = recent_result.scalars().all()

    recent_discoveries_data = [
        {
            "id": d.id,
            "title": d.title,
            "score": d.total_score,
            "discovered_at": d.discovered_at.isoformat(),
        }
        for d in recent_discoveries
    ]

    return StatsResponse(
        total_discoveries=total_discoveries,
        discoveries_today=discoveries_today,
        discoveries_this_week=discoveries_this_week,
        total_evaluations=total_discoveries,  # 簡易実装：発見数と同じ
        high_score_count=high_score_count,
        average_score=average_score,
        youtube_count=youtube_count,
        github_count=github_count,
        news_count=news_count,
        total_tests=0,  # TODO: Week 1実装との統合
        tests_passed=0,
        tests_failed=0,
        test_pass_rate=0.0,
        total_prs=0,  # TODO: Week 1実装との統合
        prs_created=0,
        prs_merged=0,
        prs_pending=0,
        total_adoptions=0,  # TODO: Week 1実装との統合
        successful_adoptions=0,
        failed_adoptions=0,
        recent_discoveries=recent_discoveries_data,
        score_distribution=score_distribution,
    )
