#!/usr/bin/env python3
"""
Codex MCP サーバー使用例

このスクリプトは、Codex MCPサーバーを使用する様々な例を示します。
Claudeから呼び出すことを想定していますが、直接実行も可能です。
"""

import subprocess
import json
import os
from typing import Dict, Any, Optional


class CodexMCPExamples:
    """Codex MCPサーバーの使用例を提供するクラス"""

    def __init__(self):
        self.codex_command = "codex"

    def execute_codex_command(self, prompt: str, profile: str = "default") -> Dict[str, Any]:
        """
        Codexコマンドを実行

        Args:
            prompt: 実行するプロンプト
            profile: 使用するプロファイル（default/safe/powerful）

        Returns:
            実行結果の辞書
        """
        cmd = [
            self.codex_command,
            "exec",
            "--full-auto",
            "--profile", profile,
            prompt
        ]

        try:
            result = subprocess.run(
                cmd,
                capture_output=True,
                text=True,
                timeout=60
            )

            return {
                "success": result.returncode == 0,
                "output": result.stdout,
                "error": result.stderr
            }
        except subprocess.TimeoutExpired:
            return {
                "success": False,
                "output": "",
                "error": "Command timed out after 60 seconds"
            }
        except Exception as e:
            return {
                "success": False,
                "output": "",
                "error": str(e)
            }

    def example_create_function(self) -> None:
        """例1: 関数の作成"""
        print("=== 例1: メールバリデーション関数の作成 ===")

        prompt = """
        Create a Python function that:
        1. Validates email addresses
        2. Checks for common patterns
        3. Returns True/False with reason
        Include docstring and type hints
        """

        result = self.execute_codex_command(prompt)
        if result["success"]:
            print("✅ 成功:")
            print(result["output"])
        else:
            print("❌ エラー:")
            print(result["error"])

    def example_refactor_code(self) -> None:
        """例2: コードのリファクタリング"""
        print("\n=== 例2: コードのリファクタリング ===")

        # サンプルコードを作成
        sample_code = '''
def calculate(x, y, operation):
    if operation == "add":
        return x + y
    elif operation == "subtract":
        return x - y
    elif operation == "multiply":
        return x * y
    elif operation == "divide":
        if y != 0:
            return x / y
        else:
            return None
'''

        with open("/tmp/sample_calculator.py", "w") as f:
            f.write(sample_code)

        prompt = f"""
        Refactor the code in /tmp/sample_calculator.py:
        1. Use match-case statement (Python 3.10+)
        2. Add type hints
        3. Add error handling
        4. Add docstring
        """

        result = self.execute_codex_command(prompt, profile="safe")
        if result["success"]:
            print("✅ リファクタリング成功")
        else:
            print("❌ エラー:", result["error"])

    def example_generate_tests(self) -> None:
        """例3: テストケースの生成"""
        print("\n=== 例3: テストケースの生成 ===")

        prompt = """
        Generate pytest test cases for a Calculator class with:
        - add, subtract, multiply, divide methods
        - Edge cases (division by zero, overflow)
        - Parametrized tests
        - Fixtures for setup
        """

        result = self.execute_codex_command(prompt)
        if result["success"]:
            print("✅ テスト生成成功")
        else:
            print("❌ エラー:", result["error"])

    def example_code_review(self) -> None:
        """例4: コードレビュー"""
        print("\n=== 例4: コードレビュー ===")

        # レビュー対象のコードを作成
        code_to_review = '''
def process_data(data):
    result = []
    for i in range(len(data)):
        if data[i] > 0:
            result.append(data[i] * 2)
    return result

def save_to_file(filename, content):
    f = open(filename, 'w')
    f.write(content)
    f.close()
'''

        with open("/tmp/code_to_review.py", "w") as f:
            f.write(code_to_review)

        prompt = """
        Review the code in /tmp/code_to_review.py:
        - Check for best practices
        - Identify potential bugs
        - Suggest performance improvements
        - Check error handling
        """

        result = self.execute_codex_command(prompt, profile="safe")
        if result["success"]:
            print("✅ レビュー完了")
        else:
            print("❌ エラー:", result["error"])

    def example_documentation(self) -> None:
        """例5: ドキュメント生成"""
        print("\n=== 例5: ドキュメント生成 ===")

        prompt = """
        Create comprehensive documentation for a REST API with:
        - OpenAPI/Swagger specification
        - Authentication endpoints
        - CRUD operations for User model
        - Error response formats
        - Rate limiting information
        """

        result = self.execute_codex_command(prompt, profile="safe")
        if result["success"]:
            print("✅ ドキュメント生成成功")
        else:
            print("❌ エラー:", result["error"])


def main():
    """メイン関数"""
    print("Codex MCP サーバー使用例\n")
    print("=" * 50)

    examples = CodexMCPExamples()

    # 各例を実行
    try:
        # 注：実際の実行はCodexがインストールされ、
        # APIキーが設定されている環境でのみ動作します

        print("\n📝 これらの例はCodexの使用方法を示しています。")
        print("実際に実行するには、以下が必要です：")
        print("1. Codex CLIのインストール: npm install -g @openai/codex")
        print("2. OpenAI APIキーの設定: ~/.codex/config.toml")
        print("3. Claudeの再起動")

        print("\n使用可能な例：")
        print("1. example_create_function() - 関数の作成")
        print("2. example_refactor_code() - コードのリファクタリング")
        print("3. example_generate_tests() - テストケースの生成")
        print("4. example_code_review() - コードレビュー")
        print("5. example_documentation() - ドキュメント生成")

        # デモンストレーション用の出力
        print("\n" + "=" * 50)
        print("デモンストレーション：Codexコマンドの構造")
        print("=" * 50)

        demo_commands = [
            'codex exec --full-auto "Create a Python hello world"',
            'codex exec --profile safe "Review my code"',
            'codex exec --profile powerful "Refactor to use async"',
            'codex resume --last',
            'codex mcp list'
        ]

        for cmd in demo_commands:
            print(f"\n$ {cmd}")

    except Exception as e:
        print(f"\n❌ エラー: {e}")
        print("Codexがインストールされているか確認してください。")


if __name__ == "__main__":
    main()