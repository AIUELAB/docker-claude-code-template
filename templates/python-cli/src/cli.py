#!/usr/bin/env python3
"""
CLIエントリーポイント

このファイルはコマンドラインインターフェースを定義します。
clickライブラリを使用して、サブコマンドを簡単に追加できます。
"""

import click
from rich.console import Console

from . import __version__

# Richコンソール（色付き出力用）
console = Console()


@click.group()
@click.version_option(version=__version__, prog_name="my-cli")
def main() -> None:
    """My CLI Application - テンプレートから生成されたCLIツール"""
    pass


@main.command()
@click.argument("name", default="World")
def hello(name: str) -> None:
    """挨拶を表示するサンプルコマンド

    NAME: 挨拶する相手の名前（デフォルト: World）
    """
    console.print(f"[green]Hello, {name}![/green]")


@main.command()
def info() -> None:
    """アプリケーション情報を表示"""
    console.print("[bold]My CLI Application[/bold]")
    console.print(f"Version: {__version__}")
    console.print("")
    console.print("[dim]このテンプレートをカスタマイズして、")
    console.print("独自のCLIツールを作成してください。[/dim]")


if __name__ == "__main__":
    main()
