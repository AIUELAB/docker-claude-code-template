# Claude Code プロジェクト指示書 - Python CLI

## 言語設定
**日本語で応答してください。**

## プロジェクト概要

- **タイプ**: Python CLIアプリケーション
- **Python**: 3.11+
- **主要ライブラリ**: Click, Rich

## ディレクトリ構造

```
src/           # ソースコード
tests/         # テスト
scripts/       # ユーティリティスクリプト
```

## 開発コマンド

```bash
# セットアップ
./scripts/setup.sh --dev

# テスト
pytest

# リント
ruff check src tests

# フォーマット
ruff format src tests
```

## コーディング規約

- PEP 8準拠
- 型ヒント必須
- docstring必須（日本語OK）
- テストカバレッジ80%以上を目標

## 注意事項

- コミット前にテストを実行
- 新機能にはテストを追加
- CLIコマンド追加時は `src/cli.py` を編集
