#!/usr/bin/env python3
"""
PDCA Guardian - Initial Rules Generator V2
Rule クラススキーマ完全対応版
"""

import json
from pathlib import Path
from datetime import datetime

def create_rule(rule_id, name, description, category, priority, severity,
                pattern=None, suggestion=None, auto_fix=False):
    """Ruleクラススキーマに完全対応したルールを生成"""
    now = datetime.now().isoformat()
    return {
        "rule_id": rule_id,
        "name": name,
        "description": description,
        "category": category,
        "priority": priority,
        "severity": severity,
        "status": "active",
        "version": "1.0.0",
        "created_at": now,
        "updated_at": now,
        "source_file": "init_pdca_rules_v2.py",
        "check_function": f"check_{rule_id.lower()}",
        "violation_type": f"{category.upper()}_VIOLATION",
        "validation_logic": pattern if pattern else "AST解析が必要",
        "tags": [category],
        "implementation": {
            "pattern": pattern,
            "suggestion": suggestion,
            "auto_fix": auto_fix
        }
    }

def generate_initial_rules():
    """初期ルールセットを生成"""

    rules_list = [
        ("RULE_001", "ハードコードされた認証情報の検出",
         "APIキー、パスワード、トークンなどの認証情報がコード内にハードコードされている",
         "security", "CRITICAL", "CRITICAL",
         r"(api_key|password|token|secret)\s*=\s*['\"][^'\"]+['\"]",
         "環境変数または.envファイルを使用してください", False),

        ("RULE_002", "TODO/FIXME/HACKコメントの残留",
         "未解決のTODO、FIXME、HACKコメントが残っている",
         "code_quality", "HIGH", "HIGH",
         r"(TODO|FIXME|HACK|XXX):",
         "Issue/タスクとして追跡し、計画的に対応してください", False),

        ("RULE_003", "print/console.logデバッグコードの残留",
         "デバッグ用のprint/console.log文が残っている",
         "code_quality", "MEDIUM", "MEDIUM",
         r"(print\(|console\.log\()",
         "適切なロガーを使用するか、削除してください", False),

        ("RULE_004", "SQL文の直接構築",
         "SQLインジェクションの危険性がある文字列連結でのSQL構築",
         "security", "HIGH", "HIGH",
         r"(execute|query)\s*\(\s*['\"].*?\+",
         "パラメータ化クエリまたはORMを使用してください", False),

        ("RULE_005", "テストのスキップ",
         "テストがスキップまたはコメントアウトされている",
         "testing", "HIGH", "HIGH",
         r"(@skip|@pytest\.mark\.skip|xit\(|xdescribe\()",
         "失敗するテストは修正し、スキップを避けてください", False),

        ("RULE_006", "マジックナンバーの使用",
         "意味が不明な数値リテラルが使用されている",
         "code_quality", "LOW", "LOW",
         r"(?<![\w.])[0-9]{3,}(?![\w.])",
         "定数として定義し、意味のある名前を付けてください", False),

        ("RULE_007", "同期的なI/O処理",
         "ブロッキングI/Oが非同期コンテキストで使用されている",
         "performance", "MEDIUM", "MEDIUM",
         r"(?:requests\.get|open\(|read\()",
         "async/awaitまたは非同期ライブラリを使用してください", False),

        ("RULE_008", "長すぎる関数",
         "関数が50行を超えている（複雑度が高い可能性）",
         "code_quality", "MEDIUM", "MEDIUM",
         None,
         "小さな関数に分割してください", False),

        ("RULE_009", "Docstringの欠如",
         "公開関数/クラスにdocstringがない",
         "documentation", "LOW", "LOW",
         None,
         "関数/クラスの目的、引数、戻り値を文書化してください", False),

        ("RULE_010", "eval/exec使用の検出",
         "危険なeval/exec関数が使用されている",
         "security", "HIGH", "HIGH",
         r"(eval|exec)\s*\(",
         "より安全な代替手段を使用してください", False),

        ("RULE_011", "未使用のimport",
         "インポートされているが使用されていないモジュール",
         "code_quality", "MEDIUM", "MEDIUM",
         None,
         "未使用のimportを削除してください", True),

        ("RULE_012", "N+1クエリ問題",
         "ループ内でのデータベースクエリ実行",
         "performance", "LOW", "LOW",
         r"for\s+.*?:\s*(?:.*\n\s*)*.*?\.(get|filter|query)\(",
         "バルククエリまたはプリフェッチを使用してください", False),

        ("RULE_013", "過度に広いexcept句",
         "すべての例外を無差別にキャッチしている",
         "code_quality", "MEDIUM", "MEDIUM",
         r"except\s*:",
         "特定の例外型をキャッチしてください", False),

        ("RULE_014", "機密情報のログ出力",
         "パスワードやトークンなどがログに出力される可能性",
         "security", "MEDIUM", "MEDIUM",
         r"(log|print).*?(password|token|secret|key)",
         "機密情報をマスクまたは除外してください", False),

        ("RULE_015", "アサーションのないテスト",
         "テスト関数にアサーションが含まれていない",
         "testing", "MEDIUM", "MEDIUM",
         r"def\s+test_.*?\(.*?\):\s*(?:.*\n\s*)*?(?!.*assert)",
         "適切なアサーションを追加してください", False),
    ]

    rules = {
        "metadata": {
            "version": "2.0.0",
            "last_updated": datetime.now().isoformat(),
            "description": "Initial unified rules for PDCA Guardian (Rule class compatible)",
            "total_rules": len(rules_list),
            "generator": "init_pdca_rules_v2.py - Full Rule class schema compliance"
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
        "rules": {},
        "deprecated_rules": {}
    }

    # ルールを生成
    for rule_data in rules_list:
        rule = create_rule(*rule_data)
        rules["rules"][rule["rule_id"]] = rule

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
    print(f"   - バージョン: {rules['metadata']['version']}")

    # .pdca/rules.json も同期
    pdca_rules_path = Path(".pdca/rules.json")
    pdca_rules_path.parent.mkdir(exist_ok=True)

    with pdca_rules_path.open("w", encoding="utf-8") as f:
        json.dump(rules, f, indent=2, ensure_ascii=False)

    print(f"✅ .pdca/rules.json も同期しました")


if __name__ == "__main__":
    main()
