# Python CLI Template

Python CLIアプリケーションのテンプレートです。

## 特徴

- **Click** - コマンドライン引数の処理
- **Rich** - 色付きの美しい出力
- **pytest** - テストフレームワーク
- **Ruff** - 高速なリンター/フォーマッター

## クイックスタート

```bash
# 1. セットアップ
./scripts/setup.sh --dev

# 2. 仮想環境を有効化
source venv/bin/activate

# 3. CLIを実行
my-cli --help
my-cli hello
my-cli info
```

## ディレクトリ構造

```
python-cli/
├── src/
│   ├── __init__.py    # パッケージ初期化
│   ├── cli.py         # CLIエントリーポイント
│   └── main.py        # メイン処理
├── tests/
│   └── test_cli.py    # テスト
├── scripts/
│   └── setup.sh       # セットアップスクリプト
├── pyproject.toml     # プロジェクト設定
└── README.md          # このファイル
```

## 開発

```bash
# テスト実行
pytest

# リント
ruff check src tests

# フォーマット
ruff format src tests
```

## カスタマイズ

1. `pyproject.toml` でプロジェクト名を変更
2. `src/cli.py` にコマンドを追加
3. `tests/` にテストを追加

## ライセンス

MIT
