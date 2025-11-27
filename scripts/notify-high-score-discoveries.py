#!/usr/bin/env python3
"""
高スコア技術自動通知システム
一定スコア以上の技術発見を自動通知
"""

import json
import sqlite3
from pathlib import Path
from datetime import datetime
from typing import List, Dict, Any
import sys

# プロジェクトルート
PROJECT_ROOT = Path(__file__).parent.parent
TECH_CACHE = PROJECT_ROOT / ".tech_cache"

# データベース
DISCOVERIES_DB = TECH_CACHE / "discoveries.db"

# 通知履歴
NOTIFICATION_HISTORY = TECH_CACHE / "notification_history.jsonl"

# スコア閾値
HIGH_SCORE_THRESHOLD = 60.0  # Phase 4で調整: 60点以上（旧: 70点）


class HighScoreNotifier:
    """高スコア技術通知クラス"""

    def __init__(self, threshold: float = HIGH_SCORE_THRESHOLD):
        self.threshold = threshold
        self.notifications: List[Dict[str, Any]] = []
        self.history: List[Dict[str, Any]] = []

    def load_notification_history(self):
        """通知履歴読み込み"""
        if NOTIFICATION_HISTORY.exists():
            try:
                with open(NOTIFICATION_HISTORY, 'r', encoding='utf-8') as f:
                    self.history = [json.loads(line) for line in f.readlines()]
            except Exception as e:
                print(f"⚠️  通知履歴読み込みエラー: {e}")
                self.history = []

    def is_already_notified(self, discovery_id: str) -> bool:
        """既に通知済みかチェック"""
        return any(h.get('discovery_id') == discovery_id for h in self.history)

    def find_high_score_discoveries(self) -> List[Dict[str, Any]]:
        """高スコアの技術発見を検索"""
        if not DISCOVERIES_DB.exists():
            print("❌ Discoveries データベースが見つかりません")
            return []

        try:
            conn = sqlite3.connect(DISCOVERIES_DB)
            conn.row_factory = sqlite3.Row
            cursor = conn.cursor()

            # 高スコアかつ未通知の発見を取得
            cursor.execute("""
                SELECT
                    id,
                    title,
                    url,
                    source,
                    category,
                    total_score,
                    popularity_score,
                    quality_score,
                    security_score,
                    compatibility_score,
                    description,
                    discovered_at
                FROM discoveries
                WHERE total_score >= ?
                ORDER BY total_score DESC, discovered_at DESC
                LIMIT 50
            """, (self.threshold,))

            discoveries = []
            for row in cursor.fetchall():
                discovery = dict(row)
                # 未通知のもののみ
                if not self.is_already_notified(discovery['id']):
                    discoveries.append(discovery)

            conn.close()
            return discoveries

        except Exception as e:
            print(f"❌ データベースエラー: {e}")
            return []

    def create_notification(self, discovery: Dict[str, Any]) -> Dict[str, Any]:
        """通知データ作成"""
        return {
            "discovery_id": discovery['id'],
            "title": discovery['title'],
            "url": discovery['url'],
            "source": discovery['source'],
            "category": discovery.get('category', 'unknown'),
            "total_score": discovery['total_score'],
            "scores": {
                "popularity": discovery.get('popularity_score'),
                "quality": discovery.get('quality_score'),
                "security": discovery.get('security_score'),
                "compatibility": discovery.get('compatibility_score')
            },
            "description": discovery.get('description', '')[:200],  # 200文字まで
            "discovered_at": discovery['discovered_at'],
            "notified_at": datetime.now().isoformat(),
            "notification_type": "high_score_discovery"
        }

    def send_notification(self, notification: Dict[str, Any]) -> bool:
        """通知送信（ログファイルに記録）"""
        try:
            # ログファイルに記録
            log_file = PROJECT_ROOT / "logs" / f"high-score-discoveries-{datetime.now().strftime('%Y%m%d')}.txt"
            log_file.parent.mkdir(exist_ok=True)

            with open(log_file, 'a', encoding='utf-8') as f:
                f.write("=" * 80 + "\n")
                f.write(f"🌟 高スコア技術発見通知\n")
                f.write(f"日時: {notification['notified_at']}\n")
                f.write("=" * 80 + "\n")
                f.write(f"タイトル: {notification['title']}\n")
                f.write(f"URL: {notification['url']}\n")
                f.write(f"ソース: {notification['source']}\n")
                f.write(f"カテゴリ: {notification['category']}\n")
                f.write(f"総合スコア: {notification['total_score']:.1f}/100\n")
                f.write(f"  - 人気度: {notification['scores'].get('popularity', 'N/A')}\n")
                f.write(f"  - 品質: {notification['scores'].get('quality', 'N/A')}\n")
                f.write(f"  - セキュリティ: {notification['scores'].get('security', 'N/A')}\n")
                f.write(f"  - 互換性: {notification['scores'].get('compatibility', 'N/A')}\n")
                f.write(f"説明: {notification['description']}\n")
                f.write(f"発見日時: {notification['discovered_at']}\n")
                f.write("=" * 80 + "\n\n")

            # コンソール出力
            print(f"📬 通知送信: {notification['title']} (スコア: {notification['total_score']:.1f})")

            return True

        except Exception as e:
            print(f"❌ 通知送信エラー: {e}")
            return False

    def save_notification_history(self, notification: Dict[str, Any]):
        """通知履歴保存"""
        try:
            NOTIFICATION_HISTORY.parent.mkdir(exist_ok=True)
            with open(NOTIFICATION_HISTORY, 'a', encoding='utf-8') as f:
                f.write(json.dumps(notification, ensure_ascii=False) + "\n")
        except Exception as e:
            print(f"⚠️  通知履歴保存エラー: {e}")

    def run(self) -> Dict[str, Any]:
        """通知システム実行"""
        print("🔔 高スコア技術自動通知システム")
        print("=" * 60)
        print(f"スコア閾値: {self.threshold}点以上")
        print(f"実行日時: {datetime.now().strftime('%Y-%m-%d %H:%M:%S')}")
        print()

        # 通知履歴読み込み
        self.load_notification_history()
        print(f"📊 通知履歴: {len(self.history)}件")

        # 高スコア発見を検索
        print("🔍 高スコア技術を検索中...")
        discoveries = self.find_high_score_discoveries()

        if not discoveries:
            print("✅ 新しい高スコア技術は見つかりませんでした")
            return {
                "success": True,
                "new_notifications": 0,
                "total_candidates": 0
            }

        print(f"📈 {len(discoveries)}件の候補が見つかりました")
        print()

        # 通知送信
        print("📬 通知を送信中...")
        print("-" * 60)

        successful_notifications = 0
        for discovery in discoveries:
            notification = self.create_notification(discovery)

            # 通知送信
            if self.send_notification(notification):
                self.save_notification_history(notification)
                self.notifications.append(notification)
                successful_notifications += 1

        print("-" * 60)
        print()

        # サマリー
        print("📊 通知サマリー")
        print("=" * 60)
        print(f"  総候補数: {len(discoveries)}件")
        print(f"  通知送信: {successful_notifications}件")
        print(f"  失敗: {len(discoveries) - successful_notifications}件")
        print()

        if successful_notifications > 0:
            print("🌟 トップ3:")
            for i, notif in enumerate(self.notifications[:3], 1):
                print(f"  {i}. {notif['title']} ({notif['total_score']:.1f}点)")
            print()

        print("=" * 60)
        print("✅ 通知処理完了")

        # ログファイルパス表示
        log_file = PROJECT_ROOT / "logs" / f"high-score-discoveries-{datetime.now().strftime('%Y%m%d')}.txt"
        print(f"\n📄 詳細ログ: {log_file}")

        return {
            "success": True,
            "new_notifications": successful_notifications,
            "total_candidates": len(discoveries),
            "notifications": self.notifications
        }


def main():
    """メイン関数"""
    # コマンドライン引数からスコア閾値取得
    threshold = HIGH_SCORE_THRESHOLD
    if len(sys.argv) > 1:
        try:
            threshold = float(sys.argv[1])
        except ValueError:
            print(f"⚠️  無効なスコア閾値: {sys.argv[1]}")
            print(f"デフォルト値を使用: {HIGH_SCORE_THRESHOLD}")

    notifier = HighScoreNotifier(threshold=threshold)
    result = notifier.run()

    # 終了コード
    sys.exit(0 if result["success"] else 1)


if __name__ == "__main__":
    main()
