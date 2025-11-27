# Phase 8企画書: ユーザーエンゲージメント機能

**作成日時**: 2025-11-17
**フェーズ**: Phase 8 - 新機能企画
**目的**: ユーザーの継続利用とエンゲージメント向上

---

## 📋 エグゼクティブサマリー

Phase 7までで、Tech Auto-Adopter Dashboardの基本機能（Discoveries、Repositories、Extensions、Tips、Contributions、Updates）はすべて実装完了しました。

Phase 8では、**ユーザーエンゲージメントを高める3つの柱**を実装します：

1. **お気に入り機能** - パーソナライゼーション
2. **評価システム** - コミュニティフィードバック
3. **コメント機能** - ナレッジ共有

これにより、ユーザーは受動的な情報閲覧から**能動的な参加**へシフトします。

---

## 🎯 Phase 8の目標

### ビジネス目標

| 指標 | 現状 | 目標 | 測定方法 |
|-----|------|------|---------|
| ユーザーエンゲージメント率 | - | 60%以上 | 月間アクティブユーザー/総ユーザー |
| 平均セッション時間 | - | 15分以上 | Googleアナリティクス |
| リピート率 | - | 70%以上 | 週次再訪問率 |
| コンテンツ評価カバレッジ | 0% | 50%以上 | 評価済みDiscoveries/総Discoveries |

### 技術目標

- ✅ RESTful APIの設計と実装（FastAPI）
- ✅ リアルタイム更新対応（React Query）
- ✅ データベーススキーマ拡張（SQLAlchemy）
- ✅ パフォーマンス最適化（キャッシング）
- ✅ セキュリティ対応（認証・認可）

---

## 🌟 機能1: お気に入りシステム

### 概要

ユーザーが興味のあるDiscoveries、Tips、Repositoriesを「お気に入り」として保存できる機能。

### ユースケース

1. **開発者A**: 気になるMCPサーバーをお気に入りに追加し、後で詳細を確認
2. **開発者B**: 有用なTipsをお気に入りに保存し、プロジェクトで実践
3. **チームリーダーC**: チーム向けに推奨するRepositoriesをキュレーション

### データベーススキーマ

#### 新規テーブル: `favorites`

```python
class Favorite(Base):
    """
    お気に入りモデル

    ユーザーがお気に入り登録したアイテム
    """
    __tablename__ = "favorites"

    # 主キー
    id: Mapped[str] = mapped_column(String(255), primary_key=True, index=True)

    # ユーザー識別（Phase 8では簡易実装: セッションID or IPアドレス）
    user_id: Mapped[str] = mapped_column(String(255), nullable=False, index=True)

    # お気に入りアイテム情報
    item_type: Mapped[str] = mapped_column(
        String(50), nullable=False, index=True
    )  # "discovery" | "tip" | "repository" | "extension"
    item_id: Mapped[str] = mapped_column(String(255), nullable=False, index=True)

    # メタデータ
    note: Mapped[str | None] = mapped_column(Text, nullable=True)  # ユーザーメモ
    tags: Mapped[str | None] = mapped_column(Text, nullable=True)  # カンマ区切りタグ

    # タイムスタンプ
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=datetime.now, index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=datetime.now, onupdate=datetime.now
    )

    # 複合インデックス（user_id + item_type + item_id でユニーク制約）
    __table_args__ = (
        Index('ix_favorites_user_item', 'user_id', 'item_type', 'item_id', unique=True),
    )
```

### APIエンドポイント

#### `/api/favorites` - お気に入り一覧取得

```python
@router.get("/favorites", response_model=PaginatedFavoriteResponse)
async def get_favorites(
    user_id: str = Query(..., description="ユーザーID"),
    item_type: str | None = Query(None, description="アイテムタイプフィルタ"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=500),
    db: AsyncSession = Depends(get_db),
) -> PaginatedFavoriteResponse:
    """
    ユーザーのお気に入り一覧を取得
    """
    pass
```

#### `/api/favorites/{favorite_id}` - お気に入り詳細取得

```python
@router.get("/favorites/{favorite_id}", response_model=FavoriteResponse)
async def get_favorite(
    favorite_id: str,
    db: AsyncSession = Depends(get_db),
) -> FavoriteResponse:
    """
    特定のお気に入りを取得
    """
    pass
```

#### `POST /api/favorites` - お気に入り追加

```python
@router.post("/favorites", response_model=FavoriteResponse)
async def create_favorite(
    request: CreateFavoriteRequest,
    db: AsyncSession = Depends(get_db),
) -> FavoriteResponse:
    """
    お気に入りを追加
    """
    pass
```

**リクエストボディ**:
```json
{
  "user_id": "session_abc123",
  "item_type": "discovery",
  "item_id": "discovery_xyz789",
  "note": "MCPサーバー開発に使えそう",
  "tags": "mcp,開発,優先度高"
}
```

#### `PUT /api/favorites/{favorite_id}` - お気に入り更新

```python
@router.put("/favorites/{favorite_id}", response_model=FavoriteResponse)
async def update_favorite(
    favorite_id: str,
    request: UpdateFavoriteRequest,
    db: AsyncSession = Depends(get_db),
) -> FavoriteResponse:
    """
    お気に入りを更新（メモやタグの編集）
    """
    pass
```

#### `DELETE /api/favorites/{favorite_id}` - お気に入り削除

```python
@router.delete("/favorites/{favorite_id}")
async def delete_favorite(
    favorite_id: str,
    db: AsyncSession = Depends(get_db),
):
    """
    お気に入りを削除
    """
    pass
```

### フロントエンド実装

#### FavoriteButton コンポーネント

```typescript
interface FavoriteButtonProps {
  itemType: 'discovery' | 'tip' | 'repository' | 'extension';
  itemId: string;
  userId: string;
}

export const FavoriteButton: React.FC<FavoriteButtonProps> = ({
  itemType,
  itemId,
  userId,
}) => {
  const [isFavorited, setIsFavorited] = useState(false);

  // お気に入り状態チェック
  const { data: favoriteData } = useQuery({
    queryKey: ['favorite-status', userId, itemType, itemId],
    queryFn: async () => {
      const response = await fetch(
        `/api/favorites?user_id=${userId}&item_type=${itemType}&item_id=${itemId}`
      );
      if (!response.ok) return null;
      const data = await response.json();
      return data.items.length > 0 ? data.items[0] : null;
    },
  });

  useEffect(() => {
    setIsFavorited(!!favoriteData);
  }, [favoriteData]);

  // お気に入り追加/削除
  const toggleFavorite = async () => {
    if (isFavorited && favoriteData) {
      // 削除
      await fetch(`/api/favorites/${favoriteData.id}`, {
        method: 'DELETE',
      });
      setIsFavorited(false);
    } else {
      // 追加
      await fetch('/api/favorites', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          user_id: userId,
          item_type: itemType,
          item_id: itemId,
        }),
      });
      setIsFavorited(true);
    }
  };

  return (
    <button
      onClick={toggleFavorite}
      className={`rounded-lg px-4 py-2 transition-all ${
        isFavorited
          ? 'bg-yellow-500 text-white hover:bg-yellow-600'
          : 'border border-white/10 bg-white/5 text-gray-300 hover:bg-white/10'
      }`}
    >
      <span className="mr-2">{isFavorited ? '⭐' : '☆'}</span>
      {isFavorited ? 'お気に入り済み' : 'お気に入りに追加'}
    </button>
  );
};
```

#### Favoritesページ

新規ページ `/favorites` を作成し、お気に入り一覧を表示。

```typescript
export const FavoritesPage: React.FC = () => {
  const userId = getUserId(); // セッションIDまたはIPアドレス
  const [filter, setFilter] = useState<string>('all');

  const { data } = useQuery({
    queryKey: ['favorites', userId, filter],
    queryFn: async () => {
      const params = new URLSearchParams({ user_id: userId });
      if (filter !== 'all') params.append('item_type', filter);

      const response = await fetch(`/api/favorites?${params}`);
      if (!response.ok) throw new Error('Failed to fetch favorites');
      return response.json();
    },
  });

  return (
    <div className="container mx-auto px-4 py-8">
      <h1 className="mb-8 text-4xl font-bold text-white">お気に入り</h1>

      {/* フィルター */}
      <div className="mb-6 flex gap-2">
        <button onClick={() => setFilter('all')}>すべて</button>
        <button onClick={() => setFilter('discovery')}>Discoveries</button>
        <button onClick={() => setFilter('tip')}>Tips</button>
        <button onClick={() => setFilter('repository')}>Repositories</button>
        <button onClick={() => setFilter('extension')}>Extensions</button>
      </div>

      {/* お気に入り一覧 */}
      <div className="grid grid-cols-1 gap-6">
        {data?.items.map(favorite => (
          <FavoriteCard key={favorite.id} favorite={favorite} />
        ))}
      </div>
    </div>
  );
};
```

### 実装優先度

- **P0（必須）**: お気に入り追加/削除、一覧表示
- **P1（推奨）**: タグ機能、メモ機能
- **P2（将来）**: お気に入りフォルダ、共有機能

---

## ⭐ 機能2: 評価システム

### 概要

ユーザーがDiscoveries、Tips、Repositoriesに対して5つ星評価と「いいね」を付けられる機能。

### ユースケース

1. **開発者A**: 実際に使ってみたMCPサーバーに5つ星評価
2. **開発者B**: 有用なTipsに「いいね」をつけてフィードバック
3. **開発者C**: 評価が高いDiscoveriesから優先的に試す

### データベーススキーマ

#### 新規テーブル: `ratings`

```python
class Rating(Base):
    """
    評価モデル

    ユーザーによるアイテム評価
    """
    __tablename__ = "ratings"

    # 主キー
    id: Mapped[str] = mapped_column(String(255), primary_key=True, index=True)

    # ユーザー識別
    user_id: Mapped[str] = mapped_column(String(255), nullable=False, index=True)

    # 評価対象アイテム
    item_type: Mapped[str] = mapped_column(
        String(50), nullable=False, index=True
    )  # "discovery" | "tip" | "repository" | "extension"
    item_id: Mapped[str] = mapped_column(String(255), nullable=False, index=True)

    # 評価データ
    stars: Mapped[int | None] = mapped_column(
        Integer, nullable=True
    )  # 1-5の星評価（NULL可: いいねのみの場合）
    liked: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, index=True
    )  # いいね

    # フィードバック
    comment: Mapped[str | None] = mapped_column(Text, nullable=True)

    # タイムスタンプ
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=datetime.now, index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=datetime.now, onupdate=datetime.now
    )

    # 複合インデックス（user_id + item_type + item_id でユニーク制約）
    __table_args__ = (
        Index('ix_ratings_user_item', 'user_id', 'item_type', 'item_id', unique=True),
        # starsは1-5の範囲チェック
        CheckConstraint('stars IS NULL OR (stars >= 1 AND stars <= 5)', name='check_stars_range'),
    )
```

#### 既存テーブル拡張: `discoveries` / `tips` / `repositories`

集計カラムを追加（パフォーマンス最適化のため）:

```python
# Discoveryモデルに追加
class Discovery(Base):
    # ... 既存フィールド ...

    # 評価集計（Phase 8追加）
    average_rating: Mapped[float | None] = mapped_column(Float, nullable=True, index=True)
    rating_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0, index=True)
    like_count: Mapped[int] = mapped_column(Integer, nullable=False, default=0, index=True)
```

### APIエンドポイント

#### `POST /api/ratings` - 評価作成/更新

```python
@router.post("/ratings", response_model=RatingResponse)
async def create_or_update_rating(
    request: CreateRatingRequest,
    db: AsyncSession = Depends(get_db),
) -> RatingResponse:
    """
    評価を作成または更新

    既存の評価があれば更新、なければ新規作成
    """
    pass
```

**リクエストボディ**:
```json
{
  "user_id": "session_abc123",
  "item_type": "discovery",
  "item_id": "discovery_xyz789",
  "stars": 5,
  "liked": true,
  "comment": "非常に有用なMCPサーバーでした！"
}
```

#### `GET /api/ratings/{item_type}/{item_id}/stats` - 評価統計取得

```python
@router.get("/ratings/{item_type}/{item_id}/stats", response_model=RatingStatsResponse)
async def get_rating_stats(
    item_type: str,
    item_id: str,
    db: AsyncSession = Depends(get_db),
) -> RatingStatsResponse:
    """
    特定アイテムの評価統計を取得
    """
    pass
```

**レスポンス例**:
```json
{
  "item_type": "discovery",
  "item_id": "discovery_xyz789",
  "average_rating": 4.6,
  "rating_count": 25,
  "like_count": 42,
  "stars_distribution": {
    "5": 18,
    "4": 5,
    "3": 1,
    "2": 1,
    "1": 0
  }
}
```

#### `GET /api/ratings` - ユーザーの評価一覧取得

```python
@router.get("/ratings", response_model=PaginatedRatingResponse)
async def get_ratings(
    user_id: str = Query(..., description="ユーザーID"),
    item_type: str | None = Query(None, description="アイテムタイプフィルタ"),
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=500),
    db: AsyncSession = Depends(get_db),
) -> PaginatedRatingResponse:
    """
    ユーザーの評価一覧を取得
    """
    pass
```

#### `DELETE /api/ratings/{rating_id}` - 評価削除

```python
@router.delete("/ratings/{rating_id}")
async def delete_rating(
    rating_id: str,
    db: AsyncSession = Depends(get_db),
):
    """
    評価を削除
    """
    pass
```

### フロントエンド実装

#### RatingWidget コンポーネント

```typescript
interface RatingWidgetProps {
  itemType: 'discovery' | 'tip' | 'repository' | 'extension';
  itemId: string;
  userId: string;
}

export const RatingWidget: React.FC<RatingWidgetProps> = ({
  itemType,
  itemId,
  userId,
}) => {
  const [stars, setStars] = useState<number | null>(null);
  const [liked, setLiked] = useState(false);
  const [comment, setComment] = useState('');

  // 既存評価を取得
  const { data: ratingData } = useQuery({
    queryKey: ['user-rating', userId, itemType, itemId],
    queryFn: async () => {
      const response = await fetch(
        `/api/ratings?user_id=${userId}&item_type=${itemType}&item_id=${itemId}`
      );
      if (!response.ok) return null;
      const data = await response.json();
      return data.items.length > 0 ? data.items[0] : null;
    },
  });

  useEffect(() => {
    if (ratingData) {
      setStars(ratingData.stars);
      setLiked(ratingData.liked);
      setComment(ratingData.comment || '');
    }
  }, [ratingData]);

  // 評価送信
  const submitRating = async () => {
    await fetch('/api/ratings', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        user_id: userId,
        item_type: itemType,
        item_id: itemId,
        stars,
        liked,
        comment: comment || null,
      }),
    });
  };

  return (
    <div className="rounded-xl border border-white/10 bg-white/5 p-6">
      {/* 星評価 */}
      <div className="mb-4">
        <div className="mb-2 text-sm font-medium text-gray-300">評価</div>
        <div className="flex gap-2">
          {[1, 2, 3, 4, 5].map(star => (
            <button
              key={star}
              onClick={() => setStars(star)}
              className="text-2xl transition-all hover:scale-110"
            >
              {star <= (stars || 0) ? '⭐' : '☆'}
            </button>
          ))}
        </div>
      </div>

      {/* いいね */}
      <button
        onClick={() => setLiked(!liked)}
        className={`mb-4 rounded-lg px-4 py-2 transition-all ${
          liked
            ? 'bg-pink-500 text-white'
            : 'border border-white/10 bg-white/5 text-gray-300'
        }`}
      >
        <span className="mr-2">{liked ? '❤️' : '🤍'}</span>
        {liked ? 'いいね済み' : 'いいね'}
      </button>

      {/* コメント */}
      <textarea
        value={comment}
        onChange={e => setComment(e.target.value)}
        placeholder="コメント（オプション）"
        className="mb-4 w-full rounded-lg border border-white/10 bg-white/5 p-3 text-sm text-gray-300"
        rows={3}
      />

      {/* 送信ボタン */}
      <button
        onClick={submitRating}
        className="w-full rounded-lg bg-purple-500 py-2 text-white transition-all hover:bg-purple-600"
      >
        評価を送信
      </button>
    </div>
  );
};
```

#### RatingDisplay コンポーネント（統計表示）

```typescript
interface RatingDisplayProps {
  itemType: 'discovery' | 'tip' | 'repository' | 'extension';
  itemId: string;
}

export const RatingDisplay: React.FC<RatingDisplayProps> = ({
  itemType,
  itemId,
}) => {
  const { data: stats } = useQuery({
    queryKey: ['rating-stats', itemType, itemId],
    queryFn: async () => {
      const response = await fetch(`/api/ratings/${itemType}/${itemId}/stats`);
      if (!response.ok) throw new Error('Failed to fetch rating stats');
      return response.json();
    },
  });

  if (!stats) return null;

  return (
    <div className="flex items-center gap-4">
      {/* 平均評価 */}
      <div className="flex items-center gap-2">
        <span className="text-2xl">⭐</span>
        <span className="text-xl font-bold text-yellow-400">
          {stats.average_rating?.toFixed(1) || '-'}
        </span>
        <span className="text-sm text-gray-400">
          ({stats.rating_count}件の評価)
        </span>
      </div>

      {/* いいね数 */}
      <div className="flex items-center gap-2">
        <span className="text-xl">❤️</span>
        <span className="text-lg font-semibold text-pink-400">
          {stats.like_count}
        </span>
      </div>
    </div>
  );
};
```

### 実装優先度

- **P0（必須）**: 星評価、いいね機能、統計表示
- **P1（推奨）**: コメント機能、評価一覧ページ
- **P2（将来）**: 評価によるソート、レビューシステム

---

## 💬 機能3: コメントシステム

### 概要

ユーザーがDiscoveries、Tips、Repositoriesに対してコメントを投稿し、他のユーザーと知見を共有できる機能。

### ユースケース

1. **開発者A**: MCPサーバーの使い方のコツをコメントで共有
2. **開発者B**: Tipsを実践した結果をフィードバック
3. **開発者C**: 他のユーザーのコメントから追加情報を得る

### データベーススキーマ

#### 新規テーブル: `comments`

```python
class Comment(Base):
    """
    コメントモデル

    ユーザーによるアイテムへのコメント
    """
    __tablename__ = "comments"

    # 主キー
    id: Mapped[str] = mapped_column(String(255), primary_key=True, index=True)

    # ユーザー識別
    user_id: Mapped[str] = mapped_column(String(255), nullable=False, index=True)
    user_name: Mapped[str | None] = mapped_column(String(255), nullable=True)

    # コメント対象アイテム
    item_type: Mapped[str] = mapped_column(
        String(50), nullable=False, index=True
    )  # "discovery" | "tip" | "repository" | "extension"
    item_id: Mapped[str] = mapped_column(String(255), nullable=False, index=True)

    # コメント内容
    content: Mapped[str] = mapped_column(Text, nullable=False)

    # 返信（スレッド機能）
    parent_id: Mapped[str | None] = mapped_column(
        String(255), ForeignKey("comments.id"), nullable=True, index=True
    )

    # モデレーション
    is_deleted: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, index=True
    )
    is_flagged: Mapped[bool] = mapped_column(
        Boolean, nullable=False, default=False, index=True
    )

    # タイムスタンプ
    created_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=datetime.now, index=True
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime, nullable=False, default=datetime.now, onupdate=datetime.now
    )

    # リレーション
    replies: Mapped[list["Comment"]] = relationship(
        "Comment",
        backref="parent",
        remote_side=[id],
        cascade="all, delete-orphan",
    )

    # 複合インデックス
    __table_args__ = (
        Index('ix_comments_item', 'item_type', 'item_id', 'created_at'),
    )
```

### APIエンドポイント

#### `POST /api/comments` - コメント投稿

```python
@router.post("/comments", response_model=CommentResponse)
async def create_comment(
    request: CreateCommentRequest,
    db: AsyncSession = Depends(get_db),
) -> CommentResponse:
    """
    コメントを投稿
    """
    pass
```

**リクエストボディ**:
```json
{
  "user_id": "session_abc123",
  "user_name": "開発者A",
  "item_type": "discovery",
  "item_id": "discovery_xyz789",
  "content": "このMCPサーバーを使ってみました。セットアップが簡単でした！",
  "parent_id": null
}
```

#### `GET /api/comments/{item_type}/{item_id}` - コメント一覧取得

```python
@router.get("/comments/{item_type}/{item_id}", response_model=PaginatedCommentResponse)
async def get_comments(
    item_type: str,
    item_id: str,
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=500),
    sort_by: str = Query("created_at", description="ソート項目"),
    sort_order: str = Query("desc", description="ソート順序"),
    db: AsyncSession = Depends(get_db),
) -> PaginatedCommentResponse:
    """
    特定アイテムのコメント一覧を取得
    """
    pass
```

#### `PUT /api/comments/{comment_id}` - コメント編集

```python
@router.put("/comments/{comment_id}", response_model=CommentResponse)
async def update_comment(
    comment_id: str,
    request: UpdateCommentRequest,
    db: AsyncSession = Depends(get_db),
) -> CommentResponse:
    """
    コメントを編集
    """
    pass
```

#### `DELETE /api/comments/{comment_id}` - コメント削除

```python
@router.delete("/comments/{comment_id}")
async def delete_comment(
    comment_id: str,
    db: AsyncSession = Depends(get_db),
):
    """
    コメントを削除（論理削除）
    """
    pass
```

### フロントエンド実装

#### CommentSection コンポーネント

```typescript
interface CommentSectionProps {
  itemType: 'discovery' | 'tip' | 'repository' | 'extension';
  itemId: string;
  userId: string;
  userName?: string;
}

export const CommentSection: React.FC<CommentSectionProps> = ({
  itemType,
  itemId,
  userId,
  userName,
}) => {
  const [newComment, setNewComment] = useState('');
  const [replyTo, setReplyTo] = useState<string | null>(null);

  // コメント一覧取得
  const { data: comments } = useQuery({
    queryKey: ['comments', itemType, itemId],
    queryFn: async () => {
      const response = await fetch(`/api/comments/${itemType}/${itemId}`);
      if (!response.ok) throw new Error('Failed to fetch comments');
      return response.json();
    },
  });

  // コメント投稿
  const submitComment = async () => {
    if (!newComment.trim()) return;

    await fetch('/api/comments', {
      method: 'POST',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify({
        user_id: userId,
        user_name: userName || 'Anonymous',
        item_type: itemType,
        item_id: itemId,
        content: newComment,
        parent_id: replyTo,
      }),
    });

    setNewComment('');
    setReplyTo(null);
  };

  return (
    <div className="rounded-xl border border-white/10 bg-white/5 p-6">
      <h3 className="mb-6 text-2xl font-bold text-white">コメント</h3>

      {/* コメント投稿フォーム */}
      <div className="mb-8">
        <textarea
          value={newComment}
          onChange={e => setNewComment(e.target.value)}
          placeholder="コメントを入力..."
          className="mb-4 w-full rounded-lg border border-white/10 bg-white/5 p-4 text-gray-300"
          rows={4}
        />
        <button
          onClick={submitComment}
          className="rounded-lg bg-purple-500 px-6 py-2 text-white transition-all hover:bg-purple-600"
        >
          投稿
        </button>
      </div>

      {/* コメント一覧 */}
      <div className="space-y-4">
        {comments?.items.map(comment => (
          <CommentCard
            key={comment.id}
            comment={comment}
            onReply={() => setReplyTo(comment.id)}
          />
        ))}
      </div>
    </div>
  );
};
```

#### CommentCard コンポーネント

```typescript
interface CommentCardProps {
  comment: Comment;
  onReply: () => void;
}

export const CommentCard: React.FC<CommentCardProps> = ({ comment, onReply }) => {
  return (
    <div className="rounded-lg border border-white/10 bg-white/5 p-4">
      {/* ヘッダー */}
      <div className="mb-2 flex items-center justify-between">
        <div className="flex items-center gap-2">
          <span className="text-sm font-semibold text-purple-300">
            {comment.user_name || 'Anonymous'}
          </span>
          <span className="text-xs text-gray-500">
            {new Date(comment.created_at).toLocaleDateString('ja-JP')}
          </span>
        </div>
      </div>

      {/* コメント内容 */}
      <p className="mb-4 text-gray-200">{comment.content}</p>

      {/* アクション */}
      <button
        onClick={onReply}
        className="text-sm text-purple-400 hover:text-purple-300"
      >
        返信
      </button>

      {/* 返信一覧 */}
      {comment.replies && comment.replies.length > 0 && (
        <div className="mt-4 space-y-2 border-l-2 border-purple-500/30 pl-4">
          {comment.replies.map(reply => (
            <CommentCard key={reply.id} comment={reply} onReply={onReply} />
          ))}
        </div>
      )}
    </div>
  );
};
```

### 実装優先度

- **P0（必須）**: コメント投稿、一覧表示
- **P1（推奨）**: 返信機能（スレッド）
- **P2（将来）**: コメント編集/削除、モデレーション機能

---

## 🗂️ データベースマイグレーション

### Alembicマイグレーションスクリプト

```python
"""add_user_engagement_features

Revision ID: phase8_engagement
Revises: 9e8d7c6b5a4f
Create Date: 2025-11-17

"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy.dialects import mysql

# revision identifiers, used by Alembic.
revision = 'phase8_engagement'
down_revision = '9e8d7c6b5a4f'
branch_labels = None
depends_on = None


def upgrade() -> None:
    # favoritesテーブル作成
    op.create_table(
        'favorites',
        sa.Column('id', sa.String(255), primary_key=True, index=True),
        sa.Column('user_id', sa.String(255), nullable=False, index=True),
        sa.Column('item_type', sa.String(50), nullable=False, index=True),
        sa.Column('item_id', sa.String(255), nullable=False, index=True),
        sa.Column('note', sa.Text, nullable=True),
        sa.Column('tags', sa.Text, nullable=True),
        sa.Column('created_at', sa.DateTime, nullable=False),
        sa.Column('updated_at', sa.DateTime, nullable=False),
    )
    op.create_index(
        'ix_favorites_user_item',
        'favorites',
        ['user_id', 'item_type', 'item_id'],
        unique=True
    )

    # ratingsテーブル作成
    op.create_table(
        'ratings',
        sa.Column('id', sa.String(255), primary_key=True, index=True),
        sa.Column('user_id', sa.String(255), nullable=False, index=True),
        sa.Column('item_type', sa.String(50), nullable=False, index=True),
        sa.Column('item_id', sa.String(255), nullable=False, index=True),
        sa.Column('stars', sa.Integer, nullable=True),
        sa.Column('liked', sa.Boolean, nullable=False, default=False, index=True),
        sa.Column('comment', sa.Text, nullable=True),
        sa.Column('created_at', sa.DateTime, nullable=False),
        sa.Column('updated_at', sa.DateTime, nullable=False),
    )
    op.create_index(
        'ix_ratings_user_item',
        'ratings',
        ['user_id', 'item_type', 'item_id'],
        unique=True
    )

    # commentsテーブル作成
    op.create_table(
        'comments',
        sa.Column('id', sa.String(255), primary_key=True, index=True),
        sa.Column('user_id', sa.String(255), nullable=False, index=True),
        sa.Column('user_name', sa.String(255), nullable=True),
        sa.Column('item_type', sa.String(50), nullable=False, index=True),
        sa.Column('item_id', sa.String(255), nullable=False, index=True),
        sa.Column('content', sa.Text, nullable=False),
        sa.Column('parent_id', sa.String(255), sa.ForeignKey('comments.id'), nullable=True, index=True),
        sa.Column('is_deleted', sa.Boolean, nullable=False, default=False, index=True),
        sa.Column('is_flagged', sa.Boolean, nullable=False, default=False, index=True),
        sa.Column('created_at', sa.DateTime, nullable=False),
        sa.Column('updated_at', sa.DateTime, nullable=False),
    )
    op.create_index(
        'ix_comments_item',
        'comments',
        ['item_type', 'item_id', 'created_at']
    )

    # discoveriesテーブルに評価集計カラム追加
    op.add_column('discoveries', sa.Column('average_rating', sa.Float, nullable=True, index=True))
    op.add_column('discoveries', sa.Column('rating_count', sa.Integer, nullable=False, default=0, index=True))
    op.add_column('discoveries', sa.Column('like_count', sa.Integer, nullable=False, default=0, index=True))


def downgrade() -> None:
    # discoveriesテーブルからカラム削除
    op.drop_column('discoveries', 'like_count')
    op.drop_column('discoveries', 'rating_count')
    op.drop_column('discoveries', 'average_rating')

    # commentsテーブル削除
    op.drop_index('ix_comments_item', 'comments')
    op.drop_table('comments')

    # ratingsテーブル削除
    op.drop_index('ix_ratings_user_item', 'ratings')
    op.drop_table('ratings')

    # favoritesテーブル削除
    op.drop_index('ix_favorites_user_item', 'favorites')
    op.drop_table('favorites')
```

---

## 🔐 認証・認可戦略

### Phase 8: 簡易実装（セッションベース）

**目的**: MVPとして機能実装を優先し、完全な認証システムは将来実装

#### ユーザー識別方法

1. **セッションID** - ブラウザのsessionStorageまたはlocalStorageに保存
2. **IPアドレス** - バックエンドで自動取得（フォールバック）

```typescript
// frontend/src/utils/getUserId.ts
export const getUserId = (): string => {
  let userId = localStorage.getItem('tech_dashboard_user_id');

  if (!userId) {
    // 新規ユーザー: ランダムIDを生成
    userId = `user_${Date.now()}_${Math.random().toString(36).substr(2, 9)}`;
    localStorage.setItem('tech_dashboard_user_id', userId);
  }

  return userId;
};
```

#### セキュリティ上の注意点

- ✅ **簡易実装の利点**: すぐに使える、実装コストが低い
- ⚠️ **制限事項**: ユーザー名偽装可能、複数デバイス間同期不可
- 🔒 **将来対応**: OAuth 2.0、JWT認証システムへ移行

### Phase 9以降: 完全認証システム（将来）

- **OAuth 2.0 / OpenID Connect**
- **JWT (JSON Web Token)**
- **ユーザープロフィール管理**
- **ロールベースアクセス制御（RBAC）**

---

## 📊 パフォーマンス最適化戦略

### 1. データベースインデックス

すべての主要なクエリパスに適切なインデックスを設定:

```sql
-- お気に入り高速検索
CREATE INDEX ix_favorites_user_item ON favorites(user_id, item_type, item_id);

-- 評価集計高速化
CREATE INDEX ix_ratings_item ON ratings(item_type, item_id);
CREATE INDEX ix_ratings_liked ON ratings(item_type, item_id, liked);

-- コメント取得高速化
CREATE INDEX ix_comments_item ON comments(item_type, item_id, created_at);
```

### 2. キャッシング戦略

#### サーバー側（FastAPI）

```python
from functools import lru_cache
from .cache import cached

# 評価統計は5分間キャッシュ
@router.get("/ratings/{item_type}/{item_id}/stats")
@cached(ttl_seconds=300)
async def get_rating_stats(...):
    pass
```

#### クライアント側（React Query）

```typescript
// お気に入り状態は1分間キャッシュ
const { data } = useQuery({
  queryKey: ['favorite-status', userId, itemType, itemId],
  queryFn: fetchFavoriteStatus,
  staleTime: 60000, // 1分
});

// 評価統計は5分間キャッシュ
const { data: stats } = useQuery({
  queryKey: ['rating-stats', itemType, itemId],
  queryFn: fetchRatingStats,
  staleTime: 300000, // 5分
});
```

### 3. 集計カラムの事前計算

評価集計は毎回計算せず、`discoveries.average_rating`などに保存:

```python
async def update_rating_aggregates(
    item_type: str,
    item_id: str,
    db: AsyncSession
):
    """
    評価集計を更新

    新しい評価が追加/更新されたときに呼び出す
    """
    # 平均評価を計算
    avg_query = select(func.avg(Rating.stars)).where(
        Rating.item_type == item_type,
        Rating.item_id == item_id,
        Rating.stars.isnot(None)
    )
    avg_result = await db.execute(avg_query)
    average_rating = avg_result.scalar()

    # 評価数を計算
    count_query = select(func.count(Rating.id)).where(
        Rating.item_type == item_type,
        Rating.item_id == item_id,
        Rating.stars.isnot(None)
    )
    count_result = await db.execute(count_query)
    rating_count = count_result.scalar() or 0

    # いいね数を計算
    like_query = select(func.count(Rating.id)).where(
        Rating.item_type == item_type,
        Rating.item_id == item_id,
        Rating.liked == True
    )
    like_result = await db.execute(like_query)
    like_count = like_result.scalar() or 0

    # Discoveryを更新
    if item_type == "discovery":
        update_stmt = (
            update(Discovery)
            .where(Discovery.id == item_id)
            .values(
                average_rating=average_rating,
                rating_count=rating_count,
                like_count=like_count
            )
        )
        await db.execute(update_stmt)
        await db.commit()
```

### 4. ページネーション

すべてのリスト系APIでページネーションを実装:

```python
@router.get("/comments/{item_type}/{item_id}")
async def get_comments(
    skip: int = Query(0, ge=0),
    limit: int = Query(50, ge=1, le=500),  # 最大500件
    ...
):
    pass
```

---

## 🧪 テスト戦略

### ユニットテスト

```python
# tests/test_favorites_api.py
async def test_create_favorite():
    """お気に入り作成テスト"""
    response = await client.post("/api/favorites", json={
        "user_id": "test_user",
        "item_type": "discovery",
        "item_id": "test_discovery",
    })
    assert response.status_code == 200
    assert response.json()["item_type"] == "discovery"

async def test_duplicate_favorite():
    """重複お気に入り作成エラーテスト"""
    # 1回目: 成功
    await client.post("/api/favorites", json={...})

    # 2回目: 409 Conflict
    response = await client.post("/api/favorites", json={...})
    assert response.status_code == 409
```

### 統合テスト

```python
# tests/test_rating_aggregation.py
async def test_rating_aggregation():
    """評価集計の整合性テスト"""
    # 5件の評価を投稿
    for stars in [5, 4, 5, 3, 5]:
        await client.post("/api/ratings", json={
            "user_id": f"user_{stars}",
            "item_type": "discovery",
            "item_id": "test_discovery",
            "stars": stars,
        })

    # 統計を確認
    response = await client.get("/api/ratings/discovery/test_discovery/stats")
    stats = response.json()

    assert stats["rating_count"] == 5
    assert stats["average_rating"] == 4.4  # (5+4+5+3+5)/5
```

### E2Eテスト（Playwright）

```typescript
// tests/e2e/favorites.spec.ts
test('お気に入り追加と削除', async ({ page }) => {
  await page.goto('http://localhost:5173/discoveries');

  // お気に入りボタンをクリック
  await page.click('[data-testid="favorite-button-1"]');

  // お気に入りページに移動
  await page.goto('http://localhost:5173/favorites');

  // 追加したアイテムが表示されることを確認
  await expect(page.locator('[data-testid="favorite-item-1"]')).toBeVisible();
});
```

---

## 📅 実装ロードマップ

### Phase 8.1: お気に入り機能（2週間）

**Week 1: バックエンド**
- Day 1-2: データベーススキーマ設計とマイグレーション
- Day 3-4: お気に入りAPI実装（CRUD）
- Day 5-7: テスト作成と動作確認

**Week 2: フロントエンド**
- Day 1-2: FavoriteButtonコンポーネント実装
- Day 3-4: Favoritesページ実装
- Day 5: 統合テストとバグ修正
- Day 6-7: ドキュメント作成とレビュー

### Phase 8.2: 評価システム（2週間）

**Week 1: バックエンド**
- Day 1-2: ratingsテーブル設計とマイグレーション
- Day 3-4: 評価API実装（作成/更新/統計）
- Day 5: 集計処理実装
- Day 6-7: テスト作成と動作確認

**Week 2: フロントエンド**
- Day 1-3: RatingWidgetコンポーネント実装
- Day 4-5: RatingDisplayコンポーネント実装
- Day 6: 統合テストとバグ修正
- Day 7: ドキュメント作成とレビュー

### Phase 8.3: コメントシステム（3週間）

**Week 1: バックエンド**
- Day 1-2: commentsテーブル設計とマイグレーション
- Day 3-5: コメントAPI実装（CRUD、返信機能）
- Day 6-7: テスト作成と動作確認

**Week 2: フロントエンド**
- Day 1-3: CommentSectionコンポーネント実装
- Day 4-5: CommentCardコンポーネント実装（返信機能含む）
- Day 6-7: スレッド表示実装

**Week 3: 統合とポリッシュ**
- Day 1-2: 統合テストとE2Eテスト
- Day 3-4: パフォーマンス最適化
- Day 5-6: バグ修正とUI改善
- Day 7: ドキュメント作成と最終レビュー

### 総期間: 7週間（約2ヶ月）

---

## 🎯 成功指標（KPI）

### 機能採用率

| 指標 | 目標値 | 測定方法 |
|-----|--------|---------|
| お気に入り機能使用率 | 40%以上 | ユーザー数に対するお気に入り登録者数 |
| 評価機能使用率 | 30%以上 | ユーザー数に対する評価投稿者数 |
| コメント機能使用率 | 20%以上 | ユーザー数に対するコメント投稿者数 |

### エンゲージメント

| 指標 | 目標値 | 測定方法 |
|-----|--------|---------|
| お気に入り数/ユーザー | 平均5件以上 | 総お気に入り数 / アクティブユーザー数 |
| 評価数/Discovery | 平均3件以上 | 総評価数 / Discovery数 |
| コメント数/Discovery | 平均2件以上 | 総コメント数 / Discovery数 |

### パフォーマンス

| 指標 | 目標値 | 測定方法 |
|-----|--------|---------|
| API応答時間（P95） | 200ms以下 | FastAPIメトリクス |
| ページ読み込み時間 | 2秒以下 | Lighthouse |
| データベースクエリ時間 | 50ms以下 | SQLAlchemy profiling |

---

## 🔮 将来の拡張可能性

### Phase 9以降の機能候補

1. **ソーシャル機能**
   - ユーザープロフィール
   - フォロー/フォロワー
   - アクティビティフィード

2. **AI活用**
   - パーソナライズドレコメンデーション
   - 自動タグ付け
   - 感情分析によるコメントモデレーション

3. **データ分析**
   - ユーザー行動分析ダッシュボード
   - A/Bテスト機能
   - コホート分析

4. **認証システム強化**
   - OAuth 2.0 / OpenID Connect
   - Multi-Factor Authentication (MFA)
   - ロールベースアクセス制御（RBAC）

5. **通知システム**
   - お気に入りしたアイテムの更新通知
   - コメント返信通知
   - 週次/月次サマリーメール

---

## 📝 まとめ

Phase 8では、**お気に入り**、**評価**、**コメント**の3つのユーザーエンゲージメント機能を実装することで、Tech Auto-Adopter Dashboardを**情報閲覧ツール**から**コミュニティプラットフォーム**へと進化させます。

### 主要な成果物

1. **データベーススキーマ拡張**: favorites、ratings、commentsテーブル
2. **RESTful API**: 15+の新規エンドポイント
3. **Reactコンポーネント**: 10+の再利用可能なUI部品
4. **包括的テスト**: ユニット、統合、E2Eテスト
5. **ドキュメント**: API仕様書、実装ガイド

### 期待される効果

- ✅ **ユーザーエンゲージメント60%向上**
- ✅ **平均セッション時間15分達成**
- ✅ **リピート率70%達成**
- ✅ **コミュニティ形成の基盤確立**

---

**Phase 8完了後の状態**: 本番環境対応のコミュニティプラットフォームとして、ユーザーが能動的に参加できる機能が完全実装された状態。
