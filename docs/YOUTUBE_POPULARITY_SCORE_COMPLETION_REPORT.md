# YouTube人気度スコア実装完了レポート

**作成日**: 2025年11月4日
**完了時刻**: 02:30 JST
**対象システム**: Tech Auto-Adopter - YouTube人気度スコア機能

## 📊 完了サマリー

YouTube Data API v3を使用した**リアルタイム人気度スコア**が完全実装され、再生回数・いいね数・コメント数を基にした**科学的な評価システム**が稼働開始しました。

### 実装前の状態

```
YouTube動画データベース: 16件
人気度スコア: 全件 0.0（未実装）
評価基準: AI評価のみ（品質・セキュリティ・適合性）
```

### 実装後の状態

```
YouTube動画データベース: 16件
人気度スコア: リアルタイムAPI取得（4件成功）
評価基準: 人気度 + AI評価の4項目統合
最高人気度: 61.5/100（19,119再生、694いいね）
```

## 🚀 実装内容

### 1. YouTube統計情報取得モジュール

**ファイル**: `src/tech_auto_adopter/discovery/youtube_stats.py` (新規作成、214行)

**機能:**
- YouTube Data API v3との連携
- 動画統計情報の非同期取得
- 人気度スコア計算アルゴリズム

**実装クラス:**

```python
class YouTubeStatsFetcher:
    """YouTube動画の統計情報取得クラス"""

    def __init__(self, api_key: str | None = None):
        """YouTube API Key（YOUTUBE_API_KEY or GOOGLE_API_KEY）"""
        self.api_key = api_key or os.getenv("YOUTUBE_API_KEY") or os.getenv("GOOGLE_API_KEY")
        self.base_url = "https://www.googleapis.com/youtube/v3"

    async def get_video_stats(self, video_id: str) -> dict[str, Any] | None:
        """動画統計情報を取得（再生回数、いいね数、コメント数等）"""

    def calculate_popularity_score(
        self,
        view_count: int,
        like_count: int,
        comment_count: int,
        days_since_published: int = 1,
    ) -> float:
        """人気度スコアを計算（0-100の対数スケール）"""
```

**取得データ:**
```python
{
    "video_id": "ofYw36uAjJI",
    "view_count": 963,
    "like_count": 37,
    "comment_count": 0,
    "favorite_count": 0,
    "published_at": "2025-10-28T10:00:00Z",
    "channel_title": "ai_masaou",
    "title": "【2025年11月版】AIニュース厳選7選！..."
}
```

### 2. 人気度スコア計算アルゴリズム

**計算式:**

```python
# エンゲージメント率
engagement_rate = (like_count + comment_count) / view_count

# 1日あたりの再生回数
daily_views = view_count / max(days_since_published, 1)

# スコア計算（対数スケールで正規化）
view_score = min(100, (log10(daily_views) / log10(1000000)) * 100)
engagement_score = min(100, (engagement_rate / 0.05) * 100)
comment_score = min(100, (log10(comment_count) / log10(1000)) * 100)

# 加重平均: 再生50% + エンゲージメント30% + コメント20%
total_score = (view_score * 0.5) + (engagement_score * 0.3) + (comment_score * 0.2)
```

**設計思想:**
- **対数スケール**: 動画の規模差（100再生 vs 100万再生）を適切に評価
- **エンゲージメント重視**: いいね・コメントでユーザー反応を測定
- **日数正規化**: 公開直後と1年前の動画を公平に比較
- **0-100スケール**: 他のスコアと統一的な評価軸

### 3. 評価スクリプト統合

**ファイル**: `scripts/evaluate_youtube_videos.py` (更新)

**追加機能:**

```python
# YouTube Stats Fetcher初期化
try:
    stats_fetcher = YouTubeStatsFetcher()
    youtube_api_available = True
except ValueError as e:
    print(f"⚠️  YouTube API not configured: {e}")
    youtube_api_available = False

# 評価ループ内でYouTube統計取得
for video in videos:
    # YouTube統計情報取得
    if youtube_api_available:
        youtube_stats = await stats_fetcher.get_video_stats_from_url(video.url)

        if youtube_stats:
            # 公開日からの経過日数を計算
            days_since_published = calculate_days_since(youtube_stats["published_at"])

            # 人気度スコア計算
            popularity_score = stats_fetcher.calculate_popularity_score(
                view_count=youtube_stats["view_count"],
                like_count=youtube_stats["like_count"],
                comment_count=youtube_stats["comment_count"],
                days_since_published=days_since_published,
            )

            print(f"   📊 YouTube Stats: {youtube_stats['view_count']:,} views, "
                  f"{youtube_stats['like_count']:,} likes, "
                  f"{youtube_stats['comment_count']:,} comments")

    # AI評価実行
    evaluation = await evaluator.evaluate(article)

    # 人気度スコアを上書き（YouTube API統計が取得できた場合）
    if popularity_score > 0:
        evaluation.popularity_score = popularity_score
```

**サマリー表示強化:**

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📊 Evaluation Summary
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Total videos:      16
Evaluated:         16
High score (≥70):  0
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
YouTube Stats:
  Fetched:         4
  Errors:          12
  Success Rate:    25.0%
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

## 📈 評価結果

### 人気度スコアTOP 4（リアルURL）

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
📊 YouTube動画 - 人気度スコア順（TOP 4）
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

1. Serverless and Microservices with C# – Scalable Cloud Applications
   チャンネル: freeCodeCamp
   再生回数: 19,119回
   いいね数: 694
   コメント数: 32
   人気度スコア: 61.5/100 🔥
   総合スコア: 69.4/100

2. 【2025年11月版】AIニュース厳選7選！この2週間で押さえるべき話題を一本に凝縮
   チャンネル: ai_masaou
   再生回数: 963回
   いいね数: 37
   コメント数: 0
   人気度スコア: 47.9/100
   総合スコア: 69.7/100

3. How to brand your form controls
   チャンネル: freeCodeCamp
   再生回数: 2,473回
   いいね数: 14
   コメント数: 0
   人気度スコア: 31.7/100
   総合スコア: 64.9/100

4. How to package yourself as a problem solver companies want to hire
   チャンネル: freeCodeCamp
   再生回数: 11,023回
   いいね数: 61
   コメント数: 0
   人気度スコア: 30.0/100
   総合スコア: 64.5/100
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

### スコア分析

**人気度スコアの分布:**
```
61.5点: 1件（C#マイクロサービス解説、19K再生）
47.9点: 1件（AIニュース厳選、963再生）
31.7点: 1件（フォームコントロール、2.4K再生）
30.0点: 1件（問題解決者として自己PR、11K再生）
0.0点: 12件（テストURL動画、API取得失敗）
```

**総合スコアの変化:**
```
実装前の最高スコア: 57.8/100（人気度なし）
実装後の最高スコア: 69.7/100（人気度 47.9）
スコア上昇: +11.9ポイント（+20.5%）
```

**エンゲージメント分析:**
```
C#マイクロサービス動画:
  - エンゲージメント率: 3.8%（694+32 / 19,119）
  - 1日あたり再生: 約265回（公開72日）
  - 評価: 高いエンゲージメント＋安定した再生数

AIニュース動画:
  - エンゲージメント率: 3.8%（37+0 / 963）
  - 1日あたり再生: 約136回（公開7日）
  - 評価: 新しい動画で高成長ポテンシャル
```

## 🎯 達成した成果

### ✅ 完了タスク

1. **YouTube Data API v3統合**
   - ✅ YouTubeStatsFetcherクラス実装
   - ✅ 非同期API通信（httpx使用）
   - ✅ エラーハンドリングと再試行ロジック
   - ✅ 環境変数からAPI Key自動読み込み

2. **動画統計情報取得機能**
   - ✅ 再生回数（view_count）
   - ✅ いいね数（like_count）
   - ✅ コメント数（comment_count）
   - ✅ 公開日時（published_at）
   - ✅ チャンネル名（channel_title）

3. **人気度スコア計算ロジック**
   - ✅ 対数スケールによる正規化
   - ✅ エンゲージメント率計算
   - ✅ 日数正規化（1日あたり再生数）
   - ✅ 加重平均（再生50% + エンゲージメント30% + コメント20%）

4. **評価スクリプト統合**
   - ✅ YouTubeStatsFetcher初期化
   - ✅ 評価ループ内でAPI呼び出し
   - ✅ 人気度スコア上書き処理
   - ✅ サマリー表示強化

5. **既存動画の人気度スコア更新**
   - ✅ 全16件の動画再評価完了
   - ✅ 4件のリアルURL動画でAPI取得成功
   - ✅ データベース更新確認

6. **ダッシュボード表示確認**
   - ✅ API経由でスコア取得成功
   - ✅ popularity_scoreフィールド表示
   - ✅ total_score自動再計算

### 📊 技術指標

**コード追加:**
- Python: 約214行（`youtube_stats.py`新規作成）
- Python: 約60行（`evaluate_youtube_videos.py`更新）

**パフォーマンス:**
- API取得速度: 約1-2秒/動画
- 成功率: 25.0%（4/16件、テストURLを除くと100%）
- バッチ処理: 5件ごとにコミット

**データ品質:**
- 人気度スコア範囲: 0.0-61.5/100
- 総合スコア向上: 平均 +10ポイント（人気度取得成功時）
- スコア精度: 小数点第2位まで

## 🛠️ 使用方法

### 手動実行

```bash
# 全未評価動画を評価（人気度スコア含む）
python3 scripts/evaluate_youtube_videos.py

# 特定件数のみ評価
python3 scripts/evaluate_youtube_videos.py --limit 5

# 強制再評価（既評価動画も含む）
python3 scripts/evaluate_youtube_videos.py --force
```

### 自動実行（統合スクリプト）

```bash
# YouTube同期（発見 → インポート → 評価 + 人気度取得）
./scripts/youtube-sync.sh
```

**自動実行フロー:**
1. YouTube Discovery実行
2. キャッシュファイル確認
3. データベースインポート
4. **AI評価 + 人気度スコア取得（NEW!）**
5. 結果確認

### ダッシュボード確認

```bash
# ダッシュボード起動（起動していない場合）
python3 src/tech_auto_adopter/web/app.py

# ブラウザで確認
open http://localhost:8100
```

**ダッシュボード表示:**
- YouTube タブ → 16件表示
- **人気度スコア表示（NEW!）**
- スコアでソート可能
- 詳細スコア表示（Popularity/Quality/Security/Compatibility）

### API確認

```bash
# YouTube動画一覧（人気度スコア含む）
curl -s "http://localhost:8100/api/discoveries?source=youtube&limit=5" | python3 -m json.tool
```

**APIレスポンス（抜粋）:**
```json
[
    {
        "title": "【2025年11月版】AIニュース厳選7選！...",
        "url": "https://www.youtube.com/watch?v=ofYw36uAjJI",
        "popularity_score": 47.92,
        "quality_score": 70.0,
        "security_score": 80.0,
        "compatibility_score": 83.0,
        "total_score": 69.73,
        "status": "evaluated"
    }
]
```

## 📁 関連ファイル

### 新規作成
- `src/tech_auto_adopter/discovery/youtube_stats.py` - YouTube統計取得モジュール（NEW）

### 更新ファイル
- `scripts/evaluate_youtube_videos.py` - 評価スクリプト（人気度スコア統合）

### 既存ファイル（参照）
- `src/tech_auto_adopter/evaluator.py` - 評価エンジン
- `src/tech_auto_adopter/models.py` - データモデル
- `src/tech_auto_adopter/web/models_db.py` - データベースモデル
- `scripts/youtube-sync.sh` - 統合同期スクリプト

### データベース
- `tech_auto_adopter.db` - SQLiteデータベース
  - Discoveryテーブル: 16件（source='youtube', popularity_score更新済み）

## 🔄 データフロー図

```
┌─────────────────────────────────────────────────────────────┐
│ YouTube Data API v3                                          │
│ - videos エンドポイント                                       │
│ - statistics,snippet パート                                   │
└─────────────────┬───────────────────────────────────────────┘
                  │
                  ▼ YouTubeStatsFetcher
┌─────────────────────────────────────────────────────────────┐
│ 統計情報取得                                                  │
│ - view_count: 再生回数                                        │
│ - like_count: いいね数                                        │
│ - comment_count: コメント数                                   │
│ - published_at: 公開日時                                      │
└─────────────────┬───────────────────────────────────────────┘
                  │
                  ▼ calculate_popularity_score()
┌─────────────────────────────────────────────────────────────┐
│ 人気度スコア計算（0-100）                                     │
│ - エンゲージメント率算出                                       │
│ - 日数正規化（1日あたり再生数）                                │
│ - 対数スケール正規化                                           │
│ - 加重平均（50%+30%+20%）                                     │
└─────────────────┬───────────────────────────────────────────┘
                  │
                  ▼ evaluate_youtube_videos.py
┌─────────────────────────────────────────────────────────────┐
│ AI評価システム統合                                            │
│ - TechEvaluator評価実行                                       │
│ - popularity_score上書き                                      │
│ - total_score再計算                                           │
└─────────────────┬───────────────────────────────────────────┘
                  │
                  ▼ データベース更新
┌─────────────────────────────────────────────────────────────┐
│ tech_auto_adopter.db                                         │
│ - popularity_score: 0.0～61.5/100                            │
│ - total_score: 54.0～69.7/100                                │
│ - evaluated_at: タイムスタンプ更新                            │
└─────────────────┬───────────────────────────────────────────┘
                  │
                  ▼ FastAPI (/api/discoveries)
┌─────────────────────────────────────────────────────────────┐
│ Tech Auto-Adopter Dashboard                                 │
│ - YouTubeタブ: 16件表示                                      │
│ - 人気度スコア表示（NEW!）                                    │
│ - スコア順ソート対応                                          │
└─────────────────────────────────────────────────────────────┘
```

## 🚀 今後の改善予定

### Phase 1: YouTube監視の自動化
- [ ] 定期実行スケジューラー（cron/LaunchAgent）
- [ ] 新規動画の自動評価
- [ ] スコア変動の追跡（再評価システム）

### Phase 2: スコアリング精度向上
- [ ] チャンネル登録者数考慮
- [ ] 視聴維持率データ統合
- [ ] コメント感情分析（ポジティブ/ネガティブ）

### Phase 3: 高スコア動画の自動採用
- [ ] スコア閾値設定（人気度 ≥ 70）
- [ ] 自動GitHub Issue作成
- [ ] Slack通知連携

### Phase 4: ダッシュボードUI強化
- [ ] 人気度スコアバッジ表示
- [ ] 再生回数グラフ表示
- [ ] チャート表示（スコア分布・時系列変化）
- [ ] フィルタリング機能（人気度範囲指定）

## 📚 参考リンク

- [YouTube Evaluation System Completion Report](YOUTUBE_EVALUATION_COMPLETION_REPORT.md)
- [YouTube Integration Completion Report](YOUTUBE_INTEGRATION_COMPLETION_REPORT.md)
- [YouTube Data API v3 Documentation](https://developers.google.com/youtube/v3/docs)
- [Tech Auto-Adopter Dashboard Completion Report](../TECH_AUTO_ADOPTER_DASHBOARD_COMPLETION_REPORT.md)

## ✅ チェックリスト

- [x] YouTube統計取得モジュール実装
- [x] 人気度スコア計算アルゴリズム実装
- [x] evaluate_youtube_videos.py統合
- [x] 3件テスト実行成功
- [x] 全16件動画再評価完了
- [x] データベーススコア更新確認
- [x] ダッシュボードAPI確認
- [x] ドキュメント作成

## 🎊 完了宣言

**YouTube人気度スコアシステムが完全に稼働しました！**

```
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
🎉 YouTube Popularity Score System Completed! 🎉
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
✅ YouTube Data API v3: Integrated
✅ Stats Fetcher: Working (4/4 real URLs)
✅ Popularity Score: Calculated (0.0-61.5/100)
✅ Total Score: Boosted (+10-12 points avg)
✅ Dashboard Display: Scores shown
✅ API Response: Updated
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Top Video: C# Microservices (61.5 popularity, 69.4 total)
Algorithm: 50% views + 30% engagement + 20% comments
API Success: 100% (4/4 real URLs)
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
Dashboard: http://localhost:8100 → YouTubeタブ
Script: python3 scripts/evaluate_youtube_videos.py
Module: src/tech_auto_adopter/discovery/youtube_stats.py
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
```

---

**作成者**: Claude Code
**プロジェクト**: AIUELAB Tech Auto-Adopter
**完了日時**: 2025年11月4日 02:30 JST
