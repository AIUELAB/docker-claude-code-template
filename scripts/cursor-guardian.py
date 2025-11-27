#!/usr/bin/env python3
"""
Cursor ガーディアン - クラッシュ防止リソースモニター

Cursorプロジェクトのリソース使用状況を監視し、クラッシュリスクを事前に検出します。
"""

import sys
import time
from pathlib import Path

import click
from rich.console import Console
from rich.live import Live
from rich.panel import Panel
from rich.table import Table
from rich.text import Text

# プロジェクトルートをPythonパスに追加
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

from src.resource_monitor import (
    CrashRiskEvaluator,
    LoadAnalyzer,
    ResourceMonitor,
    WarningSystem,
)

console = Console()


@click.group()
@click.version_option(version="1.0.0")
def cli():
    """Cursor ガーディアン - クラッシュ防止リソースモニター"""
    pass


@cli.command()
@click.option(
    "--interval",
    "-i",
    default=2.0,
    help="監視間隔（秒）",
    type=float,
)
@click.option(
    "--project-root",
    "-p",
    default=None,
    help="プロジェクトルートディレクトリ",
    type=click.Path(exists=True),
)
def monitor(interval: float, project_root: str):
    """リアルタイムリソース監視（デフォルト）"""
    console.print("[bold green]Cursor ガーディアン - リアルタイム監視を開始[/bold green]")
    console.print(f"監視間隔: {interval}秒\n")

    root = Path(project_root) if project_root else Path.cwd()
    resource_monitor = ResourceMonitor(root)
    analyzer = LoadAnalyzer()
    evaluator = CrashRiskEvaluator()

    def create_display(system_status, project_processes):
        """表示を作成"""
        # システムステータステーブル
        system_table = Table(title="システム状態", show_header=True)
        system_table.add_column("項目", style="cyan")
        system_table.add_column("値", style="yellow")

        system_table.add_row("CPU使用率", f"{system_status.cpu_percent:.1f}%")
        system_table.add_row("メモリ使用率", f"{system_status.memory_percent:.1f}%")
        system_table.add_row(
            "利用可能メモリ",
            f"{system_status.memory_available_mb:.1f}MB / {system_status.memory_total_mb:.1f}MB",
        )
        system_table.add_row("ディスク使用率", f"{system_status.disk_percent:.1f}%")
        system_table.add_row("プロセス数", str(system_status.process_count))

        # 負荷分析
        load_analysis = analyzer.analyze(system_status, project_processes)

        # リスク評価
        risk_eval = evaluator.evaluate(system_status, load_analysis)

        # リスクレベルに応じた色
        risk_colors = {
            "safe": "green",
            "caution": "yellow",
            "warning": "orange3",
            "critical": "red",
        }
        risk_color = risk_colors.get(risk_eval.risk_level, "white")

        # リスク評価テーブル
        risk_table = Table(title="クラッシュリスク評価", show_header=True)
        risk_table.add_column("項目", style="cyan")
        risk_table.add_column("値", style="yellow")

        risk_table.add_row(
            "リスクスコア",
            f"[{risk_color}]{risk_eval.risk_score:.2f}[/{risk_color}]",
        )
        risk_table.add_row(
            "リスクレベル",
            f"[{risk_color}]{risk_eval.risk_level.upper()}[/{risk_color}]",
        )

        # プロセステーブル
        process_table = Table(
            title=f"プロジェクト関連プロセス ({len(project_processes)}個)",
            show_header=True,
        )
        process_table.add_column("PID", style="cyan", width=8)
        process_table.add_column("名前", style="green", width=20)
        process_table.add_column("CPU%", style="yellow", width=8)
        process_table.add_column("メモリ%", style="yellow", width=8)
        process_table.add_column("メモリMB", style="yellow", width=10)
        process_table.add_column("状態", style="magenta", width=10)

        for proc in project_processes[:10]:  # 上位10件
            cpu_style = "red" if proc.cpu_percent > 50 else "yellow"
            mem_style = "red" if proc.memory_percent > 30 else "yellow"

            process_table.add_row(
                str(proc.pid),
                proc.name[:20],
                f"[{cpu_style}]{proc.cpu_percent:.1f}[/{cpu_style}]",
                f"[{mem_style}]{proc.memory_percent:.1f}[/{mem_style}]",
                f"{proc.memory_mb:.1f}",
                proc.status,
            )

        # 推奨事項
        recommendations_text = Text()
        for rec in risk_eval.recommendations:
            recommendations_text.append(f"• {rec}\n")

        # レイアウト
        return Panel.fit(
            f"{system_table}\n\n{risk_table}\n\n{process_table}\n\n"
            f"[bold cyan]推奨事項:[/bold cyan]\n{recommendations_text}",
            title=f"[bold]Cursor ガーディアン[/bold] - {time.strftime('%H:%M:%S')}",
            border_style=risk_color,
        )

    def callback(system_status, project_processes):
        """監視コールバック"""
        display = create_display(system_status, project_processes)
        return display

    try:
        with Live(console=console, refresh_per_second=1) as live:
            while True:
                system_status = resource_monitor.get_system_status()
                project_processes = resource_monitor.get_project_processes()
                display = callback(system_status, project_processes)
                live.update(display)
                time.sleep(interval)
    except KeyboardInterrupt:
        console.print("\n[yellow]監視を終了しました[/yellow]")


@cli.command()
@click.option(
    "--project-root",
    "-p",
    default=None,
    help="プロジェクトルートディレクトリ",
    type=click.Path(exists=True),
)
def check(project_root: str):
    """起動前安全性チェック"""
    console.print("[bold blue]Cursor 起動前チェックを実行中...[/bold blue]\n")

    root = Path(project_root) if project_root else Path.cwd()
    resource_monitor = ResourceMonitor(root)
    warning_system = WarningSystem()

    # システム状態取得
    system_status = resource_monitor.get_system_status()
    project_processes = resource_monitor.get_project_processes()

    # 安全性チェック
    safety_check = warning_system.check_safety(system_status, project_processes)

    # 結果表示
    if safety_check.is_safe:
        console.print("[bold green]✅ システムは安全です。Cursorを起動できます。[/bold green]\n")
    else:
        console.print("[bold red]⛔ 警告: システムが高負荷です。Cursorの起動は推奨されません。[/bold red]\n")

    # クリティカルな問題
    if safety_check.critical_issues:
        console.print("[bold red]クリティカルな問題:[/bold red]")
        for issue in safety_check.critical_issues:
            console.print(f"  {issue}")
        console.print()

    # 警告
    if safety_check.warnings:
        console.print("[bold yellow]警告:[/bold yellow]")
        for warning in safety_check.warnings:
            console.print(f"  {warning}")
        console.print()

    # 推奨事項
    recommendations = warning_system.get_optimization_recommendations(
        system_status, project_processes
    )
    if recommendations:
        console.print("[bold cyan]推奨事項:[/bold cyan]")
        for rec in recommendations:
            console.print(f"  {rec}")

    # 終了コード
    sys.exit(0 if safety_check.is_safe else 1)


@cli.command()
@click.option(
    "--project-root",
    "-p",
    default=None,
    help="プロジェクトルートディレクトリ",
    type=click.Path(exists=True),
)
def status(project_root: str):
    """詳細ステータス表示"""
    root = Path(project_root) if project_root else Path.cwd()
    resource_monitor = ResourceMonitor(root)
    analyzer = LoadAnalyzer()
    evaluator = CrashRiskEvaluator()

    # データ取得
    system_status = resource_monitor.get_system_status()
    project_processes = resource_monitor.get_project_processes()
    load_analysis = analyzer.analyze(system_status, project_processes)
    risk_eval = evaluator.evaluate(system_status, load_analysis)

    # システムステータス
    console.print("[bold cyan]システム状態:[/bold cyan]")
    console.print(f"  CPU使用率: {system_status.cpu_percent:.1f}%")
    console.print(f"  メモリ使用率: {system_status.memory_percent:.1f}%")
    console.print(
        f"  利用可能メモリ: {system_status.memory_available_mb:.1f}MB / "
        f"{system_status.memory_total_mb:.1f}MB"
    )
    console.print(f"  ディスク使用率: {system_status.disk_percent:.1f}%")
    console.print(f"  プロセス数: {system_status.process_count}\n")

    # プロジェクト負荷
    console.print("[bold cyan]プロジェクト負荷:[/bold cyan]")
    console.print(f"  プロセス数: {load_analysis.process_count}")
    console.print(f"  合計CPU使用率: {load_analysis.total_cpu:.1f}%")
    console.print(f"  合計メモリ使用率: {load_analysis.total_memory:.1f}%")
    console.print(f"  高CPU使用プロセス: {len(load_analysis.high_cpu_processes)}個")
    console.print(f"  高メモリ使用プロセス: {len(load_analysis.high_memory_processes)}個")
    console.print(f"  ゾンビプロセス: {load_analysis.zombie_count}個\n")

    # リスク評価
    risk_colors = {
        "safe": "green",
        "caution": "yellow",
        "warning": "orange3",
        "critical": "red",
    }
    risk_color = risk_colors.get(risk_eval.risk_level, "white")

    console.print("[bold cyan]リスク評価:[/bold cyan]")
    console.print(
        f"  リスクスコア: [{risk_color}]{risk_eval.risk_score:.2f}[/{risk_color}]"
    )
    console.print(
        f"  リスクレベル: [{risk_color}]{risk_eval.risk_level.upper()}[/{risk_color}]\n"
    )

    # 理由
    if risk_eval.reasons:
        console.print("[bold cyan]理由:[/bold cyan]")
        for reason in risk_eval.reasons:
            console.print(f"  • {reason}")
        console.print()

    # 推奨事項
    if risk_eval.recommendations:
        console.print("[bold cyan]推奨事項:[/bold cyan]")
        for rec in risk_eval.recommendations:
            console.print(f"  • {rec}")


@cli.command()
@click.option(
    "--project-root",
    "-p",
    default=None,
    help="プロジェクトルートディレクトリ",
    type=click.Path(exists=True),
)
def optimize(project_root: str):
    """最適化推奨アクション表示"""
    root = Path(project_root) if project_root else Path.cwd()
    resource_monitor = ResourceMonitor(root)
    warning_system = WarningSystem()

    # データ取得
    system_status = resource_monitor.get_system_status()
    project_processes = resource_monitor.get_project_processes()

    # 最適化推奨
    recommendations = warning_system.get_optimization_recommendations(
        system_status, project_processes
    )

    console.print("[bold cyan]最適化推奨アクション:[/bold cyan]\n")
    for rec in recommendations:
        console.print(f"  {rec}")

    # 停止推奨プロセス
    console.print("\n[bold cyan]停止推奨プロセス:[/bold cyan]\n")
    stoppable = warning_system.get_stoppable_processes(project_processes)

    if stoppable:
        table = Table(show_header=True)
        table.add_column("PID", style="cyan", width=8)
        table.add_column("名前", style="green", width=20)
        table.add_column("CPU%", style="yellow", width=8)
        table.add_column("メモリMB", style="yellow", width=10)
        table.add_column("理由", style="red", width=30)

        for proc, reason in stoppable[:10]:
            table.add_row(
                str(proc.pid),
                proc.name[:20],
                f"{proc.cpu_percent:.1f}",
                f"{proc.memory_mb:.1f}",
                reason,
            )

        console.print(table)
        console.print(
            "\n[yellow]注意: プロセスを停止する前に、作業内容を保存してください[/yellow]"
        )
    else:
        console.print("  [green]停止推奨プロセスはありません[/green]")


@cli.command()
@click.option(
    "--limit",
    "-n",
    default=10,
    help="表示件数",
    type=int,
)
def top(limit: int):
    """高負荷プロセスTOP表示"""
    resource_monitor = ResourceMonitor()

    console.print(f"[bold cyan]リソース使用量TOP {limit}プロセス:[/bold cyan]\n")

    top_processes = resource_monitor.get_top_processes(limit)

    table = Table(show_header=True)
    table.add_column("PID", style="cyan", width=8)
    table.add_column("名前", style="green", width=25)
    table.add_column("CPU%", style="yellow", width=8)
    table.add_column("メモリ%", style="yellow", width=8)
    table.add_column("メモリMB", style="yellow", width=10)
    table.add_column("状態", style="magenta", width=10)

    for proc in top_processes:
        cpu_style = "red" if proc.cpu_percent > 50 else "yellow"
        mem_style = "red" if proc.memory_percent > 30 else "yellow"

        table.add_row(
            str(proc.pid),
            proc.name[:25],
            f"[{cpu_style}]{proc.cpu_percent:.1f}[/{cpu_style}]",
            f"[{mem_style}]{proc.memory_percent:.1f}[/{mem_style}]",
            f"{proc.memory_mb:.1f}",
            proc.status,
        )

    console.print(table)


if __name__ == "__main__":
    cli()
