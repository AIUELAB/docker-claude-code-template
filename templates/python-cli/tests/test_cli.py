"""CLIのテスト"""

from click.testing import CliRunner

from src.cli import main


def test_hello_default():
    """helloコマンドのデフォルト動作をテスト"""
    runner = CliRunner()
    result = runner.invoke(main, ["hello"])
    assert result.exit_code == 0
    assert "Hello, World!" in result.output


def test_hello_with_name():
    """helloコマンドに名前を指定した場合をテスト"""
    runner = CliRunner()
    result = runner.invoke(main, ["hello", "Python"])
    assert result.exit_code == 0
    assert "Hello, Python!" in result.output


def test_info():
    """infoコマンドをテスト"""
    runner = CliRunner()
    result = runner.invoke(main, ["info"])
    assert result.exit_code == 0
    assert "My CLI Application" in result.output


def test_version():
    """バージョン表示をテスト"""
    runner = CliRunner()
    result = runner.invoke(main, ["--version"])
    assert result.exit_code == 0
    assert "0.1.0" in result.output
