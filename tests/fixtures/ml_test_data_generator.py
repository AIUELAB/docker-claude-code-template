#!/usr/bin/env python3
"""
ML Test Data Generator

ML予測モジュールのテスト用ダミーデータ生成器

使用例:
    generator = MLTestDataGenerator()
    failure_data = generator.generate_failure_data(days=30)
    cost_data = generator.generate_cost_data(days=30)
"""

import json
import sqlite3
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, List, Optional

import numpy as np
import pandas as pd


class MLTestDataGenerator:
    """ML予測テスト用データジェネレータ"""

    def __init__(self, seed: int = 42):
        """
        初期化

        Args:
            seed: 乱数シード（再現性確保）
        """
        np.random.seed(seed)
        self.seed = seed

    def generate_failure_data(
        self, days: int = 30, trend: str = "increasing", noise_level: float = 0.3
    ) -> pd.DataFrame:
        """
        失敗データ生成

        Args:
            days: 日数
            trend: トレンド（'increasing', 'decreasing', 'stable', 'cyclic'）
            noise_level: ノイズレベル（0-1）

        Returns:
            pd.DataFrame: 失敗データ（timestamp, count列）
        """
        dates = pd.date_range(end=datetime.now(), periods=days, freq="D")

        # トレンド生成
        if trend == "increasing":
            base = np.linspace(1, 5, days)
        elif trend == "decreasing":
            base = np.linspace(5, 1, days)
        elif trend == "cyclic":
            base = 3 + 2 * np.sin(np.linspace(0, 4 * np.pi, days))
        else:  # stable
            base = np.ones(days) * 3

        # ノイズ追加
        noise = np.random.normal(0, noise_level * np.mean(base), days)
        counts = np.maximum(base + noise, 0)  # 負の値を排除

        # ポアソン分布でカウント化（整数に）
        counts = np.random.poisson(counts)

        return pd.DataFrame({"timestamp": dates, "count": counts})

    def generate_cost_data(
        self,
        days: int = 30,
        base_cost: float = 15.0,
        trend_slope: float = 0.1,
        noise_level: float = 2.0,
    ) -> pd.DataFrame:
        """
        コストデータ生成

        Args:
            days: 日数
            base_cost: 基本コスト（USD）
            trend_slope: トレンド傾斜（日次増減率）
            noise_level: ノイズレベル（標準偏差）

        Returns:
            pd.DataFrame: コストデータ（timestamp, cost_usd列）
        """
        dates = pd.date_range(end=datetime.now(), periods=days, freq="D")

        # 線形トレンド + ノイズ
        trend = base_cost + trend_slope * np.arange(days)
        noise = np.random.normal(0, noise_level, days)
        costs = np.maximum(trend + noise, 0)  # 負の値を排除

        return pd.DataFrame({"timestamp": dates, "cost_usd": costs})

    def generate_kairos_data(
        self, sessions: int = 50, risk_distribution: dict[str, float] | None = None
    ) -> pd.DataFrame:
        """
        KAIROSセッションデータ生成

        Args:
            sessions: セッション数
            risk_distribution: リスクレベル分布（None=デフォルト）

        Returns:
            pd.DataFrame: KAIROSデータ
        """
        if risk_distribution is None:
            risk_distribution = {
                "SAFE": 0.30,
                "LOW": 0.35,
                "MEDIUM": 0.20,
                "HIGH": 0.10,
                "CRITICAL": 0.05,
            }

        risk_levels = list(risk_distribution.keys())
        risk_probs = list(risk_distribution.values())

        data = []
        for i in range(sessions):
            file_count = np.random.randint(1, 20)
            dir_count = np.random.randint(1, 5)

            # ファイル数・ディレクトリ数からリスクを決定（相関を持たせる）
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

            # 20%の確率でランダム化（ノイズ）
            if np.random.random() < 0.2:
                risk_level = np.random.choice(risk_levels, p=risk_probs)

            data.append(
                {
                    "task_description": f"Task {i}",
                    "file_count": file_count,
                    "dir_count": dir_count,
                    "risk_level": risk_level,
                    "is_duplicate": np.random.randint(0, 2),
                }
            )

        return pd.DataFrame(data)

    def generate_anomaly_data(
        self, samples: int = 30, anomaly_rate: float = 0.1
    ) -> pd.DataFrame:
        """
        異常検知用データ生成（異常値を注入）

        Args:
            samples: サンプル数
            anomaly_rate: 異常率（0-1）

        Returns:
            pd.DataFrame: 異常検知用データ
        """
        # 正常データ生成（正規分布）
        normal_data = np.random.normal(loc=15.0, scale=2.0, size=samples)

        # 異常値注入
        n_anomalies = int(samples * anomaly_rate)
        anomaly_indices = np.random.choice(samples, n_anomalies, replace=False)

        for idx in anomaly_indices:
            # 異常値: 平均から3σ以上離れた値
            if np.random.random() < 0.5:
                normal_data[idx] = np.random.uniform(25, 40)  # 高異常
            else:
                normal_data[idx] = np.random.uniform(0, 5)  # 低異常

        dates = pd.date_range(end=datetime.now(), periods=samples, freq="D")

        return pd.DataFrame({"timestamp": dates, "cost_usd": normal_data})

    def create_test_sqlite_db(
        self, db_path: Path, days: int = 30
    ) -> None:
        """
        テスト用SQLiteデータベース作成

        Args:
            db_path: データベースファイルパス
            days: 日数
        """
        # ディレクトリ作成
        db_path.parent.mkdir(parents=True, exist_ok=True)

        # データベース接続
        conn = sqlite3.connect(db_path)
        cursor = conn.cursor()

        # テーブル作成
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS usage (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                timestamp TEXT NOT NULL,
                model TEXT NOT NULL,
                project TEXT NOT NULL,
                cost_usd REAL NOT NULL,
                tokens_input INTEGER NOT NULL,
                tokens_output INTEGER NOT NULL
            )
        """
        )

        # テストデータ挿入
        cost_data = self.generate_cost_data(days=days)
        models = ["gpt-4", "gpt-3.5-turbo", "claude-3-opus"]
        projects = ["project-a", "project-b", "project-c"]

        for _, row in cost_data.iterrows():
            # 1日に複数レコード（ランダム1-5件）
            n_records = np.random.randint(1, 6)
            for _ in range(n_records):
                model = np.random.choice(models)
                project = np.random.choice(projects)
                cost = row["cost_usd"] / n_records
                tokens_in = int(cost * 1000)
                tokens_out = int(cost * 500)

                cursor.execute(
                    """
                    INSERT INTO usage (timestamp, model, project, cost_usd, tokens_input, tokens_output)
                    VALUES (?, ?, ?, ?, ?, ?)
                """,
                    (
                        row["timestamp"].isoformat(),
                        model,
                        project,
                        cost,
                        tokens_in,
                        tokens_out,
                    ),
                )

        conn.commit()
        conn.close()

    def create_test_kairos_files(
        self, kairos_dir: Path, sessions: int = 50
    ) -> list[Path]:
        """
        テスト用KAIROSセッションファイル作成

        Args:
            kairos_dir: KAIROSディレクトリパス
            sessions: セッション数

        Returns:
            List[Path]: 作成されたファイルのパスリスト
        """
        # ディレクトリ作成
        kairos_dir.mkdir(parents=True, exist_ok=True)

        kairos_data = self.generate_kairos_data(sessions=sessions)

        created_files = []
        for i, row in kairos_data.iterrows():
            session_file = kairos_dir / f"session_{i:04d}.json"

            session_data = {
                "session_id": f"session_{i:04d}",
                "timestamp": datetime.now().isoformat(),
                "task_description": row["task_description"],
                "file_count": int(row["file_count"]),
                "dir_count": int(row["dir_count"]),
                "phase4": {
                    "risk_assessment": {
                        "risk_level": row["risk_level"],
                        "risk_score": 0.5,
                    }
                },
                "phase3": {
                    "duplicate_detection": {
                        "is_duplicate": bool(row["is_duplicate"]),
                        "confidence": 0.8,
                    }
                },
            }

            with open(session_file, "w") as f:
                json.dump(session_data, f, indent=2)

            created_files.append(session_file)

        return created_files

    def create_test_rca_files(
        self, postmortems_dir: Path, regressions_dir: Path, count: int = 20
    ) -> dict[str, list[Path]]:
        """
        テスト用RCA-Kaizenファイル作成

        Args:
            postmortems_dir: postmortemsディレクトリパス
            regressions_dir: regressionsディレクトリパス
            count: ファイル数

        Returns:
            Dict: 作成されたファイルのパスリスト
        """
        # ディレクトリ作成
        postmortems_dir.mkdir(parents=True, exist_ok=True)
        regressions_dir.mkdir(parents=True, exist_ok=True)

        postmortem_files = []
        regression_files = []

        # Postmortemファイル作成
        for i in range(count):
            date = (datetime.now() - timedelta(days=count - i)).strftime("%Y-%m-%d")
            pm_file = postmortems_dir / f"{date}_incident_{i:03d}.md"

            content = f"""# Incident Report {i:03d}

## Summary
Test incident {i}

## Timeline
- {date} 10:00: Incident detected
- {date} 11:00: Issue resolved

## Root Cause
Test root cause

## Action Items
- [ ] Fix issue
"""
            with open(pm_file, "w") as f:
                f.write(content)

            postmortem_files.append(pm_file)

        # Regression testファイル作成
        for i in range(count):
            reg_file = regressions_dir / f"test_regression_{i:03d}.py"

            content = f"""#!/usr/bin/env python3
'''Regression test {i}'''

def test_regression_{i:03d}():
    '''Test case {i}'''
    assert True
"""
            with open(reg_file, "w") as f:
                f.write(content)

            regression_files.append(reg_file)

        return {"postmortems": postmortem_files, "regressions": regression_files}


# テストヘルパー関数
def create_full_test_environment(base_dir: Path) -> dict[str, Path]:
    """
    完全なテスト環境を作成

    Args:
        base_dir: ベースディレクトリ

    Returns:
        Dict[str, Path]: 作成されたディレクトリパス
    """
    generator = MLTestDataGenerator()

    # ディレクトリ構造
    dirs = {
        "openai_cost": base_dir / ".openai_cost",
        "kairos": base_dir / ".kairos",
        "postmortems": base_dir / "docs" / "postmortems",
        "regressions": base_dir / "tests" / "regressions",
    }

    # データ生成
    generator.create_test_sqlite_db(dirs["openai_cost"] / "usage.db", days=30)
    generator.create_test_kairos_files(dirs["kairos"], sessions=50)
    generator.create_test_rca_files(
        dirs["postmortems"], dirs["regressions"], count=20
    )

    return dirs
