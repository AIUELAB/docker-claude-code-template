#!/usr/bin/env python3
"""
PDCA Guardian - Initial Rules Generator
初期ルールセットの生成（履歴不要版）
"""

import json
from pathlib import Path
from datetime import datetime

def generate_initial_rules():
    """初期ルールセットを生成"""

    rules = {
        "metadata": {
            "version": "1.1.0",
            "last_updated": datetime.now().isoformat(),
            "description": "Initial unified rules for PDCA Guardian",
            "total_rules": 15,
            "generator": "init_pdca_rules.py - Bootstrap with essential rules"
        },
        "categories": {
            "code_quality": {
                "name": "Code Quality",
                "description": "コード品質とベストプラクティス",
                "priority": "HIGH"
            },
            "security": {
                "name": "Security",
                "description": "セキュリティと機密情報保護",
                "priority": "CRITICAL"
            },
            "performance": {
                "name": "Performance",
                "description": "パフォーマンスとリソース効率",
                "priority": "MEDIUM"
            },
            "testing": {
                "name": "Testing",
                "description": "テストとQA",
                "priority": "HIGH"
            },
            "documentation": {
                "name": "Documentation",
                "description": "ドキュメントとコメント",
                "priority": "MEDIUM"
            }
        },
        "rules": {
            "RULE_001": {
                "rule_id": "RULE_001",
                "name": "ハードコードされた認証情報の検出",
                "description": "APIキー、パスワード、トークンなどの認証情報がコード内にハードコードされている",
                "category": "security",
                "priority": "CRITICAL",
                "severity": "CRITICAL",
                "status": "active",
                "version": "1.0.0",
                "created_at": datetime.now().isoformat(),
                "updated_at": datetime.now().isoformat(),
                "source_file": "init_pdca_rules.py",
                "check_function": "check_hardcoded_credentials",
                "violation_type": "SECURITY_VIOLATION",
                "validation_logic": r"(api_key|password|token|secret)\s*=\s*['\"][^'\"]+['\"]",
                "tags": ["security", "credentials", "hardcoded"],
                "implementation": {
                    "pattern": r"(api_key|password|token|secret)\s*=\s*['\"][^'\"]+['\"]",
                    "suggestion": "環境変数または.envファイルを使用してください",
                    "auto_fix": False
                }
            },
            "RULE_002": {
                "id": "RULE_002",
                "category": "code_quality",
                "severity": "HIGH",
                "title": "TODO/FIXME/HACKコメントの残留",
                "description": "未解決のTODO、FIXME、HACKコメントが残っている",
                "pattern": r"(TODO|FIXME|HACK|XXX):",
                "suggestion": "Issue/タスクとして追跡し、計画的に対応してください",
                "auto_fix": False
            },
            "RULE_003": {
                "id": "RULE_003",
                "category": "code_quality",
                "severity": "MEDIUM",
                "title": "print/console.logデバッグコードの残留",
                "description": "デバッグ用のprint/console.log文が残っている",
                "pattern": r"(print\(|console\.log\()",
                "suggestion": "適切なロガーを使用するか、削除してください",
                "auto_fix": False
            },
            "RULE_004": {
                "id": "RULE_004",
                "category": "security",
                "severity": "HIGH",
                "title": "SQL文の直接構築",
                "description": "SQLインジェクションの危険性がある文字列連結でのSQL構築",
                "pattern": r"(execute|query)\s*\(\s*['\"].*?\+",
                "suggestion": "パラメータ化クエリまたはORMを使用してください",
                "auto_fix": False
            },
            "RULE_005": {
                "id": "RULE_005",
                "category": "testing",
                "severity": "HIGH",
                "title": "テストのスキップ",
                "description": "テストがスキップまたはコメントアウトされている",
                "pattern": r"(@skip|@pytest\.mark\.skip|xit\(|xdescribe\()",
                "suggestion": "失敗するテストは修正し、スキップを避けてください",
                "auto_fix": False
            },
            "RULE_006": {
                "id": "RULE_006",
                "category": "code_quality",
                "severity": "LOW",
                "title": "マジックナンバーの使用",
                "description": "意味が不明な数値リテラルが使用されている",
                "pattern": r"(?<![\w.])[0-9]{3,}(?![\w.])",
                "suggestion": "定数として定義し、意味のある名前を付けてください",
                "auto_fix": False
            },
            "RULE_007": {
                "id": "RULE_007",
                "category": "performance",
                "severity": "MEDIUM",
                "title": "同期的なI/O処理",
                "description": "ブロッキングI/Oが非同期コンテキストで使用されている",
                "pattern": r"(?:requests\.get|open\(|read\()",
                "suggestion": "async/awaitまたは非同期ライブラリを使用してください",
                "auto_fix": False
            },
            "RULE_008": {
                "id": "RULE_008",
                "category": "code_quality",
                "severity": "MEDIUM",
                "title": "長すぎる関数",
                "description": "関数が50行を超えている（複雑度が高い可能性）",
                "pattern": None,  # AST解析が必要
                "suggestion": "小さな関数に分割してください",
                "auto_fix": False
            },
            "RULE_009": {
                "id": "RULE_009",
                "category": "documentation",
                "severity": "LOW",
                "title": "Docstringの欠如",
                "description": "公開関数/クラスにdocstringがない",
                "pattern": None,  # AST解析が必要
                "suggestion": "関数/クラスの目的、引数、戻り値を文書化してください",
                "auto_fix": False
            },
            "RULE_010": {
                "id": "RULE_010",
                "category": "security",
                "severity": "HIGH",
                "title": "eval/exec使用の検出",
                "description": "危険なeval/exec関数が使用されている",
                "pattern": r"(eval|exec)\s*\(",
                "suggestion": "より安全な代替手段を使用してください",
                "auto_fix": False
            },
            "RULE_011": {
                "id": "RULE_011",
                "category": "code_quality",
                "severity": "MEDIUM",
                "title": "未使用のimport",
                "description": "インポートされているが使用されていないモジュール",
                "pattern": None,  # 静的解析ツールが必要
                "suggestion": "未使用のimportを削除してください",
                "auto_fix": True
            },
            "RULE_012": {
                "id": "RULE_012",
                "category": "performance",
                "severity": "LOW",
                "title": "N+1クエリ問題",
                "description": "ループ内でのデータベースクエリ実行",
                "pattern": r"for\s+.*?:\s*(?:.*\n\s*)*.*?\.(get|filter|query)\(",
                "suggestion": "バルククエリまたはプリフェッチを使用してください",
                "auto_fix": False
            },
            "RULE_013": {
                "id": "RULE_013",
                "category": "code_quality",
                "severity": "MEDIUM",
                "title": "過度に広いexcept句",
                "description": "すべての例外を無差別にキャッチしている",
                "pattern": r"except\s*:",
                "suggestion": "特定の例外型をキャッチしてください",
                "auto_fix": False
            },
            "RULE_014": {
                "id": "RULE_014",
                "category": "security",
                "severity": "MEDIUM",
                "title": "機密情報のログ出力",
                "description": "パスワードやトークンなどがログに出力される可能性",
                "pattern": r"(log|print).*?(password|token|secret|key)",
                "suggestion": "機密情報をマスクまたは除外してください",
                "auto_fix": False
            },
            "RULE_015": {
                "id": "RULE_015",
                "category": "testing",
                "severity": "MEDIUM",
                "title": "アサーションのないテスト",
                "description": "テスト関数にアサーションが含まれていない",
                "pattern": r"def\s+test_.*?\(.*?\):\s*(?:.*\n\s*)*?(?!.*assert)",
                "suggestion": "適切なアサーションを追加してください",
                "auto_fix": False
            }
        },
        "deprecated_rules": {}
    }

    return rules


def main():
    """メイン処理"""
    # unified_rules.jsonを生成
    rules = generate_initial_rules()

    output_path = Path("unified_rules.json")

    with output_path.open("w", encoding="utf-8") as f:
        json.dump(rules, f, indent=2, ensure_ascii=False)

    print(f"✅ 初期ルールセットを生成しました: {output_path}")
    print(f"   - ルール数: {rules['metadata']['total_rules']}")
    print(f"   - カテゴリ数: {len(rules['categories'])}")

    # .pdca/rules.json も同期
    pdca_rules_path = Path(".pdca/rules.json")
    pdca_rules_path.parent.mkdir(exist_ok=True)

    with pdca_rules_path.open("w", encoding="utf-8") as f:
        json.dump(rules, f, indent=2, ensure_ascii=False)

    print(f"✅ .pdca/rules.json も同期しました")


if __name__ == "__main__":
    main()
