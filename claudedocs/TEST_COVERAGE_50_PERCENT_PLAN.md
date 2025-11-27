# テストカバレッジ50%達成計画

## 現状分析

**現在のカバレッジ**: 9%
- 総ステートメント数: 20,369
- カバー済み: 2,375 (9%)
- 未カバー: 17,994 (91%)

**目標**: 50% カバレッジ
- 必要カバー数: 10,185ステートメント
- 追加必要カバー数: 7,810ステートメント

## フェーズ別実行計画

### Phase 1: 高価値モジュールの優先テスト (目標: 20% → 30%)

**期間**: 1-2週間
**焦点**: ビジネスロジックとクリティカルパス

#### 1.1 統合失敗データベース (unified_systems/)
現在: 14-39%の部分カバレッジ → 目標: 70%

**優先ファイル**:
- `failure_database.py` (195行, 17%カバー)
  - テスト: CRUD操作の基本テスト
  - テスト: クエリフィルタリングの検証
  - テスト: エラーハンドリング

- `search_engine.py` (171行, 14%カバー)
  - テスト: 全文検索機能
  - テスト: フィルタリングと並べ替え
  - テスト: 類似失敗検索

- `ml_classifier.py` (190行, 15%カバー)
  - テスト: クラスタリング機能
  - テスト: 予測機能
  - テスト: モデルの学習と保存

**実装順序**:
```bash
# 1. データベース基本操作
tests/unit/test_unified_failure_database.py

# 2. 検索エンジン
tests/unit/test_search_engine.py

# 3. ML分類器
tests/unit/test_ml_classifier.py
```

**期待カバレッジ向上**: +6% (約1,200行)

#### 1.2 コア協議システム (consultation_*)
現在: 0-6%カバー → 目標: 60%

**優先ファイル**:
- `consultation_monitor.py` (245行, 0%カバー)
  - テスト: リアルタイム監視機能
  - テスト: メトリクス収集
  - テスト: アラート生成

- `consultation_security.py` (237行, 0%カバー)
  - テスト: 認証・認可
  - テスト: レート制限
  - テスト: 入力検証

**実装順序**:
```bash
# 1. 監視システム
tests/unit/test_consultation_monitor.py

# 2. セキュリティシステム
tests/unit/test_consultation_security.py
```

**期待カバレッジ向上**: +4% (約800行)

### Phase 2: 統合MCPマネージャーのテスト (目標: 30% → 40%)

**期間**: 1-2週間
**焦点**: unified_mcpモジュール群

#### 2.1 MCPマネージャーコア
現在: 0%カバー → 目標: 60%

**優先ファイル**:
- `manager.py` (212行)
  - テスト: サーバー起動/停止
  - テスト: ヘルスチェック
  - テスト: 設定管理

- `process_manager.py` (280行)
  - テスト: プロセス管理
  - テスト: ポート割り当て
  - テスト: クラッシュリカバリ

- `port_manager.py` (215行)
  - テスト: ポート競合検出
  - テスト: ポート解放
  - テスト: 範囲管理

**実装順序**:
```bash
# 1. プロセスマネージャー
tests/unit/test_unified_mcp_process_manager.py

# 2. ポートマネージャー
tests/unit/test_unified_mcp_port_manager.py

# 3. メインマネージャー
tests/unit/test_unified_mcp_manager.py
```

**期待カバレッジ向上**: +6% (約1,200行)

#### 2.2 プラグインシステム
現在: 0%カバー → 目標: 50%

**優先ファイル**:
- `plugin_manager.py` (186行)
  - テスト: プラグイン検出
  - テスト: プラグインロード
  - テスト: 依存関係解決

**実装順序**:
```bash
tests/unit/test_unified_mcp_plugin_manager.py
```

**期待カバレッジ向上**: +4% (約800行)

### Phase 3: KAIROSとRCA-Kaizen (目標: 40% → 50%)

**期間**: 1-2週間
**焦点**: AIシステムとワークフロー

#### 3.1 KAIROS システム
現在: 16-41%カバー → 目標: 65%

**優先ファイル**:
- `kairos/core_engine.py` (414行, 41%カバー)
  - テスト: タスク分析
  - テスト: 複雑度判定
  - テスト: エージェント委譲

- `kairos/learning_engine.py` (446行, 16%カバー)
  - テスト: 失敗パターン学習
  - テスト: 推奨生成
  - テスト: 統計収集

**実装順序**:
```bash
tests/unit/test_kairos_core_engine.py
tests/unit/test_kairos_learning_engine.py
```

**期待カバレッジ向上**: +5% (約1,000行)

#### 3.2 RCA-Kaizen システム
現在: 一部0%カバー → 目標: 55%

**優先ファイル**:
- `rca_kaizen/proactive_monitor.py` (507行, 0%カバー)
  - テスト: 予防的監視
  - テスト: パターン検出
  - テスト: アラート生成

**実装順序**:
```bash
tests/unit/test_rca_kaizen_proactive_monitor.py
```

**期待カバレッジ向上**: +5% (約1,000行)

## テスト作成ガイドライン

### 1. 優先順位の決定基準

**High Priority (最優先)**:
- ビジネスロジックを含むモジュール
- データ損失のリスクがある操作
- セキュリティ関連機能
- 外部システムとの統合ポイント

**Medium Priority (中優先)**:
- ユーティリティ関数
- データ変換ロジック
- 設定管理

**Low Priority (低優先)**:
- 単純なゲッター/セッター
- ログ出力のみの関数
- デバッグ用コード

### 2. テストパターン

#### 2.1 単体テスト (Unit Tests)
```python
# tests/unit/test_example.py
import pytest
from src.module import ExampleClass

@pytest.fixture
def example_instance():
    """テスト用インスタンス"""
    return ExampleClass()

def test_basic_functionality(example_instance):
    """基本機能のテスト"""
    result = example_instance.do_something()
    assert result is not None
    assert result.status == "success"

def test_error_handling(example_instance):
    """エラーハンドリングのテスト"""
    with pytest.raises(ValueError):
        example_instance.invalid_operation()
```

#### 2.2 統合テスト (Integration Tests)
```python
# tests/integration/test_example_integration.py
import pytest
from src.unified_systems.failure_database import get_database
from src.unified_systems.search_engine import UnifiedSearchEngine

@pytest.fixture
def integrated_system():
    """統合システムのセットアップ"""
    db = get_database()
    search = UnifiedSearchEngine(db)
    return {"db": db, "search": search}

def test_end_to_end_workflow(integrated_system):
    """エンドツーエンドワークフローのテスト"""
    db = integrated_system["db"]
    search = integrated_system["search"]

    # 失敗を記録
    failure_id = db.record_failure(...)

    # 検索できることを確認
    results = search.search(...)
    assert len(results) > 0
```

### 3. モックとスタブ

```python
from unittest.mock import Mock, patch

@patch('src.module.external_api_call')
def test_with_mock(mock_api):
    """外部API呼び出しをモック"""
    mock_api.return_value = {"status": "success"}

    result = function_that_calls_api()
    assert result is not None
    mock_api.assert_called_once()
```

### 4. カバレッジ測定

```bash
# 全体カバレッジ
pytest tests/ --cov=src --cov-report=term-missing

# 特定モジュールのカバレッジ
pytest tests/unit/test_specific.py --cov=src.specific_module --cov-report=html

# カバレッジレポート生成
pytest tests/ --cov=src --cov-report=html
open htmlcov/index.html
```

## マイルストーン

| Phase | 期間 | 目標カバレッジ | 追加行数 | 主な成果物 |
|-------|------|---------------|----------|-----------|
| Phase 1 | Week 1-2 | 30% | ~2,000 | unified_systems, consultation基本テスト |
| Phase 2 | Week 3-4 | 40% | ~2,000 | unified_mcp完全テスト |
| Phase 3 | Week 5-6 | 50% | ~2,000 | KAIROS, RCA-Kaizen統合テスト |

## 成功基準

1. **カバレッジ目標**: 50%以上
2. **品質基準**:
   - すべてのテストがパス
   - フレーキーテストなし
   - テスト実行時間 < 5分
3. **ドキュメント**:
   - 各Phase完了時にレポート作成
   - テスト戦略ドキュメント更新

## リスクと対策

### リスク1: 複雑なモジュールのテスト困難
**対策**: モック/スタブの活用、統合テストへの移行

### リスク2: 既存コードの変更が必要
**対策**: リファクタリングを最小限に、テスタビリティ改善は別タスク化

### リスク3: テスト実行時間の増加
**対策**: 並列実行、高速テストの優先、CI/CDでの分散実行

## ネクストステップ

1. **Phase 1開始**: unified_systems/failure_database.pyのテスト作成
2. **CI/CD準備**: Task 5でカバレッジゲート設定
3. **定期レビュー**: 週次でカバレッジ進捗確認

---

**作成日**: 2025-10-12
**ステータス**: Phase 1 準備完了
**次のアクション**: `tests/unit/test_unified_failure_database.py` 作成開始
