#!/usr/bin/env python3
"""
協議システムの機械学習モデル訓練と最適化

このモジュールは過去の協議データから学習し、
複雑度分析と協議必要性の予測精度を向上させます。
"""

import json
import logging
import pickle
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Any

import numpy as np
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import (
    accuracy_score,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
    roc_auc_score,
)

# 機械学習ライブラリ
from sklearn.model_selection import cross_val_score, train_test_split
from sklearn.neural_network import MLPClassifier
from sklearn.preprocessing import LabelEncoder, StandardScaler

# 深層学習（オプション）
try:
    from tensorflow import keras
    from tensorflow.keras import callbacks, layers, models

    TENSORFLOW_AVAILABLE = True
except ImportError:
    TENSORFLOW_AVAILABLE = False

# 自然言語処理
import nltk

# プロジェクトインポート
from claude_code_auto_consultation import ComplexityLevel, TaskComplexityMetrics
from nltk.corpus import stopwords
from nltk.stem import WordNetLemmatizer
from nltk.tokenize import word_tokenize

# NLTKデータダウンロード（初回のみ）
try:
    nltk.data.find("tokenizers/punkt")
except LookupError:
    nltk.download("punkt")
    nltk.download("stopwords")
    nltk.download("wordnet")

# ロギング設定
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ===========================================
# データ構造
# ===========================================


@dataclass
class TrainingDataPoint:
    """訓練データポイント"""

    task_description: str
    complexity_metrics: TaskComplexityMetrics
    actual_complexity: ComplexityLevel
    consultation_used: bool
    consultation_helpful: bool
    execution_time: float
    user_satisfaction: float  # 0.0-1.0
    timestamp: datetime
    context: dict[str, Any]


@dataclass
class ModelPerformance:
    """モデルパフォーマンス指標"""

    accuracy: float
    precision: float
    recall: float
    f1_score: float
    roc_auc: float
    confusion_matrix: np.ndarray
    feature_importance: dict[str, float]
    cross_val_scores: list[float]


# ===========================================
# 特徴量エンジニアリング
# ===========================================


class FeatureExtractor:
    """特徴量抽出器"""

    def __init__(self) -> None:
        self.vectorizer = TfidfVectorizer(
            max_features=500, ngram_range=(1, 3), stop_words="english", min_df=2, max_df=0.9
        )
        self.scaler = StandardScaler()
        self.lemmatizer = WordNetLemmatizer()
        self.stop_words = set(stopwords.words("english"))

    def extract_text_features(self, texts: list[str]) -> np.ndarray:
        """テキスト特徴量抽出"""
        # テキスト前処理
        processed_texts = [self._preprocess_text(text) for text in texts]

        # TF-IDF特徴量
        tfidf_features = self.vectorizer.fit_transform(processed_texts).toarray()

        return tfidf_features

    def extract_complexity_features(self, metrics_list: list[TaskComplexityMetrics]) -> np.ndarray:
        """複雑度メトリクス特徴量抽出"""
        features = []

        for metrics in metrics_list:
            feature_vector = [
                metrics.lines_of_code,
                metrics.cyclomatic_complexity,
                metrics.files_count,
                metrics.dependencies_count,
                metrics.error_keywords,
                metrics.uncertainty_indicators,
                metrics.risk_level,
                metrics.coupling_score,
                metrics.cognitive_complexity,
                metrics.halstead_difficulty,
                metrics.maintainability_index,
            ]
            features.append(feature_vector)

        return np.array(features)

    def extract_context_features(self, contexts: list[dict[str, Any]]) -> np.ndarray:
        """コンテキスト特徴量抽出"""
        features = []

        for context in contexts:
            feature_vector = [
                context.get("files_count", 0),
                context.get("lines_of_code", 0),
                context.get("commit_count", 0),
                context.get("author_count", 0),
                context.get("days_since_last_commit", 0),
                1 if context.get("is_production", False) else 0,
                1 if context.get("has_tests", False) else 0,
                context.get("test_coverage", 0),
            ]
            features.append(feature_vector)

        return np.array(features)

    def combine_features(
        self,
        text_features: np.ndarray,
        complexity_features: np.ndarray,
        context_features: np.ndarray,
    ) -> np.ndarray:
        """全特徴量を結合"""
        # 特徴量を水平結合
        combined = np.hstack(
            [
                text_features,
                self.scaler.fit_transform(complexity_features),
                self.scaler.fit_transform(context_features),
            ]
        )

        return combined

    def _preprocess_text(self, text: str) -> str:
        """テキスト前処理"""
        # トークン化
        tokens = word_tokenize(text.lower())

        # ストップワード除去と正規化
        tokens = [
            self.lemmatizer.lemmatize(token)
            for token in tokens
            if token.isalnum() and token not in self.stop_words
        ]

        return " ".join(tokens)


# ===========================================
# モデル訓練
# ===========================================


class ConsultationMLModel:
    """協議システム機械学習モデル"""

    def __init__(self, model_type: str = "ensemble") -> None:
        """
        Args:
            model_type: "random_forest", "gradient_boost", "neural_network", "ensemble"
        """
        self.model_type = model_type
        self.feature_extractor = FeatureExtractor()
        self.label_encoder = LabelEncoder()

        # モデル初期化
        self.models = self._initialize_models()
        self.best_model = None
        self.performance_metrics = {}

    def _initialize_models(self) -> dict[str, Any]:
        """モデル初期化"""
        models = {
            "random_forest": RandomForestClassifier(
                n_estimators=100,
                max_depth=None,
                min_samples_split=2,
                min_samples_leaf=1,
                random_state=42,
                n_jobs=-1,
            ),
            "gradient_boost": GradientBoostingClassifier(
                n_estimators=100, learning_rate=0.1, max_depth=5, random_state=42
            ),
            "neural_network": MLPClassifier(
                hidden_layer_sizes=(100, 50, 25),
                activation="relu",
                solver="adam",
                alpha=0.001,
                max_iter=1000,
                random_state=42,
            ),
        }

        if TENSORFLOW_AVAILABLE and self.model_type == "deep_learning":
            models["deep_learning"] = self._create_deep_model()

        return models

    def _create_deep_model(self) -> keras.Model:
        """深層学習モデル作成"""
        model = models.Sequential(
            [
                layers.Dense(256, activation="relu"),
                layers.Dropout(0.3),
                layers.Dense(128, activation="relu"),
                layers.Dropout(0.3),
                layers.Dense(64, activation="relu"),
                layers.Dropout(0.2),
                layers.Dense(32, activation="relu"),
                layers.Dense(5, activation="softmax"),  # 5つの複雑度レベル
            ]
        )

        model.compile(
            optimizer="adam", loss="sparse_categorical_crossentropy", metrics=["accuracy"]
        )

        return model

    def train(self, training_data: list[TrainingDataPoint]) -> ModelPerformance:
        """モデル訓練"""
        logger.info(f"Training {self.model_type} model with {len(training_data)} samples")

        # 特徴量抽出
        X, y = self._prepare_training_data(training_data)

        # 訓練/テストデータ分割
        X_train, X_test, y_train, y_test = train_test_split(
            X, y, test_size=0.2, random_state=42, stratify=y
        )

        # モデル選択と訓練
        if self.model_type == "ensemble":
            self.best_model = self._train_ensemble(X_train, y_train, X_test, y_test)
        else:
            model = self.models[self.model_type]

            if self.model_type == "deep_learning" and TENSORFLOW_AVAILABLE:
                # 深層学習モデルの訓練
                self._train_deep_model(model, X_train, y_train, X_test, y_test)
            else:
                # scikit-learnモデルの訓練
                model.fit(X_train, y_train)

            self.best_model = model

        # パフォーマンス評価
        performance = self._evaluate_model(self.best_model, X_test, y_test, X_train, y_train)
        self.performance_metrics = performance

        return performance

    def _prepare_training_data(
        self, training_data: list[TrainingDataPoint]
    ) -> tuple[np.ndarray, np.ndarray]:
        """訓練データ準備"""
        # 特徴量抽出
        texts = [dp.task_description for dp in training_data]
        metrics = [dp.complexity_metrics for dp in training_data]
        contexts = [dp.context for dp in training_data]

        text_features = self.feature_extractor.extract_text_features(texts)
        complexity_features = self.feature_extractor.extract_complexity_features(metrics)
        context_features = self.feature_extractor.extract_context_features(contexts)

        X = self.feature_extractor.combine_features(
            text_features, complexity_features, context_features
        )

        # ラベル抽出
        labels = [dp.actual_complexity.value for dp in training_data]
        y = self.label_encoder.fit_transform(labels)

        return X, y

    def _train_ensemble(self, X_train, y_train, X_test, y_test) -> Any:
        """アンサンブルモデル訓練"""
        # 各モデルを訓練
        trained_models = {}

        for name, model in self.models.items():
            if name != "deep_learning":  # 深層学習以外
                logger.info(f"Training {name}...")
                model.fit(X_train, y_train)
                score = model.score(X_test, y_test)
                trained_models[name] = (model, score)
                logger.info(f"{name} accuracy: {score:.3f}")

        # 最良モデルを選択
        best_name = max(trained_models, key=lambda k: trained_models[k][1])
        logger.info(f"Best model: {best_name}")

        return trained_models[best_name][0]

    def _train_deep_model(self, model, X_train, y_train, X_test, y_test):
        """深層学習モデル訓練"""
        # コールバック設定
        early_stopping = callbacks.EarlyStopping(
            monitor="val_loss", patience=10, restore_best_weights=True
        )

        reduce_lr = callbacks.ReduceLROnPlateau(
            monitor="val_loss", factor=0.5, patience=5, min_lr=0.00001
        )

        # 訓練
        model.fit(
            X_train,
            y_train,
            validation_data=(X_test, y_test),
            epochs=100,
            batch_size=32,
            callbacks=[early_stopping, reduce_lr],
            verbose=1,
        )

        return model

    def _evaluate_model(self, model, X_test, y_test, X_train, y_train) -> ModelPerformance:
        """モデル評価"""
        # 予測
        y_pred = model.predict(X_test)

        # 基本メトリクス
        accuracy = accuracy_score(y_test, y_pred)
        precision = precision_score(y_test, y_pred, average="weighted")
        recall = recall_score(y_test, y_pred, average="weighted")
        f1 = f1_score(y_test, y_pred, average="weighted")

        # ROC-AUC（多クラス分類）
        if hasattr(model, "predict_proba"):
            y_proba = model.predict_proba(X_test)
            roc_auc = roc_auc_score(y_test, y_proba, multi_class="ovr", average="weighted")
        else:
            roc_auc = 0.0

        # 混同行列
        cm = confusion_matrix(y_test, y_pred)

        # 特徴量重要度（RandomForestの場合）
        feature_importance = {}
        if hasattr(model, "feature_importances_"):
            feature_importance = dict(enumerate(model.feature_importances_))

        # クロスバリデーション
        cv_scores = cross_val_score(model, X_train, y_train, cv=5)

        return ModelPerformance(
            accuracy=accuracy,
            precision=precision,
            recall=recall,
            f1_score=f1,
            roc_auc=roc_auc,
            confusion_matrix=cm,
            feature_importance=feature_importance,
            cross_val_scores=cv_scores.tolist(),
        )

    def predict(
        self, task_description: str, metrics: TaskComplexityMetrics, context: dict[str, Any]
    ) -> tuple[ComplexityLevel, float]:
        """複雑度予測"""
        if not self.best_model:
            raise ValueError("Model not trained yet")

        # 特徴量抽出
        text_features = self.feature_extractor.extract_text_features([task_description])
        complexity_features = self.feature_extractor.extract_complexity_features([metrics])
        context_features = self.feature_extractor.extract_context_features([context])

        X = self.feature_extractor.combine_features(
            text_features, complexity_features, context_features
        )

        # 予測
        prediction = self.best_model.predict(X)[0]
        confidence = 1.0

        if hasattr(self.best_model, "predict_proba"):
            probabilities = self.best_model.predict_proba(X)[0]
            confidence = max(probabilities)

        # ComplexityLevelに変換
        complexity_level = ComplexityLevel(self.label_encoder.inverse_transform([prediction])[0])

        return complexity_level, confidence

    def save_model(self, path: Path) -> None:
        """モデル保存"""
        model_data = {
            "model": self.best_model,
            "feature_extractor": self.feature_extractor,
            "label_encoder": self.label_encoder,
            "performance_metrics": self.performance_metrics,
            "model_type": self.model_type,
        }

        with path.open("wb") as f:
            pickle.dump(model_data, f)

        logger.info(f"Model saved to {path}")

    def load_model(self, path: Path) -> None:
        """モデル読み込み"""
        with path.open("rb") as f:
            # SECURITY WARNING: pickle.load can execute arbitrary code.
            # Only load pickle files from trusted sources that were created by this application.
            # This ML model file is locally generated and controlled by this training system.
            model_data = pickle.load(f)  # noqa: S301

        self.best_model = model_data["model"]
        self.feature_extractor = model_data["feature_extractor"]
        self.label_encoder = model_data["label_encoder"]
        self.performance_metrics = model_data["performance_metrics"]
        self.model_type = model_data["model_type"]

        logger.info(f"Model loaded from {path}")


# ===========================================
# 継続的学習
# ===========================================


class ContinuousLearning:
    """継続的学習システム"""

    def __init__(
        self, model: ConsultationMLModel, data_dir: Path = Path("consultation_data")
    ) -> None:
        self.model = model
        self.data_dir = data_dir
        self.data_dir.mkdir(exist_ok=True)
        self.training_history = []

    def add_feedback(
        self,
        task: str,
        predicted: ComplexityLevel,
        actual: ComplexityLevel,
        metrics: TaskComplexityMetrics,
        context: dict[str, Any],
        consultation_helpful: bool,
        user_satisfaction: float,
    ) -> None:
        """フィードバックを追加"""
        data_point = TrainingDataPoint(
            task_description=task,
            complexity_metrics=metrics,
            actual_complexity=actual,
            consultation_used=predicted.value >= ComplexityLevel.MODERATE.value,
            consultation_helpful=consultation_helpful,
            execution_time=0.0,
            user_satisfaction=user_satisfaction,
            timestamp=datetime.now(),
            context=context,
        )

        # データを保存
        self._save_data_point(data_point)

        # 定期的に再訓練
        if len(self.training_history) % 100 == 0:
            self.retrain()

    def retrain(self) -> None:
        """モデル再訓練"""
        # 最新データを読み込み
        training_data = self._load_training_data()

        if len(training_data) < 100:
            logger.warning("Not enough data for retraining")
            return

        # 再訓練
        performance = self.model.train(training_data)

        logger.info(f"Model retrained. New accuracy: {performance.accuracy:.3f}")

        # モデル保存
        model_path = self.data_dir / f"model_{datetime.now().strftime('%Y%m%d_%H%M%S')}.pkl"
        self.model.save_model(model_path)

    def _save_data_point(self, data_point: TrainingDataPoint) -> None:
        """データポイント保存"""
        file_path = self.data_dir / f"feedback_{datetime.now().strftime('%Y%m%d')}.jsonl"

        with file_path.open("a") as f:
            json.dump(asdict(data_point), f, default=str)
            f.write("\n")

        self.training_history.append(data_point)

    def _load_training_data(self) -> list[TrainingDataPoint]:
        """訓練データ読み込み"""
        training_data = []

        for file_path in self.data_dir.glob("feedback_*.jsonl"):
            with file_path.open() as f:
                for line in f:
                    data = json.loads(line)
                    # 複雑な変換処理...
                    training_data.append(TrainingDataPoint(**data))

        return training_data


# ===========================================
# メイン実行
# ===========================================


def train_and_evaluate() -> None:
    """訓練と評価のデモ"""
    # サンプルデータ生成（実際は過去の協議データを使用）
    training_data = []

    for i in range(500):
        metrics = TaskComplexityMetrics(
            lines_of_code=np.random.randint(10, 1000),
            cyclomatic_complexity=np.random.randint(1, 20),
            risk_level=np.random.random(),
        )

        data_point = TrainingDataPoint(
            task_description=f"Task {i}: Implement feature with complexity",
            complexity_metrics=metrics,
            actual_complexity=ComplexityLevel(np.random.randint(1, 6)),
            consultation_used=np.random.choice([True, False]),
            consultation_helpful=np.random.choice([True, False]),
            execution_time=np.random.uniform(0.5, 10),
            user_satisfaction=np.random.uniform(0.5, 1.0),
            timestamp=datetime.now(),
            context={"files_count": np.random.randint(1, 20)},
        )

        training_data.append(data_point)

    # モデル訓練
    model = ConsultationMLModel(model_type="ensemble")
    performance = model.train(training_data)

    print("Model Performance:")
    print(f"  Accuracy: {performance.accuracy:.3f}")
    print(f"  Precision: {performance.precision:.3f}")
    print(f"  Recall: {performance.recall:.3f}")
    print(f"  F1-Score: {performance.f1_score:.3f}")
    print(f"  ROC-AUC: {performance.roc_auc:.3f}")

    # モデル保存
    model.save_model(Path("consultation_model.pkl"))


if __name__ == "__main__":
    train_and_evaluate()
