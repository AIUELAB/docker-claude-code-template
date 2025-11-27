#!/usr/bin/env python3
"""
PDCA機械学習予測システム
過去の違反パターンから将来の違反を予測
"""

import logging
import pickle
from dataclasses import dataclass
from datetime import datetime
from pathlib import Path

import numpy as np
from sklearn.ensemble import GradientBoostingClassifier, RandomForestClassifier
from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics import classification_report
from sklearn.model_selection import train_test_split

# ログ設定
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


@dataclass
class CodeFeatures:
    """コード特徴量"""

    file_path: str
    line_count: int = 0
    complexity_score: float = 0.0
    import_count: int = 0
    function_count: int = 0
    class_count: int = 0
    comment_ratio: float = 0.0
    has_try_except: bool = False
    has_calibrated_score: bool = False
    has_api_call: bool = False
    has_dummy_return: bool = False
    nested_depth: int = 0
    long_lines: int = 0  # 80文字超の行数

    def to_vector(self) -> np.ndarray:
        """特徴ベクトルに変換"""
        return np.array(
            [
                self.line_count,
                self.complexity_score,
                self.import_count,
                self.function_count,
                self.class_count,
                self.comment_ratio,
                int(self.has_try_except),
                int(self.has_calibrated_score),
                int(self.has_api_call),
                int(self.has_dummy_return),
                self.nested_depth,
                self.long_lines,
            ]
        )


@dataclass
class ViolationPrediction:
    """違反予測結果"""

    file_path: str
    violation_probability: float
    predicted_violations: list[str]
    risk_level: str  # LOW, MEDIUM, HIGH, CRITICAL
    confidence: float
    feature_importance: dict[str, float]


class PDCAMLPredictor:
    """
    PDCA違反予測システム

    機械学習を使用してコードの違反リスクを予測
    """

    def __init__(self, model_path: str | None = None) -> None:
        """初期化"""
        self.model_path = Path(model_path) if model_path else Path("pdca_ml_model.pkl")
        self.vectorizer = TfidfVectorizer(max_features=100)
        self.violation_classifier = RandomForestClassifier(
            n_estimators=100, max_depth=10, random_state=42
        )
        self.risk_classifier = GradientBoostingClassifier(
            n_estimators=50, learning_rate=0.1, random_state=42
        )

        # 訓練データ
        self.training_data: list[tuple[CodeFeatures, list[str]]] = []

        # 特徴量の重要度
        self.feature_names = [
            "line_count",
            "complexity_score",
            "import_count",
            "function_count",
            "class_count",
            "comment_ratio",
            "has_try_except",
            "has_calibrated_score",
            "has_api_call",
            "has_dummy_return",
            "nested_depth",
            "long_lines",
        ]

        # モデル読み込み
        if self.model_path.exists():
            self.load_model()
            logger.info("✅ 既存モデル読み込み完了")
        else:
            logger.info("📊 新規モデル作成")

    def extract_features(self, file_path: str) -> CodeFeatures:
        """
        コードから特徴量を抽出

        Args:
            file_path: 分析対象ファイル

        Returns:
            コード特徴量
        """
        features = CodeFeatures(file_path=file_path)

        try:
            with open(file_path, encoding="utf-8") as f:
                lines = f.readlines()

            features.line_count = len(lines)

            # コード分析
            nested_level = 0
            max_nested = 0
            comment_lines = 0

            for line in lines:
                stripped = line.strip()

                # コメント
                if stripped.startswith("#"):
                    comment_lines += 1
                    continue

                # インポート
                if stripped.startswith("import ") or stripped.startswith("from "):
                    features.import_count += 1

                # 関数定義
                if stripped.startswith("def "):
                    features.function_count += 1

                # クラス定義
                if stripped.startswith("class "):
                    features.class_count += 1

                # try-except
                if "try:" in stripped:
                    features.has_try_except = True

                # calibrated_score検出
                if "calibrated_score" in line:
                    features.has_calibrated_score = True

                # API呼び出し検出
                if any(
                    api in line for api in ["requests.", "urllib.", "http.", "api_call", "fetch"]
                ):
                    features.has_api_call = True

                # ダミーリターン検出
                if "return []" in stripped or "return {'results': 0" in line:
                    features.has_dummy_return = True

                # ネスト深度計算
                indent = len(line) - len(line.lstrip())
                if indent > 0:
                    nested_level = indent // 4
                    max_nested = max(max_nested, nested_level)

                # 長い行
                if len(line) > 80:
                    features.long_lines += 1

            features.nested_depth = max_nested
            features.comment_ratio = comment_lines / max(1, features.line_count)

            # 複雑度スコア計算（簡易版）
            features.complexity_score = (
                (
                    features.function_count * 2
                    + features.class_count * 3
                    + features.nested_depth * 1.5
                    + features.long_lines * 0.5
                )
                / max(1, features.line_count)
                * 100
            )

        except Exception as e:
            logger.error(f"特徴抽出エラー: {e}")

        return features

    def train(self, training_data: list[tuple[str, list[str]]]) -> None:
        """
        モデル訓練

        Args:
            training_data: [(file_path, violations), ...]のリスト
        """
        logger.info("🎓 モデル訓練開始...")

        # 特徴量とラベル準備
        X = []
        y_violations = []
        y_risk = []

        for file_path, violations in training_data:
            features = self.extract_features(file_path)
            X.append(features.to_vector())

            # 違反ラベル（マルチラベル）
            violation_vector = [0] * 10  # 最大10種類の違反タイプ
            for i, _v in enumerate(violations[:10]):
                violation_vector[i] = 1
            y_violations.append(violation_vector)

            # リスクレベル計算
            risk_level = self._calculate_risk_level(violations)
            y_risk.append(risk_level)

        X = np.array(X)
        y_violations = np.array(y_violations)
        y_risk = np.array(y_risk)

        # 訓練/テスト分割
        X_train, X_test, y_v_train, _y_v_test, y_r_train, _y_r_test = train_test_split(
            X, y_violations, y_risk, test_size=0.2, random_state=42
        )

        # 違反予測モデル訓練
        logger.info("違反予測モデル訓練中...")
        for i in range(y_violations.shape[1]):
            if np.sum(y_v_train[:, i]) > 0:  # 該当違反が存在する場合のみ
                clf = RandomForestClassifier(n_estimators=50, random_state=42)
                clf.fit(X_train, y_v_train[:, i])
                # モデル保存（簡易版）

        # リスクレベルモデル訓練
        logger.info("リスクレベルモデル訓練中...")
        self.risk_classifier.fit(X_train, y_r_train)

        # 評価
        risk_pred = self.risk_classifier.predict(X_test)
        logger.info("\nリスクレベル予測精度:")
        logger.info(
            classification_report(["LOW", "MEDIUM", "HIGH", "CRITICAL"][i] for i in risk_pred)
        )

        logger.info("✅ モデル訓練完了")

        # モデル保存
        self.save_model()

    def _calculate_risk_level(self, violations: list[str]) -> int:
        """リスクレベル計算（0:LOW, 1:MEDIUM, 2:HIGH, 3:CRITICAL）"""
        if not violations:
            return 0

        # CRITICALキーワード
        critical_keywords = ["calibrated_score", "dummy_data", "api_not_used"]
        if any(kw in str(violations) for kw in critical_keywords):
            return 3

        # 違反数による判定
        if len(violations) >= 5:
            return 3
        elif len(violations) >= 3:
            return 2
        elif len(violations) >= 1:
            return 1
        else:
            return 0

    def predict(self, file_path: str) -> ViolationPrediction:
        """
        ファイルの違反を予測

        Args:
            file_path: 予測対象ファイル

        Returns:
            違反予測結果
        """
        # 特徴抽出
        features = self.extract_features(file_path)
        X = features.to_vector().reshape(1, -1)

        # リスクレベル予測
        risk_proba = self.risk_classifier.predict_proba(X)[0]
        risk_level_idx = np.argmax(risk_proba)
        risk_levels = ["LOW", "MEDIUM", "HIGH", "CRITICAL"]
        risk_level = risk_levels[risk_level_idx]

        # 違反確率
        violation_probability = risk_proba[2] + risk_proba[3]  # HIGH + CRITICAL

        # 予測違反タイプ（簡易版）
        predicted_violations = []
        if features.has_calibrated_score:
            predicted_violations.append("calibrated_score使用")
        if features.has_dummy_return:
            predicted_violations.append("ダミーデータ返却")
        if not features.has_api_call:
            predicted_violations.append("API未使用の可能性")
        if features.complexity_score > 50:
            predicted_violations.append("複雑度が高い")

        # 特徴量重要度
        feature_importance = {}
        if hasattr(self.risk_classifier, "feature_importances_"):
            for name, importance in zip(
                self.feature_names, self.risk_classifier.feature_importances_, strict=False
            ):
                feature_importance[name] = float(importance)

        return ViolationPrediction(
            file_path=file_path,
            violation_probability=violation_probability,
            predicted_violations=predicted_violations,
            risk_level=risk_level,
            confidence=max(risk_proba),
            feature_importance=feature_importance,
        )

    def predict_directory(self, directory: str) -> list[ViolationPrediction]:
        """
        ディレクトリ全体の違反を予測

        Args:
            directory: 予測対象ディレクトリ

        Returns:
            違反予測結果リスト
        """
        predictions = []
        path = Path(directory)

        for py_file in path.rglob("*.py"):
            # 無視パス
            if any(ignore in str(py_file) for ignore in [".git", "__pycache__", "venv"]):
                continue

            try:
                prediction = self.predict(str(py_file))
                predictions.append(prediction)
            except Exception as e:
                logger.error(f"予測エラー ({py_file}): {e}")

        # リスクレベルでソート
        risk_order = {"CRITICAL": 0, "HIGH": 1, "MEDIUM": 2, "LOW": 3}
        predictions.sort(key=lambda p: risk_order.get(p.risk_level, 4))

        return predictions

    def generate_prediction_report(self, predictions: list[ViolationPrediction]) -> str:
        """
        予測レポート生成

        Args:
            predictions: 予測結果リスト

        Returns:
            レポート文字列
        """
        report = []
        report.append("=" * 60)
        report.append("🔮 PDCA Violation Prediction Report")
        report.append("=" * 60)
        report.append(f"生成日時: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        report.append(f"予測ファイル数: {len(predictions)}")
        report.append("")

        # リスクレベル別統計
        risk_stats = {"CRITICAL": 0, "HIGH": 0, "MEDIUM": 0, "LOW": 0}
        for pred in predictions:
            risk_stats[pred.risk_level] += 1

        report.append("## 📊 リスクレベル分布")
        for level, count in risk_stats.items():
            emoji = {"CRITICAL": "🔴", "HIGH": "🟡", "MEDIUM": "🟠", "LOW": "🟢"}.get(level, "⚪")
            report.append(f"{emoji} {level}: {count}ファイル")
        report.append("")

        # 高リスクファイル
        report.append("## 🚨 高リスクファイル (TOP 10)")
        high_risk = [p for p in predictions if p.risk_level in ["CRITICAL", "HIGH"]][:10]

        for pred in high_risk:
            report.append(f"\n### {Path(pred.file_path).name}")
            report.append(f"- リスクレベル: {pred.risk_level}")
            report.append(f"- 違反確率: {pred.violation_probability:.2%}")
            report.append(f"- 信頼度: {pred.confidence:.2%}")
            report.append("- 予測違反:")
            for violation in pred.predicted_violations:
                report.append(f"  • {violation}")

        # 全体統計
        avg_probability = np.mean([p.violation_probability for p in predictions])
        report.append("")
        report.append("## 📈 全体統計")
        report.append(f"- 平均違反確率: {avg_probability:.2%}")
        report.append(
            f"- 高リスクファイル率: {(risk_stats['CRITICAL'] + risk_stats['HIGH']) / len(predictions):.1%}"
        )

        # 推奨アクション
        report.append("")
        report.append("## 💡 推奨アクション")
        if risk_stats["CRITICAL"] > 0:
            report.append("🔴 CRITICALリスクファイルの即座の修正が必要")
        if risk_stats["HIGH"] > 5:
            report.append("🟡 HIGHリスクファイルのコードレビュー実施推奨")
        if avg_probability > 0.5:
            report.append("📝 コーディング規約の再教育を検討")

        report.append("")
        report.append("=" * 60)

        return "\n".join(report)

    def save_model(self) -> None:
        """モデル保存"""
        model_data = {
            "risk_classifier": self.risk_classifier,
            "feature_names": self.feature_names,
            "timestamp": datetime.now().isoformat(),
        }

        with open(self.model_path, "wb") as f:
            pickle.dump(model_data, f)

        logger.info(f"✅ モデル保存完了: {self.model_path}")

    def load_model(self) -> None:
        """モデル読み込み"""
        with open(self.model_path, "rb") as f:
            # SECURITY WARNING: pickle.load can execute arbitrary code.
            # Only load pickle files from trusted sources that were created by this application.
            # This PDCA ML model file is locally generated and controlled by this system.
            model_data = pickle.load(f)  # noqa: S301

        self.risk_classifier = model_data["risk_classifier"]
        self.feature_names = model_data["feature_names"]

        logger.info(f"✅ モデル読み込み完了 (保存日時: {model_data['timestamp']})")


def main() -> None:
    """メイン実行"""
    logger.info("=" * 60)
    logger.info("🤖 PDCA ML Predictor デモ")
    logger.info("=" * 60)

    # 予測器初期化
    predictor = PDCAMLPredictor()

    # サンプル訓練データ（実際は履歴から生成）

    # 訓練（実際のデータがあれば）
    # predictor.train(training_data)

    # 予測実行
    logger.info("\n📁 カレントディレクトリを分析中...")
    predictions = predictor.predict_directory(".")

    # レポート生成
    if predictions:
        report = predictor.generate_prediction_report(predictions)
        print("\n" + report)

        # レポートファイル保存
        report_file = f"pdca_ml_prediction_{datetime.now().strftime('%Y%m%d_%H%M%S')}.md"
        with open(report_file, "w", encoding="utf-8") as f:
            f.write(report)
        logger.info(f"\n📄 レポート保存: {report_file}")
    else:
        logger.info("予測対象ファイルが見つかりませんでした")


if __name__ == "__main__":
    main()
