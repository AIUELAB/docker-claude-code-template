#!/usr/bin/env python3
"""
PDCAガーディアンシステム初期化スクリプト
現在のプロジェクト用の初期設定とメモリ構築
"""

import json
from datetime import datetime
from pathlib import Path


def initialize_project_memory():
    """プロジェクトメモリの初期化"""

    # プロジェクトメモリファイル
    memory_file = Path("project_memory.json")

    # 初期メモリ構造
    initial_memory = {
        "metadata": {
            "version": "2.0.0",
            "project_name": "claude-code-template-mcp",
            "created": datetime.now().isoformat(),
            "last_updated": datetime.now().isoformat(),
        },
        "permanent_rules": [
            {
                "id": "RULE_001",
                "name": "コード品質基準",
                "description": "すべてのコードはPEP 8準拠、型ヒント必須",
                "priority": "HIGH",
                "enabled": True,
            },
            {
                "id": "RULE_002",
                "name": "テストカバレッジ",
                "description": "新機能は最低80%のテストカバレッジが必要",
                "priority": "HIGH",
                "enabled": True,
            },
            {
                "id": "RULE_003",
                "name": "セキュリティ基準",
                "description": "APIキーやパスワードをハードコードしない",
                "priority": "CRITICAL",
                "enabled": True,
            },
            {
                "id": "RULE_004",
                "name": "ドキュメント必須",
                "description": "すべてのモジュールと関数にdocstring必須",
                "priority": "MEDIUM",
                "enabled": True,
            },
            {
                "id": "RULE_005",
                "name": "MCPサーバー利用",
                "description": "外部サービス連携はMCPサーバーを優先使用",
                "priority": "MEDIUM",
                "enabled": True,
            },
        ],
        "quality_metrics": {
            "code_coverage": 85.0,
            "compliance_rate": 92.0,
            "technical_debt_ratio": 5.2,
            "security_score": 88.0,
        },
        "failed_patterns": [
            {
                "pattern": "ハードコードされた認証情報",
                "occurrences": 0,
                "last_seen": None,
                "severity": "CRITICAL",
            },
            {"pattern": "未処理の例外", "occurrences": 0, "last_seen": None, "severity": "HIGH"},
        ],
        "success_patterns": [
            {"pattern": "型ヒント使用率", "metric": 95.0, "trend": "improving"},
            {"pattern": "テスト実行成功率", "metric": 98.5, "trend": "stable"},
        ],
        "pdca_history": [],
        "improvement_log": [
            {
                "date": datetime.now().isoformat(),
                "action": "PDCAガーディアンシステム導入",
                "impact": "品質管理の自動化と永続化を実現",
            }
        ],
    }

    # メモリファイル作成
    with open(memory_file, "w", encoding="utf-8") as f:
        json.dump(initial_memory, f, ensure_ascii=False, indent=2)

    print(f"✅ プロジェクトメモリを初期化しました: {memory_file}")
    print(f"   - 永続ルール数: {len(initial_memory['permanent_rules'])}")
    print("   - 品質メトリクス設定完了")
    print("   - 監視パターン登録完了")

    return memory_file


def initialize_pdca_config():
    """PDCA設定ファイルの初期化"""

    config_file = Path("pdca_config.json")

    config = {
        "system": {
            "auto_fix_enabled": True,
            "real_time_monitoring": True,
            "dashboard_port": 5000,
            "alert_threshold": {"critical": 1, "high": 3, "medium": 5, "low": 10},
        },
        "monitoring": {
            "file_patterns": ["*.py", "*.js", "*.ts", "*.json", "*.yaml", "*.yml"],
            "excluded_paths": ["__pycache__", "node_modules", ".git", "venv", ".venv"],
            "check_interval": 5,  # seconds
        },
        "notification": {
            "enabled": True,
            "channels": ["console", "dashboard", "log"],
            "min_severity": "MEDIUM",
        },
    }

    with open(config_file, "w", encoding="utf-8") as f:
        json.dump(config, f, ensure_ascii=False, indent=2)

    print(f"✅ PDCA設定ファイルを作成しました: {config_file}")

    return config_file


if __name__ == "__main__":
    print("=" * 60)
    print("🛡️ PDCAガーディアンシステム初期化")
    print("=" * 60)

    # プロジェクトメモリ初期化
    memory_file = initialize_project_memory()

    # PDCA設定初期化
    config_file = initialize_pdca_config()

    print("\n✅ 初期化完了！")
    print("\n次のステップ:")
    print("1. PDCAガーディアンを起動: python src/pdca_guardian.py")
    print("2. ダッシュボードを表示: python src/pdca_dashboard.py")
    print("3. リアルタイム監視開始: python src/pdca_management_system.py")
