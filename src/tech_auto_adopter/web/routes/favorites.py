#!/usr/bin/env python3
"""
お気に入り API エンドポイント

ユーザーのお気に入り管理機能（Phase 8.1）
"""

import hashlib
import logging
from datetime import datetime

from fastapi import APIRouter, Depends, HTTPException, Query
from pydantic import BaseModel, Field
from sqlalchemy import and_, func, or_, select
from sqlalchemy.ext.asyncio import AsyncSession

from ..cache import cached
from ..database import get_db
from ..models_db import Favorite

logger = logging.getLogger(__name__)

router = APIRouter()


# ============================================
# Pydanticモデル
# ============================================

class FavoriteResponse(BaseModel):
    """お気に入りレスポンスモデル"""
    id: str = Field(..., description="お気に入りID")
    user_id: str = Field(..., description="ユーザーID")
    item_type: str = Field(..., description="アイテムタイプ（discovery/tip/repository/extension）")
    item_id: str = Field(..., description="アイテムID")
    note: str | None = Field(None, description="ユーザーメモ")
    tags: str | None = Field(None, description="カンマ区切りタグ")
    created_at: datetime = Field(..., description="作成日時")
    updated_at: datetime = Field(..., description="更新日時")

    class Config:
        from_attributes = True


class PaginatedFavoriteResponse(BaseModel):
    """ページネーション対応お気に入りレスポンス"""
    items: list[FavoriteResponse] = Field(..., description="お気に入りリスト")
    total: int = Field(..., description="総件数")
    skip: int = Field(..., description="スキップ件数")
    limit: int = Field(..., description="取得件数")


class CreateFavoriteRequest(BaseModel):
    """お気に入り作成リクエスト"""
    user_id: str = Field(..., description="ユーザーID", min_length=1)
    item_type: str = Field(..., description="アイテムタイプ", pattern="^(discovery|tip|repository|extension)$")
    item_id: str = Field(..., description="アイテムID", min_length=1)
    note: str | None = Field(None, description="ユーザーメモ", max_length=5000)
    tags: str | None = Field(None, description="カンマ区切りタグ", max_length=500)


class UpdateFavoriteRequest(BaseModel):
    """お気に入り更新リクエスト"""
    note: str | None = Field(None, description="ユーザーメモ", max_length=5000)
    tags: str | None = Field(None, description="カンマ区切りタグ", max_length=500)


# ============================================
# ヘルパー関数
# ============================================

def generate_favorite_id(user_id: str, item_type: str, item_id: str) -> str:
    """
    お気に入りIDを生成

    Args:
        user_id: ユーザーID
        item_type: アイテムタイプ
        item_id: アイテムID

    Returns:
        str: SHA256ハッシュの先頭16文字
    """
    combined = f"{user_id}_{item_type}_{item_id}"
    return hashlib.sha256(combined.encode()).hexdigest()[:16]


# ============================================
# APIエンドポイント
# ============================================

@router.get("/favorites", response_model=PaginatedFavoriteResponse)
@cached(ttl_seconds=60)  # 1分間キャッシュ
async def get_favorites(
    user_id: str = Query(..., description="ユーザーID", min_length=1),
    item_type: str | None = Query(None, description="アイテムタイプフィルタ"),
    skip: int = Query(0, ge=0, description="スキップする件数"),
    limit: int = Query(50, ge=1, le=500, description="取得する件数"),
    sort_by: str = Query("created_at", description="ソート項目"),
    sort_order: str = Query("desc", description="ソート順序（asc/desc）"),
    db: AsyncSession = Depends(get_db),
) -> PaginatedFavoriteResponse:
    """
    ユーザーのお気に入り一覧を取得

    Args:
        user_id: ユーザーID
        item_type: アイテムタイプフィルタ（省略可）
        skip: スキップする件数
        limit: 取得する件数
        sort_by: ソート項目
        sort_order: ソート順序
        db: データベースセッション

    Returns:
        PaginatedFavoriteResponse: お気に入りリスト（ページネーション付き）
    """
    # クエリ構築
    query = select(Favorite).where(Favorite.user_id == user_id)

    # アイテムタイプフィルター
    if item_type:
        query = query.where(Favorite.item_type == item_type)

    # カウントクエリ
    count_query = select(func.count()).select_from(query.subquery())
    count_result = await db.execute(count_query)
    total_count = count_result.scalar() or 0

    # ソート
    valid_sort_columns = {
        "created_at": Favorite.created_at,
        "updated_at": Favorite.updated_at,
        "item_type": Favorite.item_type,
    }
    sort_column = valid_sort_columns.get(sort_by, Favorite.created_at)

    if sort_order.lower() == "asc":
        query = query.order_by(sort_column.asc())
    else:
        query = query.order_by(sort_column.desc())

    # ページング
    query = query.offset(skip).limit(limit)

    # 実行
    result = await db.execute(query)
    favorites = result.scalars().all()

    # Pydanticモデルに変換
    items = [
        FavoriteResponse(
            id=fav.id,
            user_id=fav.user_id,
            item_type=fav.item_type,
            item_id=fav.item_id,
            note=fav.note,
            tags=fav.tags,
            created_at=fav.created_at,
            updated_at=fav.updated_at,
        )
        for fav in favorites
    ]

    return PaginatedFavoriteResponse(
        items=items,
        total=total_count,
        skip=skip,
        limit=limit,
    )


@router.get("/favorites/{favorite_id}", response_model=FavoriteResponse)
async def get_favorite(
    favorite_id: str,
    db: AsyncSession = Depends(get_db),
) -> FavoriteResponse:
    """
    特定のお気に入りを取得

    Args:
        favorite_id: お気に入りID
        db: データベースセッション

    Returns:
        FavoriteResponse: お気に入り

    Raises:
        HTTPException: 見つからない場合は404
    """
    # クエリ実行
    query = select(Favorite).where(Favorite.id == favorite_id)
    result = await db.execute(query)
    favorite = result.scalars().first()

    if not favorite:
        raise HTTPException(status_code=404, detail=f"Favorite {favorite_id} not found")

    return FavoriteResponse(
        id=favorite.id,
        user_id=favorite.user_id,
        item_type=favorite.item_type,
        item_id=favorite.item_id,
        note=favorite.note,
        tags=favorite.tags,
        created_at=favorite.created_at,
        updated_at=favorite.updated_at,
    )


@router.post("/favorites", response_model=FavoriteResponse)
async def create_favorite(
    request: CreateFavoriteRequest,
    db: AsyncSession = Depends(get_db),
) -> FavoriteResponse:
    """
    お気に入りを追加

    Args:
        request: お気に入り作成リクエスト
        db: データベースセッション

    Returns:
        FavoriteResponse: 作成されたお気に入り

    Raises:
        HTTPException: 既に存在する場合は409
    """
    # お気に入りID生成
    favorite_id = generate_favorite_id(
        request.user_id,
        request.item_type,
        request.item_id
    )

    # 既存チェック
    existing_query = select(Favorite).where(Favorite.id == favorite_id)
    existing_result = await db.execute(existing_query)
    if existing_result.scalars().first():
        raise HTTPException(
            status_code=409,
            detail=f"Favorite already exists for user {request.user_id}, type {request.item_type}, item {request.item_id}"
        )

    # 新規作成
    now = datetime.now()
    favorite = Favorite(
        id=favorite_id,
        user_id=request.user_id,
        item_type=request.item_type,
        item_id=request.item_id,
        note=request.note,
        tags=request.tags,
        created_at=now,
        updated_at=now,
    )

    db.add(favorite)
    await db.commit()
    await db.refresh(favorite)

    logger.info(f"Created favorite: {favorite_id} for user {request.user_id}")

    return FavoriteResponse(
        id=favorite.id,
        user_id=favorite.user_id,
        item_type=favorite.item_type,
        item_id=favorite.item_id,
        note=favorite.note,
        tags=favorite.tags,
        created_at=favorite.created_at,
        updated_at=favorite.updated_at,
    )


@router.put("/favorites/{favorite_id}", response_model=FavoriteResponse)
async def update_favorite(
    favorite_id: str,
    request: UpdateFavoriteRequest,
    db: AsyncSession = Depends(get_db),
) -> FavoriteResponse:
    """
    お気に入りを更新（メモやタグの編集）

    Args:
        favorite_id: お気に入りID
        request: 更新リクエスト
        db: データベースセッション

    Returns:
        FavoriteResponse: 更新されたお気に入り

    Raises:
        HTTPException: 見つからない場合は404
    """
    # 既存取得
    query = select(Favorite).where(Favorite.id == favorite_id)
    result = await db.execute(query)
    favorite = result.scalars().first()

    if not favorite:
        raise HTTPException(status_code=404, detail=f"Favorite {favorite_id} not found")

    # 更新
    favorite.note = request.note
    favorite.tags = request.tags
    favorite.updated_at = datetime.now()

    await db.commit()
    await db.refresh(favorite)

    logger.info(f"Updated favorite: {favorite_id}")

    return FavoriteResponse(
        id=favorite.id,
        user_id=favorite.user_id,
        item_type=favorite.item_type,
        item_id=favorite.item_id,
        note=favorite.note,
        tags=favorite.tags,
        created_at=favorite.created_at,
        updated_at=favorite.updated_at,
    )


@router.delete("/favorites/{favorite_id}")
async def delete_favorite(
    favorite_id: str,
    db: AsyncSession = Depends(get_db),
):
    """
    お気に入りを削除

    Args:
        favorite_id: お気に入りID
        db: データベースセッション

    Returns:
        dict: 削除成功メッセージ

    Raises:
        HTTPException: 見つからない場合は404
    """
    # 既存取得
    query = select(Favorite).where(Favorite.id == favorite_id)
    result = await db.execute(query)
    favorite = result.scalars().first()

    if not favorite:
        raise HTTPException(status_code=404, detail=f"Favorite {favorite_id} not found")

    # 削除
    await db.delete(favorite)
    await db.commit()

    logger.info(f"Deleted favorite: {favorite_id}")

    return {"message": f"Favorite {favorite_id} deleted successfully"}


@router.get("/favorites/check/{user_id}/{item_type}/{item_id}", response_model=dict)
async def check_favorite_status(
    user_id: str,
    item_type: str,
    item_id: str,
    db: AsyncSession = Depends(get_db),
) -> dict:
    """
    お気に入り登録状態をチェック

    Args:
        user_id: ユーザーID
        item_type: アイテムタイプ
        item_id: アイテムID
        db: データベースセッション

    Returns:
        dict: お気に入り登録状態（is_favorited, favorite_id）
    """
    favorite_id = generate_favorite_id(user_id, item_type, item_id)

    query = select(Favorite).where(Favorite.id == favorite_id)
    result = await db.execute(query)
    favorite = result.scalars().first()

    if favorite:
        return {
            "is_favorited": True,
            "favorite_id": favorite.id,
            "created_at": favorite.created_at,
        }
    else:
        return {
            "is_favorited": False,
            "favorite_id": None,
            "created_at": None,
        }
