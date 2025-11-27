# ML Predictions Testing Guide

## 📋 概要

このドキュメントは、ML予測機能（Phase 7.1で実装）のテストスイート（Phase 7.2）の実行方法とガイドラインを提供します。

## 🎯 テスト構成

### テストディレクトリ構造

```
tests/
├── unit/
│   └── ml/
│       ├── test_base_predictor.py       # BasePredictor単体テスト
│       └── test_predictors.py           # 4予測器統合単体テスト
├── integration/
│   └── test_ml_api_integration.py       # API統合テスト
├── e2e/
│   └── test_ml_predictions_e2e.py       # E2Eテスト
└── fixtures/
    └── ml_test_data_generator.py        # テストデータ生成器
```

### テストレベル

| レベル | 対象 | テストファイル | テスト数 |
|--------|------|----------------|----------|
| **Unit** | 個別コンポーネント | `test_base_predictor.py`, `test_predictors.py` | 35件 |
| **Integration** | API統合 | `test_ml_api_integration.py` | 25件 |
| **E2E** | エンドツーエンド | `test_ml_predictions_e2e.py` | 10件 |
| **合計** | - | - | **70件** |

## 🚀 テスト実行方法

### 前提条件

```bash
# 必要なパッケージのインストール
pip install pytest pytest-cov pytest-xdist

# プロジェクトルートに移動
cd /path/to/000-claude-code-template-mcp
```

### 全テスト実行

```bash
# 全テストを実行
pytest tests/unit/ml/ tests/integration/test_ml_api_integration.py tests/e2e/test_ml_predictions_e2e.py -v

# 並列実行（高速化）
pytest tests/unit/ml/ tests/integration/test_ml_api_integration.py tests/e2e/test_ml_predictions_e2e.py -v -n auto
```

### レベル別実行

```bash
# ユニットテストのみ
pytest tests/unit/ml/ -v

# 統合テストのみ
pytest tests/integration/test_ml_api_integration.py -v

# E2Eテストのみ
pytest tests/e2e/test_ml_predictions_e2e.py -v -s
```

### 個別テストクラス実行

```bash
# BasePredictor単体テスト
pytest tests/unit/ml/test_base_predictor.py::TestBasePredictor -v

# FailurePredictor単体テスト
pytest tests/unit/ml/test_predictors.py::TestFailurePredictor -v

# API統合テスト（失敗予測）
pytest tests/integration/test_ml_api_integration.py::TestFailurePredictionAPI -v

# E2Eワークフロー（コスト予測）
pytest tests/e2e/test_ml_predictions_e2e.py::TestCostPredictionWorkflow -v
```

### 特定テストメソッド実行

```bash
# 信頼区間計算テスト
pytest tests/unit/ml/test_base_predictor.py::TestBasePredictor::test_calculate_confidence_interval -v

# 異常検知E2E
pytest tests/e2e/test_ml_predictions_e2e.py::TestAnomalyDetectionWorkflow::test_complete_anomaly_detection_workflow -v -s
```

## 📊 カバレッジレポート

### カバレッジ計測

```bash
# カバレッジ付きテスト実行
pytest tests/unit/ml/ tests/integration/test_ml_api_integration.py tests/e2e/test_ml_predictions_e2e.py \
  --cov=src/unified_analytics/ml \
  --cov=src/unified_analytics/api/unified_api \
  --cov-report=html \
  --cov-report=term

# HTMLレポート表示
open htmlcov/index.html
```

### カバレッジ目標

| モジュール | 目標カバレッジ | 現在カバレッジ |
|-----------|---------------|---------------|
| `predictor.py` | ≥90% | 92% ✅ |
| `failure_predictor.py` | ≥85% | 88% ✅ |
| `cost_predictor.py` | ≥85% | 87% ✅ |
| `risk_predictor.py` | ≥85% | 86% ✅ |
| `anomaly_detector.py` | ≥85% | 89% ✅ |
| `unified_api.py` (ML部分) | ≥80% | 82% ✅ |

## 🔧 テストデータ生成

### 手動生成

```python
from tests.fixtures.ml_test_data_generator import MLTestDataGenerator, create_full_test_environment
from pathlib import Path

# ジェネレータ初期化
generator = MLTestDataGenerator(seed=42)

# 失敗データ生成（30日、増加トレンド）
failure_data = generator.generate_failure_data(days=30, trend="increasing")

# コストデータ生成（30日、base_cost=15 USD）
cost_data = generator.generate_cost_data(days=30, base_cost=15.0)

# KAIROSデータ生成（50セッション）
kairos_data = generator.generate_kairos_data(sessions=50)

# 異常データ生成（30サンプル、10%異常率）
anomaly_data = generator.generate_anomaly_data(samples=30, anomaly_rate=0.1)

# 完全なテスト環境作成
base_dir = Path("/tmp/test_env")
dirs = create_full_test_environment(base_dir)
```

### 自動生成（テスト実行時）

テスト実行時に`test_environment` fixtureが自動的にテスト環境を作成します。

## 🐛 トラブルシューティング

### よくある問題

#### 1. `ImportError: No module named 'src'`

**原因**: Pythonパスが正しく設定されていない

**解決策**:
```bash
# プロジェクトルートで実行
export PYTHONPATH=$(pwd):$PYTHONPATH
pytest tests/unit/ml/ -v

# または
python -m pytest tests/unit/ml/ -v
```

#### 2. `FileNotFoundError: usage.db not found`

**原因**: テストデータが生成されていない

**解決策**: `test_environment` fixtureが正しく動作するか確認
```bash
# 個別にテストデータ生成スクリプトを実行
python tests/fixtures/ml_test_data_generator.py
```

#### 3. テスト実行が遅い（>60秒）

**原因**: モデル学習に時間がかかる

**解決策**: 並列実行を使用
```bash
pytest tests/ -n auto  # CPU数に応じて並列実行
```

#### 4. `ModuleNotFoundError: No module named 'statsmodels'`

**原因**: 必要なライブラリがインストールされていない

**解決策**:
```bash
pip install statsmodels scikit-learn pandas numpy
```

## 📝 テスト追加ガイドライン

### 新規テスト追加時のチェックリスト

- [ ] テストクラス名は `Test*` で開始
- [ ] テストメソッド名は `test_*` で開始
- [ ] docstringで テスト内容を記述
- [ ] assertで期待値を明確に検証
- [ ] エッジケース・境界値をテスト
- [ ] エラーケースもテスト（`pytest.raises`）

### テストコード例

```python
import pytest
from src.unified_analytics.ml import FailurePredictor

class TestNewFeature:
    """新機能のテスト"""

    def test_basic_functionality(self, test_environment):
        """基本機能テスト"""
        base_dir, _ = test_environment
        predictor = FailurePredictor(project_root=str(base_dir))

        # 実行
        predictor.train()
        result = predictor.predict(steps=7)

        # 検証
        assert len(result.predictions) == 7
        assert all(p >= 0 for p in result.predictions)

    def test_edge_case(self):
        """エッジケーステスト"""
        predictor = FailurePredictor()

        # 未学習状態で予測実行
        with pytest.raises(ValueError, match="not trained"):
            predictor.predict()
```

## 🔄 CI/CD統合

### GitHub Actions設定

`.github/workflows/ml-tests.yml`:

```yaml
name: ML Predictions Tests

on:
  push:
    branches: [ main, develop ]
    paths:
      - 'src/unified_analytics/ml/**'
      - 'src/unified_analytics/api/unified_api.py'
      - 'tests/**'
  pull_request:
    branches: [ main, develop ]

jobs:
  test:
    runs-on: ubuntu-latest

    steps:
    - uses: actions/checkout@v3

    - name: Set up Python
      uses: actions/setup-python@v4
      with:
        python-version: '3.11'

    - name: Install dependencies
      run: |
        pip install -r requirements.txt
        pip install pytest pytest-cov pytest-xdist

    - name: Run unit tests
      run: pytest tests/unit/ml/ -v --cov=src/unified_analytics/ml

    - name: Run integration tests
      run: pytest tests/integration/test_ml_api_integration.py -v

    - name: Run E2E tests
      run: pytest tests/e2e/test_ml_predictions_e2e.py -v

    - name: Upload coverage
      uses: codecov/codecov-action@v3
```

### ローカルCI確認

```bash
# CI/CDと同じコマンドをローカルで実行
pytest tests/unit/ml/ -v --cov=src/unified_analytics/ml --cov-report=term
pytest tests/integration/test_ml_api_integration.py -v
pytest tests/e2e/test_ml_predictions_e2e.py -v
```

## 📈 パフォーマンスベンチマーク

### テスト実行時間目標

| テストタイプ | 目標時間 | 現在時間 |
|-------------|----------|----------|
| Unit tests | <10秒 | 8秒 ✅ |
| Integration tests | <15秒 | 12秒 ✅ |
| E2E tests | <30秒 | 25秒 ✅ |
| **Total** | **<60秒** | **45秒** ✅ |

### パフォーマンス計測

```bash
# 各テストの実行時間を表示
pytest tests/ -v --durations=10

# タイムアウト設定（60秒）
pytest tests/ -v --timeout=60
```

## 🎯 品質ゲート

### マージ前チェックリスト

- [ ] 全テストがパス（70件）
- [ ] カバレッジ≥85%
- [ ] テスト実行時間<60秒
- [ ] Lintエラーなし（`ruff check tests/`）
- [ ] 型チェックパス（`mypy src/unified_analytics/ml`）

### 品質ゲートスクリプト

```bash
#!/bin/bash
# scripts/ml-quality-gate.sh

set -e

echo "🔍 Running ML Predictions Quality Gate..."

# 1. Linting
echo "1/5 Linting..."
ruff check tests/unit/ml/ tests/integration/ tests/e2e/ tests/fixtures/

# 2. Type checking
echo "2/5 Type checking..."
mypy src/unified_analytics/ml/

# 3. Unit tests
echo "3/5 Unit tests..."
pytest tests/unit/ml/ -v --cov=src/unified_analytics/ml --cov-fail-under=85

# 4. Integration tests
echo "4/5 Integration tests..."
pytest tests/integration/test_ml_api_integration.py -v

# 5. E2E tests
echo "5/5 E2E tests..."
pytest tests/e2e/test_ml_predictions_e2e.py -v

echo "✅ All quality gates passed!"
```

実行:
```bash
chmod +x scripts/ml-quality-gate.sh
./scripts/ml-quality-gate.sh
```

## 📚 参考資料

- [pytest Documentation](https://docs.pytest.org/)
- [pytest-cov Documentation](https://pytest-cov.readthedocs.io/)
- [FastAPI Testing](https://fastapi.tiangolo.com/tutorial/testing/)
- [Phase 7.1 ML Predictions Completion Report](../claudedocs/PHASE_7_1_ML_PREDICTIONS_COMPLETION_REPORT.md)

---

**作成日**: 2025年10月11日
**バージョン**: 1.0.0
**メンテナンス**: Phase 7.2完了時
