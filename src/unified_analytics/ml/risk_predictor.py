#!/usr/bin/env python3
"""
Risk Predictor

KAIROSデータからタスクリスクを予測する機械学習モデル
"""

import json
from datetime import datetime
from pathlib import Path

import numpy as np
import pandas as pd

from .predictor import BasePredictor, PredictionResult


class RiskPredictor(BasePredictor):
    """
    リスク予測モデル

    タスクの複雑度やメタデータからリスクレベルを予測

    使用モデル:
        - Random Forest Classifier（分類）
        - Logistic Regression（分類）
    """

    def __init__(
        self, project_root: str = ".", model_type: str = "random_forest", **kwargs
    ) -> None:
        """
        初期化

        Args:
            project_root: プロジェクトルート
            model_type: モデルタイプ（'random_forest', 'logistic'）
            **kwargs: その他のパラメータ
        """
        super().__init__(model_name="risk_predictor")
        self.project_root = Path(project_root)
        self.model_type = model_type

        # KAIROSデータパス
        self.kairos_dir = self.project_root / ".kairos"

        # リスクレベルマッピング
        self.risk_levels = ["SAFE", "LOW", "MEDIUM", "HIGH", "CRITICAL"]

    def load_kairos_data(self) -> pd.DataFrame:
        """
        KAIROSセッションデータ読み込み

        Returns:
            pd.DataFrame: タスクデータ
        """
        tasks = []

        if not self.kairos_dir.exists():
            # データがない場合はダミーデータ生成
            return self._generate_dummy_data()

        # セッションファイル読み込み
        for session_file in self.kairos_dir.glob("session_*.json"):
            try:
                with open(session_file) as f:
                    session_data = json.load(f)

                task_description = session_data.get("task_description", "")
                file_count = session_data.get("file_count", 0)
                dir_count = session_data.get("dir_count", 0)

                # Phase 4リスク評価
                phase4 = session_data.get("phase4", {})
                risk_assessment = phase4.get("risk_assessment", {})
                risk_level = risk_assessment.get("risk_level", "SAFE")

                # Phase 3二度手間検出
                phase3 = session_data.get("phase3", {})
                duplicate_detection = phase3.get("duplicate_detection", {})
                is_duplicate = duplicate_detection.get("is_duplicate", False)

                tasks.append(
                    {
                        "task_description": task_description,
                        "file_count": file_count,
                        "dir_count": dir_count,
                        "risk_level": risk_level,
                        "is_duplicate": int(is_duplicate),
                    }
                )

            except Exception:
                continue

        if not tasks:
            return self._generate_dummy_data()

        return pd.DataFrame(tasks)

    def _generate_dummy_data(self, n_samples: int = 50) -> pd.DataFrame:
        """
        ダミーデータ生成

        Args:
            n_samples: サンプル数

        Returns:
            pd.DataFrame: ダミータスクデータ
        """
        np.random.seed(42)

        tasks = []
        for _ in range(n_samples):
            file_count = np.random.randint(1, 20)
            dir_count = np.random.randint(1, 5)

            # リスクレベルをファイル数・ディレクトリ数から決定
            if file_count <= 3 and dir_count <= 1:
                risk_level = "SAFE"
            elif file_count <= 5 and dir_count <= 2:
                risk_level = "LOW"
            elif file_count <= 10 and dir_count <= 3:
                risk_level = "MEDIUM"
            elif file_count <= 15:
                risk_level = "HIGH"
            else:
                risk_level = "CRITICAL"

            tasks.append(
                {
                    "task_description": f"Task {_}",
                    "file_count": file_count,
                    "dir_count": dir_count,
                    "risk_level": risk_level,
                    "is_duplicate": np.random.randint(0, 2),
                }
            )

        return pd.DataFrame(tasks)

    def prepare_data(self, data: pd.DataFrame) -> tuple[np.ndarray, np.ndarray | None]:
        """
        データ前処理

        Args:
            data: 入力データ

        Returns:
            Tuple[X, y]: 特徴量とターゲット
        """
        # 特徴量: file_count, dir_count, is_duplicate
        X = data[["file_count", "dir_count", "is_duplicate"]].values

        # ターゲット: risk_level（カテゴリカルを数値に変換）
        y = data["risk_level"].map({level: i for i, level in enumerate(self.risk_levels)}).values

        return X, y

    def train(self, data: pd.DataFrame | None = None) -> dict[str, float]:
        """
        モデル学習

        Args:
            data: 学習データ（Noneの場合は自動読み込み）

        Returns:
            Dict[str, float]: 評価メトリクス
        """
        if data is None:
            data = self.load_kairos_data()

        self.training_data = data
        X, y = self.prepare_data(data)

        # モデル学習
        if self.model_type == "random_forest":
            from sklearn.ensemble import RandomForestClassifier

            self.model = RandomForestClassifier(n_estimators=100, random_state=42)
            self.model.fit(X, y)

        elif self.model_type == "logistic":
            from sklearn.linear_model import LogisticRegression

            self.model = LogisticRegression(max_iter=1000, random_state=42)
            self.model.fit(X, y)

        self.is_trained = True
        self.training_date = datetime.now()

        # 評価メトリクス計算
        from sklearn.metrics import accuracy_score, precision_recall_fscore_support

        train_pred = self.model.predict(X)
        accuracy = accuracy_score(y, train_pred)
        precision, recall, f1, _ = precision_recall_fscore_support(
            y, train_pred, average="weighted"
        )

        metrics = {
            "accuracy": accuracy,
            "precision": precision,
            "recall": recall,
            "f1": f1,
        }

        return metrics

    def predict(self, steps: int = 7, start_date: datetime | None = None) -> PredictionResult:
        """
        リスク分布予測（将来のリスクレベル分布を予測）

        Args:
            steps: 予測日数
            start_date: 予測開始日

        Returns:
            PredictionResult: 予測結果（リスクレベル分布の割合）
        """
        if not self.is_trained:
            raise ValueError("Model is not trained. Call train() first.")

        if start_date is None:
            start_date = datetime.now()

        # 過去のリスク分布から将来の分布を予測（簡易版）
        risk_dist = self.training_data["risk_level"].value_counts(normalize=True)

        # 各リスクレベルの割合を予測値として返す
        predictions = [risk_dist.get(level, 0.0) * 100 for level in self.risk_levels]

        future_dates = self.generate_future_dates(start_date, len(self.risk_levels), freq="D")

        return PredictionResult(
            predictions=predictions,
            timestamps=future_dates[: len(self.risk_levels)],
            model_name=f"risk_{self.model_type}",
            metadata={
                "training_samples": len(self.training_data),
                "risk_levels": self.risk_levels,
                "unit": "percentage",
            },
        )

    def predict_task_risk(
        self, file_count: int, dir_count: int, is_duplicate: bool = False
    ) -> dict[str, any]:
        """
        個別タスクのリスク予測

        Args:
            file_count: ファイル数
            dir_count: ディレクトリ数
            is_duplicate: 二度手間フラグ

        Returns:
            Dict: 予測結果
        """
        if not self.is_trained:
            raise ValueError("Model is not trained. Call train() first.")

        X = np.array([[file_count, dir_count, int(is_duplicate)]])
        risk_index = self.model.predict(X)[0]
        risk_level = self.risk_levels[risk_index]

        # 確率分布（確率があれば）
        if hasattr(self.model, "predict_proba"):
            probabilities = self.model.predict_proba(X)[0]
            prob_dist = {self.risk_levels[i]: float(prob) for i, prob in enumerate(probabilities)}
        else:
            prob_dist = {}

        return {
            "risk_level": risk_level,
            "risk_index": int(risk_index),
            "probabilities": prob_dist,
            "features": {
                "file_count": file_count,
                "dir_count": dir_count,
                "is_duplicate": is_duplicate,
            },
        }
