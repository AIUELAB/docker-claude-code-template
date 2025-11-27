#!/usr/bin/env python3
"""
PDCA Guardian Pattern Learner
違反パターンの自動学習とルール生成
"""

import argparse
import json
import logging
import re
import subprocess
from collections import Counter, defaultdict
from datetime import datetime, timedelta
from pathlib import Path

from sklearn.cluster import DBSCAN
from sklearn.feature_extraction.text import TfidfVectorizer

logger = logging.getLogger(__name__)


class PatternLearner:
    def __init__(self, history_days: int = 30) -> None:
        self.history_days = history_days
        self.patterns_db_path = Path("models/pdca_patterns.json")
        self.rules_path = Path("src/pdca_custom_rules.py")
        self.patterns_db_path.parent.mkdir(exist_ok=True)

        # パターン分類
        self.pattern_categories = {
            "api_misuse": [],
            "dummy_data": [],
            "security": [],
            "performance": [],
            "quality": [],
            "architecture": []
        }

        # 学習データ
        self.violation_history: list[dict] = []
        self.code_patterns: dict[str, list[str]] = defaultdict(list)
        self.fix_patterns: dict[str, list[tuple[str, str]]] = defaultdict(list)

    def collect_historical_data(self) -> None:
        """Gitコミット履歴から違反パターンを収集"""
        logger.info(f"過去{self.history_days}日間の履歴を収集中...")

        # Gitログから違反修正のコミットを抽出
        since_date = (datetime.now() - timedelta(days=self.history_days)).strftime("%Y-%m-%d")

        git_log = subprocess.run(
            ["git", "log", f"--since={since_date}", "--grep=fix", "--grep=修正",
             "--grep=violation", "--pretty=format:%H|%s|%ad", "--date=short"],
            check=False, capture_output=True, text=True
        ).stdout

        for line in git_log.strip().split("\n"):
            if not line:
                continue

            parts = line.split("|")
            if len(parts) < 3:
                continue

            commit_hash, message, date = parts

            # コミットの差分を取得
            diff = subprocess.run(
                ["git", "diff", f"{commit_hash}^", commit_hash],
                check=False, capture_output=True, text=True
            ).stdout

            # 違反パターンを抽出
            self._extract_patterns_from_diff(diff, message, date)

    def _extract_patterns_from_diff(self, diff: str, message: str, date: str) -> None:
        """差分から違反パターンを抽出"""
        lines = diff.split("\n")

        current_file = None
        removed_lines = []
        added_lines = []

        for line in lines:
            if line.startswith("+++"):
                current_file = line.replace("+++ b/", "").strip()
            elif line.startswith("---"):
                continue
            elif line.startswith("-") and not line.startswith("---"):
                removed_lines.append(line[1:])
            elif line.startswith("+") and not line.startswith("+++"):
                added_lines.append(line[1:])
            elif line.startswith("@@"):
                # ハンクの終了、パターン分析
                if removed_lines and added_lines and current_file:
                    self._analyze_fix_pattern(
                        current_file, removed_lines, added_lines, message, date
                    )
                removed_lines = []
                added_lines = []

    def _analyze_fix_pattern(
        self, file: str, removed: list[str], added: list[str],
        message: str, date: str
    ) -> None:
        """修正パターンを分析"""

        # パターン認識
        patterns = {
            "calibrated_score": r"calibrated_score",
            "dummy_return": r"return\s+['\"]dummy['\"]",
            "hardcoded_value": r"=\s*['\"][\w\s]+['\"]",
            "no_error_handling": r"except:\s*pass",
            "sql_injection": r"f['\"].*SELECT.*{.*}['\"]",
            "unused_import": r"^import\s+\w+$",
            "magic_number": r"\b\d{3,}\b(?![\w])",
            "todo_comment": r"#\s*TODO",
        }

        for pattern_name, pattern_regex in patterns.items():
            for removed_line in removed:
                if re.search(pattern_regex, removed_line):
                    # 修正パターンを記録
                    fix = None
                    for added_line in added:
                        if len(added_line.strip()) > 0:
                            fix = added_line
                            break

                    self.fix_patterns[pattern_name].append(
                        (removed_line.strip(), fix.strip() if fix else "")
                    )

                    # 違反を記録
                    self.violation_history.append({
                        "file": file,
                        "pattern": pattern_name,
                        "date": date,
                        "message": message,
                        "before": removed_line.strip(),
                        "after": fix.strip() if fix else ""
                    })

    def learn_patterns_with_ml(self) -> dict[str, list[str]]:
        """機械学習を使用してパターンを学習"""
        logger.info("機械学習によるパターン分析中...")

        if not self.violation_history:
            logger.warning("学習データが不足しています")
            return {}

        # テキストデータの準備
        texts = [v["before"] for v in self.violation_history]

        if len(texts) < 5:
            logger.warning("クラスタリングには最低5件のデータが必要です")
            return self._fallback_pattern_detection()

        # TF-IDF ベクトル化
        vectorizer = TfidfVectorizer(
            max_features=100,
            ngram_range=(1, 3),
            token_pattern=r'\b\w+\b|[^\s]'
        )

        try:
            features = vectorizer.fit_transform(texts)

            # DBSCANクラスタリング（外れ値に強い）
            clustering = DBSCAN(eps=0.5, min_samples=2)
            clusters = clustering.fit_predict(features)

            # クラスタごとにパターンを抽出
            learned_patterns = defaultdict(list)

            for cluster_id in set(clusters):
                if cluster_id == -1:  # ノイズ
                    continue

                cluster_indices = [i for i, c in enumerate(clusters) if c == cluster_id]
                cluster_violations = [self.violation_history[i] for i in cluster_indices]

                # クラスタの共通パターンを見つける
                common_pattern = self._find_common_pattern(cluster_violations)
                if common_pattern:
                    pattern_name = f"learned_pattern_{cluster_id}"
                    learned_patterns[pattern_name] = common_pattern

        except Exception as e:
            logger.error(f"ML分析中にエラー: {e}")
            return self._fallback_pattern_detection()

        return learned_patterns

    def _find_common_pattern(self, violations: list[dict]) -> list[str]:
        """違反グループから共通パターンを抽出"""
        # 共通の単語やフレーズを見つける
        all_tokens = []
        for v in violations:
            tokens = re.findall(r'\w+|[^\s\w]', v["before"])
            all_tokens.extend(tokens)

        # 頻出トークンを取得
        token_counts = Counter(all_tokens)
        common_tokens = [token for token, count in token_counts.most_common(10) if count > len(violations) * 0.5]

        if not common_tokens:
            return []

        # パターンルールを生成
        patterns = []

        # 連続するトークンのパターンを生成
        for i in range(len(common_tokens) - 1):
            pattern = f"{common_tokens[i]}.*{common_tokens[i+1]}"
            patterns.append(pattern)

        return patterns

    def _fallback_pattern_detection(self) -> dict[str, list[str]]:
        """フォールバック: ルールベースのパターン検出"""
        patterns = {}

        for violation in self.violation_history:
            pattern_type = violation.get("pattern", "unknown")
            if pattern_type not in patterns:
                patterns[pattern_type] = []

            # シンプルな正規表現パターンを生成
            code = violation["before"]
            # 変数名を汎用化
            generalized = re.sub(r'\b[a-z_][a-z0-9_]*\b', 'VAR', code)
            # 文字列リテラルを汎用化
            generalized = re.sub(r'["\'].*?["\']', 'STRING', generalized)
            # 数値を汎用化
            generalized = re.sub(r'\b\d+\b', 'NUM', generalized)

            if generalized not in patterns[pattern_type]:
                patterns[pattern_type].append(generalized)

        return patterns

    def generate_custom_rules(self, learned_patterns: dict[str, list[str]]) -> None:
        """学習したパターンからカスタムルールを生成"""
        logger.info("カスタムルールを生成中...")

        rules_code = f'''"""
PDCA Guardian Custom Rules
自動学習により生成されたカスタムルール
生成日時: {datetime.now().isoformat()}
"""

import re
from typing import List, Tuple, Optional
from dataclasses import dataclass


@dataclass
class CustomViolation:
    """カスタム違反定義"""
    pattern: str
    message: str
    severity: str  # LOW, MEDIUM, HIGH, CRITICAL
    auto_fix: Optional[str] = None


class PDCACustomRules:
    """自動学習により生成されたカスタムルール"""

    def __init__(self):
        self.violations: List[CustomViolation] = [
'''

        # 学習したパターンをルールに変換
        for pattern_name, patterns in learned_patterns.items():
            for pattern in patterns[:5]:  # 各カテゴリで最大5パターン
                severity = self._determine_severity(pattern_name)
                message = self._generate_message(pattern_name, pattern)
                auto_fix = self._generate_auto_fix(pattern_name)

                rules_code += f'''
            CustomViolation(
                pattern=r"{pattern}",
                message="{message}",
                severity="{severity}",
                auto_fix={auto_fix!r}
            ),'''

        rules_code += '''
        ]

    def check_violations(self, code: str, file_path: str) -> List[Tuple[int, CustomViolation]]:
        """コード内の違反をチェック"""
        violations = []
        lines = code.split("\\n")

        for line_num, line in enumerate(lines, 1):
            for violation in self.violations:
                if re.search(violation.pattern, line):
                    violations.append((line_num, violation))

        return violations

    def apply_auto_fix(self, code: str, violation: CustomViolation) -> str:
        """自動修正を適用"""
        if not violation.auto_fix:
            return code

        return re.sub(violation.pattern, violation.auto_fix, code)


# ルールのエクスポート
custom_rules = PDCACustomRules()
'''

        # ファイルに書き込み
        with open(self.rules_path, "w", encoding="utf-8") as f:
            f.write(rules_code)

        logger.info(f"カスタムルールを{self.rules_path}に生成しました")

    def _determine_severity(self, pattern_name: str) -> str:
        """パターン名から重要度を判定"""
        severity_map = {
            "sql_injection": "CRITICAL",
            "security": "CRITICAL",
            "dummy_data": "HIGH",
            "api_misuse": "HIGH",
            "performance": "MEDIUM",
            "calibrated_score": "MEDIUM",
            "quality": "LOW",
            "todo_comment": "LOW"
        }

        for key, severity in severity_map.items():
            if key in pattern_name.lower():
                return severity

        return "MEDIUM"

    def _generate_message(self, pattern_name: str, pattern: str) -> str:
        """パターンに基づいてメッセージを生成"""
        messages = {
            "calibrated_score": "calibrated_scoreの使用は禁止されています",
            "dummy_data": "ダミーデータの返却が検出されました",
            "security": "セキュリティリスクが検出されました",
            "sql_injection": "SQLインジェクションの可能性があります",
            "performance": "パフォーマンスの問題が検出されました",
            "quality": "コード品質の問題が検出されました"
        }

        for key, msg in messages.items():
            if key in pattern_name.lower():
                return msg

        return f"パターン '{pattern_name}' が検出されました"

    def _generate_auto_fix(self, pattern_name: str) -> str | None:
        """パターンに基づいて自動修正を生成"""
        # 修正履歴から最も頻出の修正パターンを取得
        if pattern_name in self.fix_patterns:
            fixes = self.fix_patterns[pattern_name]
            if fixes:
                # 最も一般的な修正を選択
                after_patterns = [fix[1] for fix in fixes if fix[1]]
                if after_patterns:
                    return Counter(after_patterns).most_common(1)[0][0]

        return None

    def save_patterns(self) -> None:
        """学習したパターンを保存"""
        patterns_data = {
            "timestamp": datetime.now().isoformat(),
            "history_days": self.history_days,
            "violation_count": len(self.violation_history),
            "patterns": {
                name: list(patterns)
                for name, patterns in self.fix_patterns.items()
            },
            "statistics": self._calculate_statistics()
        }

        with open(self.patterns_db_path, "w", encoding="utf-8") as f:
            json.dump(patterns_data, f, indent=2, ensure_ascii=False)

        logger.info(f"パターンデータを{self.patterns_db_path}に保存しました")

    def _calculate_statistics(self) -> dict:
        """統計情報を計算"""
        if not self.violation_history:
            return {}

        # パターン別の頻度
        pattern_counts = Counter(v["pattern"] for v in self.violation_history)

        # ファイル別の頻度
        file_counts = Counter(v["file"] for v in self.violation_history)

        # 日別の違反数
        date_counts = Counter(v["date"] for v in self.violation_history)

        return {
            "most_common_patterns": dict(pattern_counts.most_common(10)),
            "most_affected_files": dict(file_counts.most_common(10)),
            "violations_by_date": dict(sorted(date_counts.items())),
            "total_patterns_learned": len(self.fix_patterns),
            "average_violations_per_day": len(self.violation_history) / max(1, self.history_days)
        }

    def run(self) -> None:
        """パターン学習を実行"""
        logger.info("PDCAパターン学習を開始します...")

        # 1. 履歴データを収集
        self.collect_historical_data()

        if not self.violation_history:
            logger.warning("違反履歴が見つかりません。学習をスキップします。")
            return

        logger.info(f"{len(self.violation_history)}件の違反を収集しました")

        # 2. 機械学習でパターンを学習
        learned_patterns = self.learn_patterns_with_ml()

        # 3. カスタムルールを生成
        if learned_patterns:
            self.generate_custom_rules(learned_patterns)

        # 4. パターンを保存
        self.save_patterns()

        logger.info("パターン学習が完了しました")


def main() -> None:
    parser = argparse.ArgumentParser(description="PDCA Guardian Pattern Learner")
    parser.add_argument(
        "--history-days",
        type=int,
        default=30,
        help="学習する履歴の日数"
    )
    parser.add_argument(
        "--log-level",
        default="INFO",
        choices=["DEBUG", "INFO", "WARNING", "ERROR"],
        help="ログレベル"
    )

    args = parser.parse_args()

    logging.basicConfig(
        level=getattr(logging, args.log_level),
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
    )

    learner = PatternLearner(history_days=args.history_days)
    learner.run()


if __name__ == "__main__":
    main()
