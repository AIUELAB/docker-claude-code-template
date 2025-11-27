#!/usr/bin/env python3
"""
プロファイル管理システム

Claude Codeの起動プロファイル（standard/advanced）を管理し、
使用状況に応じて自動切り替えを推奨します。
"""

import json
import sys
from dataclasses import asdict, dataclass
from datetime import datetime
from pathlib import Path
from typing import Literal

ProfileType = Literal["standard", "advanced"]


@dataclass
class ProfileStats:
    """プロファイル使用統計"""
    profile: ProfileType
    start_time: str
    error_count: int = 0
    restart_count: int = 0
    session_duration_minutes: float = 0.0
    rca_issues_detected: int = 0
    last_switch_reason: str | None = None


@dataclass
class ProfileConfig:
    """プロファイル設定"""
    current_profile: ProfileType
    auto_switch_enabled: bool
    stats: ProfileStats

    # 自動切り替え閾値
    error_threshold: int = 5  # 5回エラーでadvanced推奨
    restart_threshold: int = 3  # 3回再起動でadvanced推奨
    rca_threshold: int = 10  # 10件以上の問題でadvanced推奨


class ProfileManager:
    """プロファイル管理クラス"""

    def __init__(self, project_root: str = ".") -> None:
        self.project_root = Path(project_root)
        self.config_file = self.project_root / ".profile_config.json"
        self.config = self._load_config()

    def _load_config(self) -> ProfileConfig:
        """設定ファイルから読み込み"""
        if self.config_file.exists():
            try:
                data = json.loads(self.config_file.read_text())
                stats = ProfileStats(**data["stats"])
                return ProfileConfig(
                    current_profile=data["current_profile"],
                    auto_switch_enabled=data.get("auto_switch_enabled", True),
                    stats=stats,
                    error_threshold=data.get("error_threshold", 5),
                    restart_threshold=data.get("restart_threshold", 3),
                    rca_threshold=data.get("rca_threshold", 10),
                )
            except (json.JSONDecodeError, KeyError) as e:
                print(f"⚠️  設定ファイル読み込みエラー: {e}", file=sys.stderr)
                return self._create_default_config()
        else:
            return self._create_default_config()

    def _create_default_config(self) -> ProfileConfig:
        """デフォルト設定を作成"""
        return ProfileConfig(
            current_profile="standard",
            auto_switch_enabled=True,
            stats=ProfileStats(
                profile="standard",
                start_time=datetime.now().isoformat(),
            ),
        )

    def _save_config(self) -> None:
        """設定ファイルに保存"""
        data = {
            "current_profile": self.config.current_profile,
            "auto_switch_enabled": self.config.auto_switch_enabled,
            "error_threshold": self.config.error_threshold,
            "restart_threshold": self.config.restart_threshold,
            "rca_threshold": self.config.rca_threshold,
            "stats": asdict(self.config.stats),
        }
        self.config_file.write_text(json.dumps(data, indent=2))

    def get_current_profile(self) -> ProfileType:
        """現在のプロファイルを取得"""
        return self.config.current_profile

    def switch_profile(self, target_profile: ProfileType, reason: str | None = None) -> bool:
        """プロファイルを切り替え"""
        if target_profile == self.config.current_profile:
            print(f"ℹ️  既に {target_profile} プロファイルです")
            return True

        # 統計をリセット
        old_profile = self.config.current_profile
        self.config.current_profile = target_profile

        # 新しいセッション統計
        self.config.stats = ProfileStats(
            profile=target_profile,
            start_time=datetime.now().isoformat(),
            last_switch_reason=reason,
        )

        self._save_config()

        print(f"✅ プロファイル切り替え: {old_profile} → {target_profile}")
        if reason:
            print(f"   理由: {reason}")

        return True

    def record_error(self) -> None:
        """エラー発生を記録"""
        self.config.stats.error_count += 1
        self._save_config()
        self._check_auto_switch()

    def record_restart(self) -> None:
        """再起動を記録"""
        self.config.stats.restart_count += 1
        self._save_config()
        self._check_auto_switch()

    def record_rca_issues(self, count: int) -> None:
        """RCA-Kaizen問題を記録"""
        self.config.stats.rca_issues_detected = count
        self._save_config()
        self._check_auto_switch()

    def _check_auto_switch(self) -> None:
        """自動切り替えを検証"""
        if not self.config.auto_switch_enabled:
            return

        stats = self.config.stats
        current = self.config.current_profile

        # standard → advanced への推奨条件
        if current == "standard":
            reasons = []

            if stats.error_count >= self.config.error_threshold:
                reasons.append(f"エラー {stats.error_count} 回（閾値: {self.config.error_threshold}）")

            if stats.restart_count >= self.config.restart_threshold:
                reasons.append(f"再起動 {stats.restart_count} 回（閾値: {self.config.restart_threshold}）")

            if stats.rca_issues_detected >= self.config.rca_threshold:
                reasons.append(f"RCA問題 {stats.rca_issues_detected} 件（閾値: {self.config.rca_threshold}）")

            if reasons:
                print("\n" + "=" * 70)
                print("🤖 プロファイル自動切り替え推奨")
                print("=" * 70)
                print(f"現在: {current}")
                print("推奨: advanced")
                print("\n理由:")
                for reason in reasons:
                    print(f"  • {reason}")
                print("\nadvancedプロファイルでは:")
                print("  ✨ RCA-Kaizen Loop自動追跡")
                print("  🔄 より詳細なエラー分析")
                print("  💡 繰り返し問題の自動検出")
                print("  📊 学習ベースの推奨アクション")
                print("\n切り替え:")
                print("  ./scripts/switch-profile.sh advanced")
                print("=" * 70 + "\n")

        # advanced → standard への推奨条件（安定期）
        elif current == "advanced":
            # セッション開始から24時間以上経過 & エラーが少ない
            start_time = datetime.fromisoformat(stats.start_time)
            session_hours = (datetime.now() - start_time).total_seconds() / 3600

            if session_hours >= 24 and stats.error_count < 2 and stats.restart_count == 0:
                print("\n" + "=" * 70)
                print("🤖 プロファイル自動切り替え推奨")
                print("=" * 70)
                print(f"現在: {current}")
                print("推奨: standard")
                print("\n理由:")
                print(f"  • 24時間以上安定稼働（{session_hours:.1f} 時間）")
                print(f"  • エラー少ない（{stats.error_count} 回）")
                print("  • 再起動なし")
                print("\nstandardプロファイルでは:")
                print("  ⚡ より軽量な動作")
                print("  🎯 必要十分な機能")
                print("  📉 低リソース使用")
                print("\n切り替え:")
                print("  ./scripts/switch-profile.sh standard")
                print("=" * 70 + "\n")

    def get_status(self) -> dict:
        """ステータス情報を取得"""
        stats = self.config.stats
        start_time = datetime.fromisoformat(stats.start_time)
        uptime_hours = (datetime.now() - start_time).total_seconds() / 3600

        return {
            "current_profile": self.config.current_profile,
            "auto_switch_enabled": self.config.auto_switch_enabled,
            "uptime_hours": uptime_hours,
            "stats": {
                "errors": stats.error_count,
                "restarts": stats.restart_count,
                "rca_issues": stats.rca_issues_detected,
                "last_switch_reason": stats.last_switch_reason,
            },
            "thresholds": {
                "error": self.config.error_threshold,
                "restart": self.config.restart_threshold,
                "rca": self.config.rca_threshold,
            },
            "recommendation": self._get_recommendation(),
        }

    def _get_recommendation(self) -> dict | None:
        """推奨プロファイルを取得"""
        stats = self.config.stats
        current = self.config.current_profile

        if current == "standard":
            if (stats.error_count >= self.config.error_threshold or
                stats.restart_count >= self.config.restart_threshold or
                stats.rca_issues_detected >= self.config.rca_threshold):
                return {
                    "target": "advanced",
                    "reason": "エラー・再起動が多い、または多くの問題を検出",
                }
        elif current == "advanced":
            start_time = datetime.fromisoformat(stats.start_time)
            session_hours = (datetime.now() - start_time).total_seconds() / 3600

            if session_hours >= 24 and stats.error_count < 2 and stats.restart_count == 0:
                return {
                    "target": "standard",
                    "reason": "24時間以上安定稼働、エラー少ない",
                }

        return None

    def enable_auto_switch(self) -> None:
        """自動切り替えを有効化"""
        self.config.auto_switch_enabled = True
        self._save_config()
        print("✅ 自動切り替え有効化")

    def disable_auto_switch(self) -> None:
        """自動切り替えを無効化"""
        self.config.auto_switch_enabled = False
        self._save_config()
        print("⚠️  自動切り替え無効化")


def main() -> None:
    """メイン関数"""
    import argparse

    parser = argparse.ArgumentParser(description="プロファイル管理システム")
    parser.add_argument("command", choices=["status", "switch", "error", "restart", "rca", "auto-on", "auto-off"])
    parser.add_argument("--profile", choices=["standard", "advanced"], help="切り替え先プロファイル")
    parser.add_argument("--count", type=int, default=1, help="RCA問題数")
    parser.add_argument("--reason", help="切り替え理由")

    args = parser.parse_args()

    manager = ProfileManager()

    if args.command == "status":
        status = manager.get_status()
        print(f"\n{'='*70}")
        print("プロファイルステータス")
        print(f"{'='*70}")
        print(f"現在のプロファイル: {status['current_profile']}")
        print(f"自動切り替え: {'有効' if status['auto_switch_enabled'] else '無効'}")
        print(f"稼働時間: {status['uptime_hours']:.1f} 時間")
        print("\n統計:")
        print(f"  エラー: {status['stats']['errors']} 回")
        print(f"  再起動: {status['stats']['restarts']} 回")
        print(f"  RCA問題: {status['stats']['rca_issues']} 件")

        if status['stats']['last_switch_reason']:
            print(f"  前回切替理由: {status['stats']['last_switch_reason']}")

        print("\n閾値:")
        print(f"  エラー: {status['thresholds']['error']} 回")
        print(f"  再起動: {status['thresholds']['restart']} 回")
        print(f"  RCA問題: {status['thresholds']['rca']} 件")

        if status['recommendation']:
            print("\n💡 推奨:")
            print(f"  プロファイル: {status['recommendation']['target']}")
            print(f"  理由: {status['recommendation']['reason']}")
            print(f"  切り替え: ./scripts/switch-profile.sh {status['recommendation']['target']}")

        print(f"{'='*70}\n")

    elif args.command == "switch":
        if not args.profile:
            print("エラー: --profile を指定してください", file=sys.stderr)
            sys.exit(1)
        manager.switch_profile(args.profile, args.reason)

    elif args.command == "error":
        manager.record_error()
        print("✅ エラーを記録")

    elif args.command == "restart":
        manager.record_restart()
        print("✅ 再起動を記録")

    elif args.command == "rca":
        manager.record_rca_issues(args.count)
        print(f"✅ RCA問題 {args.count} 件を記録")

    elif args.command == "auto-on":
        manager.enable_auto_switch()

    elif args.command == "auto-off":
        manager.disable_auto_switch()


if __name__ == "__main__":
    main()
