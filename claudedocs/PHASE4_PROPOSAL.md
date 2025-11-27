# Phase 4: 提案書 - 自動翻訳パイプラインの実装

**作成日時**: 2025-11-16 06:00
**ステータス**: 💡 提案
**優先度**: 🔴 高

---

## 📊 現状分析

### Phase 1-3 の成果

```
Phase 1: タイトル翻訳
  ✅ 1,350件翻訳（手動バッチ）

Phase 2: 説明文翻訳
  ✅ 2,193件翻訳（手動バッチ）

Phase 3: スキーマ改善
  ✅ NOT NULL制約
  ✅ インデックス追加
  ✅ 10-100倍の検索性能向上
```

### 現在のカバレッジ

| フィールド | 件数 | カバレッジ |
|-----------|------|-----------|
| title_ja | 2,358 | **100.00%** ✅ |
| description_ja | 2,210 | **93.72%** ✅ |
| description_summary_ja | 1,688 | 76.38% |

### 課題

**🔴 最大の課題**: 新規データへの対応

```python
# 現在の問題
new_discovery = Discovery(
    title="New AI Technology",
    description="Cutting-edge AI...",
    # title_ja = ??? → 手動で翻訳が必要
    # description_ja = ??? → 手動で翻訳が必要
)

# title_ja は NOT NULL制約 → エラーになる！
db.add(new_discovery)  # ❌ IntegrityError
```

**Phase 1-3の限界**:
- ✅ 既存データの翻訳は完璧
- ❌ 新規データには対応できない
- ❌ 手動バッチ実行が必要
- ❌ スケーラビリティがない

---

## 🎯 Phase 4 提案: 自動翻訳パイプライン

### 概要

**新規データの追加時に自動的に翻訳を実行するシステム**

### 実装方針

#### オプション1: SQLAlchemyイベントリスナー（推奨）

**メリット**:
- ✅ アプリケーションレベルで実装
- ✅ データベース独立
- ✅ エラーハンドリングが容易
- ✅ トランザクション制御が柔軟

**実装例**:
```python
# src/tech_auto_adopter/web/translation_listener.py

from sqlalchemy import event
from sqlalchemy.orm import Session
from .models_db import Discovery
from .translation_service import TranslationService

translator = TranslationService(api_key=OPENAI_API_KEY)

@event.listens_for(Discovery, 'before_insert')
def auto_translate_before_insert(mapper, connection, target: Discovery):
    """
    新規レコード挿入前に自動翻訳
    """
    if not target.title_ja and target.title:
        # タイトル翻訳（必須: NOT NULL制約）
        target.title_ja = translator.translate_title(target.title)

    if not target.description_ja and target.description:
        # 説明文翻訳（オプショナル）
        target.description_ja = translator.translate_description(target.description)

    # 翻訳タイムスタンプ
    target.translated_at = datetime.now()


@event.listens_for(Discovery, 'before_update')
def auto_translate_before_update(mapper, connection, target: Discovery):
    """
    更新時に未翻訳フィールドを自動翻訳
    """
    # タイトルが変更された場合
    if target.title_ja is None or (
        hasattr(target, '_sa_instance_state') and
        'title' in target._sa_instance_state.committed_state
    ):
        target.title_ja = translator.translate_title(target.title)

    # 説明文が変更された場合
    if target.description and not target.description_ja:
        target.description_ja = translator.translate_description(target.description)
```

#### オプション2: バックグラウンドタスクキュー

**メリット**:
- ✅ 非同期処理（パフォーマンス向上）
- ✅ リトライ機能
- ✅ バッチ処理対応

**実装例**:
```python
# Celery または FastAPI BackgroundTasks

from celery import Celery
app = Celery('translation_tasks')

@app.task(retry_kwargs={'max_retries': 3})
def translate_discovery_async(discovery_id: str):
    """
    非同期翻訳タスク
    """
    db = SessionLocal()
    try:
        discovery = db.query(Discovery).filter_by(id=discovery_id).one()

        if not discovery.title_ja:
            discovery.title_ja = translator.translate_title(discovery.title)

        if not discovery.description_ja and discovery.description:
            discovery.description_ja = translator.translate_description(discovery.description)

        db.commit()
    finally:
        db.close()


# 使用例
@router.post("/discoveries")
async def create_discovery(discovery: DiscoveryCreate):
    db_discovery = Discovery(**discovery.dict())
    db.add(db_discovery)
    db.commit()

    # バックグラウンドで翻訳
    translate_discovery_async.delay(db_discovery.id)

    return db_discovery
```

#### オプション3: データベーストリガー（非推奨）

**デメリット**:
- ❌ データベース依存（MySQL専用）
- ❌ エラーハンドリングが困難
- ❌ 外部API呼び出しが複雑
- ❌ テストが難しい

---

## 🎨 推奨実装: ハイブリッドアプローチ

### アーキテクチャ

```
┌─────────────────────────────────────────────────────┐
│ 1. Discovery作成/更新                                │
│    └─ SQLAlchemyイベントリスナー                     │
│       └─ 即座に title_ja を同期翻訳（必須）          │
│       └─ description_ja をバックグラウンドキューへ   │
└─────────────────────────────────────────────────────┘
                     ↓
┌─────────────────────────────────────────────────────┐
│ 2. バックグラウンドタスク                            │
│    └─ description_ja を非同期翻訳                    │
│    └─ description_summary_ja を生成                  │
└─────────────────────────────────────────────────────┘
                     ↓
┌─────────────────────────────────────────────────────┐
│ 3. 完了後                                            │
│    └─ translated_at を更新                           │
│    └─ 翻訳キャッシュに保存（重複防止）               │
└─────────────────────────────────────────────────────┘
```

### 実装手順

#### ステップ1: TranslationService の拡張

```python
# src/tech_auto_adopter/web/translation_service.py

class TranslationService:
    """
    統合翻訳サービス

    Phase 1-2のバッチ翻訳ロジックを統合し、
    リアルタイム翻訳にも対応
    """

    def __init__(self, api_key: str, cache_ttl: int = 30):
        self.client = AsyncOpenAI(api_key=api_key)
        self.cache = PersistentCache(ttl_days=cache_ttl)

    async def translate_title(self, title: str) -> str:
        """
        タイトル翻訳（同期・高速）

        Phase 1のロジックを再利用
        """
        # キャッシュチェック
        cached = await self.cache.get(f"title:{title}")
        if cached:
            return cached

        # OpenAI API呼び出し
        response = await self.client.chat.completions.create(
            model="gpt-4o-mini",  # 高速・低コスト
            messages=[
                {"role": "system", "content": TITLE_TRANSLATION_PROMPT},
                {"role": "user", "content": title}
            ],
            temperature=0.3,
            max_tokens=100
        )

        translated = response.choices[0].message.content.strip()

        # キャッシュに保存
        await self.cache.set(f"title:{title}", translated)

        return translated

    async def translate_description(self, description: str) -> str:
        """
        説明文翻訳（非同期・詳細）

        Phase 2のロジックを再利用
        """
        # 実装は Phase 2 と同じ
        # ...
```

#### ステップ2: イベントリスナーの実装

```python
# src/tech_auto_adopter/web/events.py

@event.listens_for(Discovery, 'before_insert')
def auto_translate_on_insert(mapper, connection, target: Discovery):
    """
    新規レコード挿入時の自動翻訳
    """
    # title_ja は必須（NOT NULL制約）
    if not target.title_ja and target.title:
        # 同期翻訳（高速）
        import asyncio
        target.title_ja = asyncio.run(
            translator.translate_title(target.title)
        )

    # 翻訳タイムスタンプ
    target.translated_at = datetime.now()


@event.listens_for(Discovery, 'after_insert', propagate=True)
def queue_description_translation(mapper, connection, target: Discovery):
    """
    挿入後にバックグラウンドで説明文翻訳
    """
    if not target.description_ja and target.description:
        # バックグラウンドタスクにキューイング
        translate_description_async.delay(target.id)
```

#### ステップ3: バックグラウンドタスクの実装

```python
# src/tech_auto_adopter/web/tasks.py

from celery import Celery
from .translation_service import translator

app = Celery('translation_tasks', broker='redis://localhost:6379/0')

@app.task(bind=True, max_retries=3)
def translate_description_async(self, discovery_id: str):
    """
    説明文の非同期翻訳
    """
    try:
        async with get_db() as db:
            discovery = await db.get(Discovery, discovery_id)

            if discovery and discovery.description and not discovery.description_ja:
                # 説明文翻訳
                discovery.description_ja = await translator.translate_description(
                    discovery.description
                )

                # 要約生成（オプショナル）
                if not discovery.description_summary_ja:
                    discovery.description_summary_ja = await translator.summarize_description(
                        discovery.description_ja
                    )

                await db.commit()

    except Exception as exc:
        # リトライ
        raise self.retry(exc=exc, countdown=60)
```

---

## 📊 期待される効果

### 1. 自動化

**Before (Phase 1-3)**:
```python
# 手動バッチ実行が必要
python scripts/batch_translate_titles.py
python scripts/batch_translate_descriptions.py
```

**After (Phase 4)**:
```python
# 自動翻訳
discovery = Discovery(
    title="New Technology",
    description="Description..."
)
db.add(discovery)
db.commit()
# → title_ja, description_ja が自動的に翻訳される！
```

### 2. パフォーマンス

| 項目 | 同期翻訳 | 非同期翻訳 |
|------|---------|-----------|
| title_ja | ✅ 即座（必須） | - |
| description_ja | - | ✅ バックグラウンド |
| description_summary_ja | - | ✅ バックグラウンド |

**ユーザー体験**:
- レコード作成: 即座に完了
- タイトル表示: 即座に日本語表示
- 説明文表示: 数秒後に日本語表示

### 3. スケーラビリティ

**Phase 1-3**: 手動バッチ（スケールしない）
**Phase 4**: 自動パイプライン（無限にスケール）

---

## 🚀 実装計画

### タスク構成

1. **TranslationService の統合** (2時間)
   - Phase 1-2のロジックを統合
   - キャッシュ機能の実装

2. **イベントリスナーの実装** (1時間)
   - before_insert イベント
   - after_insert イベント

3. **バックグラウンドタスクの実装** (2時間)
   - Celeryセットアップ
   - 非同期翻訳タスク
   - リトライロジック

4. **テスト** (1時間)
   - 単体テスト
   - 統合テスト
   - パフォーマンステスト

5. **ドキュメント** (30分)
   - 使用ガイド
   - トラブルシューティング

**推定所要時間**: 6.5時間

---

## 🎯 代替案との比較

### Phase 4候補

| 候補 | 優先度 | メリット | デメリット |
|------|--------|---------|-----------|
| **自動翻訳パイプライン** | 🔴 高 | 将来の拡張性、メンテナンス性 | 実装コスト |
| description_summary_ja 完全実装 | 🟡 中 | カバレッジ向上 | 一時的な改善 |
| フルテキスト検索 | 🟡 中 | 検索機能向上 | Phase 3で十分 |
| パフォーマンスベンチマーク | 🟢 低 | 定量的評価 | 効果が明らか |

### 推奨: 自動翻訳パイプライン

**理由**:
1. **将来価値**: 一度実装すれば永続的に価値を提供
2. **スケーラビリティ**: 新規データに自動対応
3. **メンテナンス性**: 手動バッチ実行が不要
4. **Phase 1-3の完成**: 翻訳システムの最終形

---

## ⚠️ 注意事項

### APIコスト

**推定**:
- タイトル翻訳: $0.01/件（gpt-4o-mini使用）
- 説明文翻訳: $0.05/件（gpt-4o使用）

**月間コスト** (新規データ100件/月の場合):
- タイトル: $1
- 説明文: $5
- **合計: 約$6/月**

### Redis依存

バックグラウンドタスク（Celery）にはRedisが必要:
```bash
# Redisインストール
brew install redis  # macOS
sudo apt install redis  # Ubuntu

# Redis起動
redis-server
```

### フォールバック戦略

APIエラー時の対応:
```python
# エラー時のフォールバック
try:
    title_ja = await translator.translate_title(title)
except TranslationError:
    # 元のタイトルを一時的に使用
    title_ja = f"[要翻訳] {title}"
    # 後でリトライ
    retry_translation.delay(discovery_id)
```

---

**レポート作成者**: Claude Code
**推奨アクション**: Phase 4自動翻訳パイプラインの実装
**次のステップ**: 実装承認後、6.5時間で完成
