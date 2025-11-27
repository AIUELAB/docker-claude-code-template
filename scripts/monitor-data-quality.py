#!/usr/bin/env python3
"""
データ品質監視システム
Tech Auto-Adopterのデータ品質をモニタリング
"""

import json
import sqlite3
from pathlib import Path
from datetime import datetime, timedelta
from typing import Dict, List, Any
import sys

# プロジェクトルート
PROJECT_ROOT = Path(__file__).parent.parent
TECH_CACHE = PROJECT_ROOT / ".tech_cache"

# データベースパス
NEWS_DB = TECH_CACHE / "news_articles.db"
DISCOVERIES_DB = TECH_CACHE / "discoveries.db"

# JSONLキャッシュ
YOUTUBE_CACHE = TECH_CACHE / "youtube_discoveries.jsonl"
EVALUATIONS_CACHE = TECH_CACHE / "auto_evaluations.jsonl"
ADOPTION_HISTORY = TECH_CACHE / "adoption_history.jsonl"


class DataQualityMonitor:
    """データ品質監視クラス"""

    def __init__(self):
        self.issues: List[Dict[str, Any]] = []
        self.warnings: List[Dict[str, Any]] = []
        self.stats: Dict[str, Any] = {}

    def check_database_health(self, db_path: Path, db_name: str) -> Dict[str, Any]:
        """データベースヘルスチェック"""
        if not db_path.exists():
            self.issues.append({
                "type": "missing_database",
                "severity": "high",
                "database": db_name,
                "message": f"{db_name} データベースが見つかりません"
            })
            return {"exists": False}

        try:
            conn = sqlite3.connect(db_path)
            cursor = conn.cursor()

            # テーブル一覧取得
            cursor.execute("SELECT name FROM sqlite_master WHERE type='table'")
            tables = [row[0] for row in cursor.fetchall()]

            # 各テーブルの行数取得
            table_stats = {}
            for table in tables:
                cursor.execute(f"SELECT COUNT(*) FROM {table}")
                count = cursor.fetchone()[0]
                table_stats[table] = count

            conn.close()

            return {
                "exists": True,
                "tables": tables,
                "table_stats": table_stats
            }

        except Exception as e:
            self.issues.append({
                "type": "database_error",
                "severity": "high",
                "database": db_name,
                "error": str(e)
            })
            return {"exists": True, "error": str(e)}

    def check_jsonl_files(self) -> Dict[str, Any]:
        """JSONLファイルの整合性チェック"""
        results = {}

        jsonl_files = {
            "youtube_discoveries": YOUTUBE_CACHE,
            "evaluations": EVALUATIONS_CACHE,
            "adoption_history": ADOPTION_HISTORY
        }

        for name, path in jsonl_files.items():
            if not path.exists():
                self.warnings.append({
                    "type": "missing_cache",
                    "severity": "medium",
                    "file": name,
                    "message": f"{name} ファイルが見つかりません"
                })
                results[name] = {"exists": False, "count": 0}
                continue

            try:
                with open(path, 'r', encoding='utf-8') as f:
                    lines = f.readlines()
                    count = len(lines)

                    # JSON整合性チェック
                    invalid_lines = []
                    for i, line in enumerate(lines, 1):
                        try:
                            json.loads(line)
                        except json.JSONDecodeError:
                            invalid_lines.append(i)

                    if invalid_lines:
                        self.issues.append({
                            "type": "invalid_json",
                            "severity": "medium",
                            "file": name,
                            "invalid_lines": invalid_lines[:10],  # 最初の10件
                            "total_invalid": len(invalid_lines)
                        })

                    results[name] = {
                        "exists": True,
                        "count": count,
                        "invalid_count": len(invalid_lines)
                    }

            except Exception as e:
                self.issues.append({
                    "type": "file_read_error",
                    "severity": "high",
                    "file": name,
                    "error": str(e)
                })
                results[name] = {"exists": True, "error": str(e)}

        return results

    def check_data_freshness(self) -> Dict[str, Any]:
        """データの新鮮度チェック"""
        results = {}

        # ニュース記事の最新日時
        if NEWS_DB.exists():
            try:
                conn = sqlite3.connect(NEWS_DB)
                cursor = conn.cursor()
                cursor.execute("""
                    SELECT MAX(discovered_at) FROM articles
                """)
                latest = cursor.fetchone()[0]
                conn.close()

                if latest:
                    latest_dt = datetime.fromisoformat(latest.replace('Z', '+00:00'))
                    age = datetime.now() - latest_dt.replace(tzinfo=None)

                    results["news_articles"] = {
                        "latest": latest,
                        "age_hours": age.total_seconds() / 3600
                    }

                    # 24時間以上更新されていない場合は警告
                    if age > timedelta(days=1):
                        self.warnings.append({
                            "type": "stale_data",
                            "severity": "medium",
                            "source": "news_articles",
                            "age_hours": age.total_seconds() / 3600,
                            "message": "ニュース記事が24時間以上更新されていません"
                        })

            except Exception as e:
                self.issues.append({
                    "type": "freshness_check_error",
                    "severity": "low",
                    "source": "news_articles",
                    "error": str(e)
                })

        # YouTube動画の最新日時
        if YOUTUBE_CACHE.exists():
            try:
                with open(YOUTUBE_CACHE, 'r', encoding='utf-8') as f:
                    lines = f.readlines()
                    if lines:
                        last_entry = json.loads(lines[-1])
                        discovered_at = last_entry.get('discovered_at')

                        if discovered_at:
                            latest_dt = datetime.fromisoformat(discovered_at.replace('Z', '+00:00'))
                            age = datetime.now() - latest_dt.replace(tzinfo=None)

                            results["youtube_videos"] = {
                                "latest": discovered_at,
                                "age_hours": age.total_seconds() / 3600
                            }

                            # 24時間以上更新されていない場合は警告
                            if age > timedelta(days=1):
                                self.warnings.append({
                                    "type": "stale_data",
                                    "severity": "medium",
                                    "source": "youtube_videos",
                                    "age_hours": age.total_seconds() / 3600,
                                    "message": "YouTube動画が24時間以上更新されていません"
                                })

            except Exception as e:
                self.issues.append({
                    "type": "freshness_check_error",
                    "severity": "low",
                    "source": "youtube_videos",
                    "error": str(e)
                })

        return results

    def check_evaluation_coverage(self) -> Dict[str, Any]:
        """評価カバレッジチェック"""
        results = {}

        # Discoveries総数
        if DISCOVERIES_DB.exists():
            try:
                conn = sqlite3.connect(DISCOVERIES_DB)
                cursor = conn.cursor()
                cursor.execute("SELECT COUNT(*) FROM discoveries")
                total_discoveries = cursor.fetchone()[0]

                # 評価済み数
                cursor.execute("SELECT COUNT(*) FROM discoveries WHERE total_score IS NOT NULL")
                evaluated = cursor.fetchone()[0]

                conn.close()

                coverage = (evaluated / total_discoveries * 100) if total_discoveries > 0 else 0

                results["coverage"] = {
                    "total": total_discoveries,
                    "evaluated": evaluated,
                    "percentage": coverage
                }

                # カバレッジが50%未満の場合は警告
                if coverage < 50:
                    self.warnings.append({
                        "type": "low_coverage",
                        "severity": "medium",
                        "coverage_percentage": coverage,
                        "message": f"評価カバレッジが低い ({coverage:.1f}%)"
                    })

            except Exception as e:
                self.issues.append({
                    "type": "coverage_check_error",
                    "severity": "low",
                    "error": str(e)
                })

        return results

    def generate_report(self) -> Dict[str, Any]:
        """品質レポート生成"""
        print("🔍 データ品質監視レポート")
        print("=" * 60)
        print(f"実行日時: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print()

        # データベースヘルスチェック
        print("📊 データベースヘルスチェック")
        print("-" * 60)
        news_health = self.check_database_health(NEWS_DB, "news_articles")
        if news_health["exists"]:
            print(f"  ✅ ニュース記事DB: {news_health.get('table_stats', {})}")
        else:
            print("  ❌ ニュース記事DB: 見つかりません")

        discoveries_health = self.check_database_health(DISCOVERIES_DB, "discoveries")
        if discoveries_health["exists"]:
            print(f"  ✅ Discoveries DB: {discoveries_health.get('table_stats', {})}")
        else:
            print("  ❌ Discoveries DB: 見つかりません")
        print()

        # JSONLファイルチェック
        print("📁 キャッシュファイルチェック")
        print("-" * 60)
        jsonl_results = self.check_jsonl_files()
        for name, result in jsonl_results.items():
            if result["exists"]:
                invalid = result.get("invalid_count", 0)
                status = "✅" if invalid == 0 else "⚠️"
                print(f"  {status} {name}: {result['count']}件 (無効: {invalid}件)")
            else:
                print(f"  ❌ {name}: 見つかりません")
        print()

        # データ新鮮度チェック
        print("🕐 データ新鮮度チェック")
        print("-" * 60)
        freshness = self.check_data_freshness()
        for source, data in freshness.items():
            age_hours = data.get("age_hours", 0)
            status = "✅" if age_hours < 24 else "⚠️"
            print(f"  {status} {source}: {age_hours:.1f}時間前")
        print()

        # 評価カバレッジチェック
        print("📈 評価カバレッジチェック")
        print("-" * 60)
        coverage = self.check_evaluation_coverage()
        if coverage:
            cov_data = coverage.get("coverage", {})
            percentage = cov_data.get("percentage", 0)
            status = "✅" if percentage >= 50 else "⚠️"
            print(f"  {status} カバレッジ: {percentage:.1f}% ({cov_data.get('evaluated', 0)}/{cov_data.get('total', 0)})")
        print()

        # 問題サマリー
        print("⚠️  検出された問題")
        print("-" * 60)
        if self.issues:
            for issue in self.issues:
                severity_icon = "🔴" if issue["severity"] == "high" else "🟡"
                print(f"  {severity_icon} [{issue['severity'].upper()}] {issue.get('message', issue['type'])}")
        else:
            print("  ✅ 重大な問題は検出されませんでした")
        print()

        if self.warnings:
            print("⚠️  警告")
            print("-" * 60)
            for warning in self.warnings:
                print(f"  ⚠️  [{warning['severity'].upper()}] {warning.get('message', warning['type'])}")
            print()

        # 総合評価
        print("=" * 60)
        if not self.issues and not self.warnings:
            print("✅ すべてのチェックに合格しました")
            health_score = 100
        elif not self.issues:
            print("⚠️  警告がありますが、システムは正常に動作しています")
            health_score = 80
        else:
            print("❌ 問題が検出されました。修正が必要です")
            health_score = 50
        print(f"健康スコア: {health_score}/100")
        print("=" * 60)

        # レポートデータ
        report_data = {
            "timestamp": datetime.now().isoformat(),
            "health_score": health_score,
            "databases": {
                "news_articles": news_health,
                "discoveries": discoveries_health
            },
            "cache_files": jsonl_results,
            "freshness": freshness,
            "coverage": coverage,
            "issues": self.issues,
            "warnings": self.warnings
        }

        # レポート保存
        report_file = PROJECT_ROOT / ".tech_cache" / "quality_report_latest.json"
        with open(report_file, 'w', encoding='utf-8') as f:
            json.dump(report_data, f, indent=2, ensure_ascii=False)

        print(f"\n📄 レポート保存: {report_file}")

        return report_data


def main():
    """メイン関数"""
    monitor = DataQualityMonitor()
    report = monitor.generate_report()

    # 終了コード
    if report["health_score"] < 70:
        sys.exit(1)
    else:
        sys.exit(0)


if __name__ == "__main__":
    main()
