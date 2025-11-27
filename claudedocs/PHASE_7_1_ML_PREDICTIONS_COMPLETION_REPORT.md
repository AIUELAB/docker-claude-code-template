# Phase 7.1: ML予測機能 実装完了レポート

## 📊 Phase 7.1 概要

**フェーズ名**: Machine Learning Predictions & Forecasts
**実装期間**: 2025年10月11日
**ステータス**: ✅ 完了
**実装者**: Claude Code

## 🎯 実装目標

Unified Analytics Platform（RCA-Kaizen × KAIROS × OpenAI Cost統合）に機械学習による予測機能を追加し、以下の4つの予測機能を実現：

1. **失敗パターン予測** - 将来の失敗発生を予測
2. **コスト予測** - OpenAI API使用コストを予測
3. **リスク評価予測** - タスクのリスクレベルを予測
4. **異常検知** - 統計的異常値を検出

## 📁 実装ファイル一覧

### 新規作成ファイル（5ファイル）

1. **`src/unified_analytics/ml/__init__.py`** (28行)
   - MLモジュールの初期化
   - 全予測器クラスのエクスポート

2. **`src/unified_analytics/ml/predictor.py`** (245行)
   - BasePredictor抽象基底クラス
   - PredictionResult共通データクラス
   - 共通ユーティリティ関数（メトリクス計算、信頼区間計算等）

3. **`src/unified_analytics/ml/failure_predictor.py`** (290行)
   - FailurePredictor: 失敗パターン予測
   - データソース: `docs/postmortems/`, `tests/regressions/`
   - モデル: Simple Moving Average (SMA), Exponential Smoothing (ETS)

4. **`src/unified_analytics/ml/cost_predictor.py`** (292行)
   - CostPredictor: OpenAI APIコスト予測
   - データソース: `.openai_cost/usage.db` (SQLite)
   - モデル: Linear Regression, Exponential Smoothing

5. **`src/unified_analytics/ml/risk_predictor.py`** (285行)
   - RiskPredictor: タスクリスク予測
   - データソース: `.kairos/session_*.json`
   - モデル: Random Forest Classifier, Logistic Regression
   - リスクレベル: SAFE, LOW, MEDIUM, HIGH, CRITICAL

6. **`src/unified_analytics/ml/anomaly_detector.py`** (265行)
   - AnomalyDetector: 統計的異常検知
   - 手法: IQR (四分位範囲), Z-score, Isolation Forest

### 修正ファイル（2ファイル）

1. **`src/unified_analytics/dashboard.py`** (+380行)
   - Page 6: "ML Predictions" ページ追加
   - 4タブ構成: 失敗予測/コスト予測/リスク予測/異常検知
   - Plotlyによるインタラクティブな可視化

2. **`src/unified_analytics/api/unified_api.py`** (+277行)
   - 4つの予測APIエンドポイント追加
   - Pydanticレスポンスモデル定義
   - FastAPIベースのRESTful API

## 🔧 技術仕様

### 機械学習モデル

| 予測器 | モデル | ライブラリ | データソース |
|--------|--------|-----------|-------------|
| FailurePredictor | SMA, ETS | statsmodels | RCA-Kaizen (postmortems, regressions) |
| CostPredictor | Linear Regression, ETS | scikit-learn, statsmodels | OpenAI Cost DB (SQLite) |
| RiskPredictor | Random Forest, Logistic Regression | scikit-learn | KAIROS (session JSON) |
| AnomalyDetector | IQR, Z-score, Isolation Forest | scikit-learn | Unified data |

### BasePredictor共通機能

```python
class BasePredictor(ABC):
    """予測器基底クラス"""

    # 抽象メソッド（各予測器で実装必須）
    @abstractmethod
    def prepare_data(self, data: pd.DataFrame) -> Tuple[np.ndarray, Optional[np.ndarray]]

    @abstractmethod
    def train(self, data: Optional[pd.DataFrame] = None) -> Dict[str, float]

    @abstractmethod
    def predict(self, steps: int = 7, start_date: Optional[datetime] = None) -> PredictionResult

    # 共通ユーティリティ
    def calculate_metrics(self, y_true, y_pred) -> Dict[str, float]:
        """MAE, RMSE, MAPE, R²スコア計算"""

    def calculate_confidence_interval(self, predictions, std, confidence=0.95):
        """95%信頼区間計算（Z-score法）"""

    def save_model(self, filepath: Path):
        """モデル永続化（pickle）"""

    def load_model(self, filepath: Path):
        """モデル読み込み"""
```

### 自動モデル選択ロジック

```python
# CostPredictor & FailurePredictor
if len(data) < 14:
    model_type = "sma"  # 単純移動平均
elif len(data) < 30:
    model_type = "ets"  # 指数平滑法
else:
    model_type = "ets"  # ARIMAは今後実装

# RiskPredictor
# ユーザー指定（"random_forest" or "logistic"）
```

## 🌐 API仕様

### エンドポイント一覧

#### 1. 失敗パターン予測

```http
GET /api/v1/predictions/failures?steps=7
```

**パラメータ**:
- `project_root` (string, default: "."): プロジェクトルートパス
- `steps` (integer, 1-90): 予測日数

**レスポンス**:
```json
{
  "prediction": {
    "predictions": [2.3, 1.8, 2.5, ...],
    "timestamps": ["2025-10-12T00:00:00", ...],
    "confidence_lower": [1.1, 0.9, ...],
    "confidence_upper": [3.5, 2.7, ...],
    "model_name": "failure_ets",
    "metrics": {
      "mae": 0.45,
      "rmse": 0.62,
      "mape": 15.3,
      "r2": 0.82
    },
    "metadata": {
      "training_samples": 30,
      "training_date": "2025-10-11T09:30:00"
    }
  },
  "total_predicted_failures": 16,
  "average_daily_failures": 2.29
}
```

#### 2. コスト予測

```http
GET /api/v1/predictions/costs?steps=14
```

**パラメータ**:
- `project_root` (string, default: "."): プロジェクトルートパス
- `steps` (integer, 1-90): 予測日数

**レスポンス**:
```json
{
  "prediction": {
    "predictions": [12.5, 13.2, 14.1, ...],
    "timestamps": ["2025-10-12T00:00:00", ...],
    "confidence_lower": [10.2, 10.8, ...],
    "confidence_upper": [14.8, 15.6, ...],
    "model_name": "cost_ets",
    "metadata": {
      "unit": "USD"
    }
  },
  "total_predicted_cost_usd": 185.40,
  "average_daily_cost_usd": 13.24,
  "confidence_range_usd": {
    "lower": 151.20,
    "upper": 219.60
  }
}
```

#### 3. リスク予測

```http
GET /api/v1/predictions/risks?file_count=8&dir_count=3&is_duplicate=false
```

**パラメータ**:
- `project_root` (string, default: "."): プロジェクトルートパス
- `steps` (integer, 1-30): 予測ステップ数
- `file_count` (integer, optional): タスクのファイル数
- `dir_count` (integer, optional): ディレクトリ数
- `is_duplicate` (boolean, default: false): 二度手間フラグ

**レスポンス**:
```json
{
  "prediction": {
    "predictions": [45.2, 32.1, 15.3, 5.8, 1.6],
    "timestamps": ["2025-10-12T00:00:00", ...],
    "model_name": "risk_random_forest",
    "metadata": {
      "risk_levels": ["SAFE", "LOW", "MEDIUM", "HIGH", "CRITICAL"],
      "unit": "percentage"
    }
  },
  "risk_levels": ["SAFE", "LOW", "MEDIUM", "HIGH", "CRITICAL"],
  "individual_task_risk": {
    "risk_level": "MEDIUM",
    "risk_index": 2,
    "probabilities": {
      "SAFE": 0.05,
      "LOW": 0.15,
      "MEDIUM": 0.65,
      "HIGH": 0.12,
      "CRITICAL": 0.03
    },
    "features": {
      "file_count": 8,
      "dir_count": 3,
      "is_duplicate": false
    }
  }
}
```

#### 4. 異常検知

```http
GET /api/v1/predictions/anomalies?method=iqr&top_n=5
```

**パラメータ**:
- `project_root` (string, default: "."): プロジェクトルートパス
- `method` (string, default: "iqr"): 検知手法 (`iqr`/`zscore`/`isolation_forest`)
- `top_n` (integer, 1-20): 返却する異常上位件数

**レスポンス**:
```json
{
  "method": "iqr",
  "anomaly_scores": [0.0, 0.0, 1.0, 0.0, ...],
  "anomaly_count": 3,
  "anomaly_rate": 0.1,
  "top_anomalies": [
    {
      "index": 15,
      "score": 1.0,
      "data": {
        "timestamp": "2025-09-28",
        "cost_usd": 45.2
      },
      "severity": "high"
    },
    ...
  ]
}
```

## 📊 ダッシュボード機能

### Page 6: ML Predictions & Forecasts

#### Tab 1: 失敗予測 (Failure Prediction)

- **入力**: 予測日数（7/14/30日）
- **表示**:
  - 折れ線グラフ（予測値 + 95%信頼区間）
  - 総失敗予測数
  - 日平均失敗数
  - モデル評価メトリクス（MAE, RMSE, MAPE, R²）

#### Tab 2: コスト予測 (Cost Prediction)

- **入力**: 予測日数（7/14/30日）
- **表示**:
  - 折れ線グラフ（予測値 + 95%信頼区間）
  - 総コスト予測（USD）
  - 日平均コスト（USD）
  - 信頼区間範囲

#### Tab 3: リスク予測 (Risk Prediction)

- **入力**:
  - ファイル数（1-100）
  - ディレクトリ数（1-20）
  - 二度手間フラグ
- **表示**:
  - リスクレベル分布（棒グラフ）
  - 個別タスクリスク評価
  - リスク確率分布
  - モデル精度（Accuracy, Precision, Recall, F1）

#### Tab 4: 異常検知 (Anomaly Detection)

- **入力**:
  - 検知手法（IQR/Z-score/Isolation Forest）
  - 対象日数（7/14/30日）
- **表示**:
  - 異常スコア時系列グラフ
  - 異常検知件数
  - 異常率
  - Top 5 異常アラート

## ⚡ 性能と制約

### データ量による制約

| 予測器 | 最小データ量 | 推奨データ量 | フォールバック |
|--------|------------|------------|--------------|
| FailurePredictor | 7日 | 30日以上 | ダミーデータ生成（n=30） |
| CostPredictor | 7日 | 30日以上 | ダミーデータ生成（n=30） |
| RiskPredictor | 10件 | 50件以上 | ダミーデータ生成（n=50） |
| AnomalyDetector | 14件 | 30件以上 | N/A（学習データ必須） |

### 信頼区間計算

**手法**: Z-score法（95%信頼区間）

```python
z_score = 1.96  # 95% CI
margin = z_score * std
lower_bound = predictions - margin
upper_bound = predictions + margin
```

### モデル永続化

```python
# モデル保存
predictor.save_model(Path("models/failure_predictor.pkl"))

# モデル読み込み
predictor.load_model(Path("models/failure_predictor.pkl"))
```

## 🔬 評価メトリクス

### 回帰モデル（FailurePredictor, CostPredictor）

- **MAE (Mean Absolute Error)**: 平均絶対誤差
- **RMSE (Root Mean Squared Error)**: 二乗平均平方根誤差
- **MAPE (Mean Absolute Percentage Error)**: 平均絶対パーセント誤差
- **R² (R-squared)**: 決定係数

### 分類モデル（RiskPredictor）

- **Accuracy**: 正解率
- **Precision**: 適合率
- **Recall**: 再現率
- **F1-score**: F1スコア（Precision と Recall の調和平均）

### 異常検知（AnomalyDetector）

- **Anomaly Count**: 異常検知件数
- **Anomaly Rate**: 異常率（検知数 / 総データ数）
- **Top-N Anomalies**: スコア上位N件の異常

## 🚀 使用例

### Python API使用例

```python
from src.unified_analytics.ml import (
    FailurePredictor,
    CostPredictor,
    RiskPredictor,
    AnomalyDetector
)

# 失敗パターン予測
predictor = FailurePredictor(project_root=".")
metrics = predictor.train()
result = predictor.predict(steps=14)
print(f"14日間の予測失敗数: {sum(result.predictions):.1f}")

# コスト予測
cost_predictor = CostPredictor(project_root=".")
cost_predictor.train()
total_cost = cost_predictor.predict_total_cost(steps=30)
print(f"30日間の予測コスト: ${total_cost['total_predicted_cost_usd']:.2f}")

# リスク予測
risk_predictor = RiskPredictor(project_root=".")
risk_predictor.train()
task_risk = risk_predictor.predict_task_risk(
    file_count=10,
    dir_count=3,
    is_duplicate=False
)
print(f"タスクリスク: {task_risk['risk_level']}")

# 異常検知
detector = AnomalyDetector(project_root=".", method="iqr")
detector.train(data)
anomalies = detector.detect_anomalies(data)
print(f"異常検知数: {sum(anomalies > 0.5)}")
```

### REST API使用例

```bash
# 失敗予測（7日間）
curl "http://localhost:8500/api/v1/predictions/failures?steps=7"

# コスト予測（14日間）
curl "http://localhost:8500/api/v1/predictions/costs?steps=14"

# 個別タスクリスク評価
curl "http://localhost:8500/api/v1/predictions/risks?file_count=8&dir_count=3"

# 異常検知（IQR法）
curl "http://localhost:8500/api/v1/predictions/anomalies?method=iqr&top_n=5"
```

### Streamlitダッシュボード使用

```bash
# ダッシュボード起動
python -m streamlit run src/unified_analytics/dashboard.py

# ブラウザで http://localhost:8501 にアクセス
# 左サイドバーから "ML Predictions" を選択
```

## 📈 今後の拡張計画

### Phase 7.2 候補機能

1. **高度な時系列モデル**
   - ARIMA (AutoRegressive Integrated Moving Average)
   - SARIMA (Seasonal ARIMA)
   - Prophet (Facebook時系列予測)

2. **ディープラーニング予測**
   - LSTM (Long Short-Term Memory)
   - GRU (Gated Recurrent Unit)
   - Transformer-based models

3. **アンサンブル学習**
   - モデル投票（Voting）
   - スタッキング（Stacking）
   - ブースティング（XGBoost, LightGBM）

4. **自動ハイパーパラメータ最適化**
   - Grid Search
   - Random Search
   - Bayesian Optimization (Optuna)

5. **リアルタイム予測**
   - ストリーミングデータ対応
   - オンライン学習
   - モデル自動再学習

6. **予測精度監視**
   - ドリフト検出
   - パフォーマンス劣化アラート
   - 自動リトレーニング

## ✅ Phase 7.1 達成目標

| 目標 | ステータス | 備考 |
|------|-----------|------|
| BasePredictor基盤実装 | ✅ 完了 | 245行、抽象基底クラス |
| 失敗パターン予測モデル | ✅ 完了 | SMA/ETS、290行 |
| コスト予測モデル | ✅ 完了 | Linear/ETS、292行 |
| リスク予測モデル | ✅ 完了 | RF/Logistic、285行 |
| 異常検知システム | ✅ 完了 | IQR/Z-score/IF、265行 |
| ダッシュボードページ | ✅ 完了 | 4タブ構成、380行追加 |
| RESTful API | ✅ 完了 | 4エンドポイント、277行追加 |
| 完了レポート | ✅ 完了 | 本ドキュメント |

## 📊 統計情報

- **総追加行数**: 2,034行
- **新規ファイル**: 6ファイル
- **修正ファイル**: 2ファイル
- **実装時間**: 約4時間（プランニング含む）
- **テストカバレッジ**: N/A（Phase 7.2でテスト実装予定）

## 🎓 技術的学び

1. **抽象基底クラス設計**: ABC (Abstract Base Class) による予測器統一インターフェース
2. **自動モデル選択**: データ量に応じた最適モデルの動的選択
3. **信頼区間計算**: Z-score法による95%信頼区間の実装
4. **FastAPI統合**: Pydanticモデルによる型安全なAPI設計
5. **Streamlit可視化**: Plotlyによるインタラクティブグラフ生成

## 🔗 関連ドキュメント

- [Unified Analytics Platform統合レポート](./UNIFIED_ANALYTICS_INTEGRATION_REPORT.md)
- [RCA-Kaizen実装ガイド](../docs/RCA_KAIZEN_DEPLOYMENT.md)
- [KAIROS Phase 4統合レポート](./KAIROS_PHASE4_INTEGRATION_REPORT.md)
- [OpenAI Cost統合レポート](./OPENAI_COST_INTEGRATION_REPORT.md)

## 📝 備考

Phase 7.1のML予測機能により、Unified Analytics Platformは過去データの可視化だけでなく、将来予測までカバーする包括的な分析プラットフォームへと進化しました。

次のPhase 7.2では、より高度な予測モデル（ARIMA、LSTM等）とテスト整備を実施予定です。

---

**作成日**: 2025年10月11日
**最終更新**: 2025年10月11日
**バージョン**: 1.0.0
**ステータス**: Phase 7.1 完了
