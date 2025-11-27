"""
プロジェクト環境管理システム (Project Environment Manager)

目的: プロジェクト固有の環境変数を管理し、他プロジェクトの環境汚染を防止
対応: RC-5.4 プロジェクト分離メカニズムの欠如（環境変数分離）
"""

import os
from pathlib import Path

try:
    from .project_identity import ProjectIdentity
except ImportError:
    from project_identity import ProjectIdentity


class ProjectEnvironment:
    """プロジェクト固有の環境変数管理"""

    def __init__(self, project_root: Path) -> None:
        self.identity = ProjectIdentity(project_root)
        self.namespace = self.identity.get_namespace()
        self.project_root = self.identity.project_root

    def setup_environment(self) -> dict[str, str]:
        """プロジェクト固有の環境変数をセットアップ

        Returns:
            Dict[str, str]: セットアップされた環境変数辞書
        """
        env = os.environ.copy()

        # プロジェクト識別
        env[f"{self.namespace.upper()}_PROJECT_ID"] = self.identity.get_or_create_id()
        env["PROJECT_ID"] = self.identity.get_or_create_id()
        env["PROJECT_ROOT"] = str(self.project_root)
        env["PROJECT_NAMESPACE"] = self.namespace
        env["PROJECT_NAME"] = self.identity.project_root.name

        # プロジェクト固有のパス
        env["PYTHONPATH"] = self._get_python_path()
        env["PATH"] = self._get_path()

        # プロジェクト固有のディレクトリ
        env["CACHE_DIR"] = str(self.project_root / f".cache_{self.namespace}")
        env["LOG_DIR"] = str(self.project_root / "logs" / self.namespace)
        env["PID_DIR"] = str(self.project_root / ".pids" / self.namespace)
        env["TMP_DIR"] = str(self.project_root / ".tmp" / self.namespace)

        # ポート設定
        config = self.identity.get_config()
        env["PORT_BASE"] = str(config["port_base"])

        print(f"✅ 環境変数セットアップ完了: {self.namespace}")
        return env

    def _get_python_path(self) -> str:
        """プロジェクト固有のPYTHONPATH

        Returns:
            str: PYTHONPATH文字列
        """
        project_src = str(self.project_root / "src")
        # システムのPYTHONPATHは保持（必要な標準ライブラリへのアクセスのため）
        system_pythonpath = os.environ.get("PYTHONPATH", "")

        if system_pythonpath:
            # プロジェクトのsrcを最優先に
            return f"{project_src}:{system_pythonpath}"
        return project_src

    def _get_path(self) -> str:
        """プロジェクト固有のPATH

        Returns:
            str: PATH文字列
        """
        project_bin = str(self.project_root / "scripts")
        project_local_bin = str(self.project_root / ".local" / "bin")
        system_path = os.environ.get("PATH", "")

        # プロジェクトのbinを最優先に
        return f"{project_bin}:{project_local_bin}:{system_path}"

    def isolate_from_other_projects(self) -> None:
        """他プロジェクトの環境変数をクリーンアップ

        警告: 実行中の環境変数を直接変更するため、慎重に使用
        """
        # 他のプロジェクトnamespaceの環境変数を削除
        current_namespace_prefix = f"{self.namespace.upper()}_"

        for key in list(os.environ.keys()):
            # 他プロジェクトのnamespace環境変数を検出
            if "_PROJECT_ID" in key and not key.startswith(current_namespace_prefix):
                print(f"🧹 環境変数削除: {key}")
                del os.environ[key]

    def apply_to_current_process(self) -> None:
        """現在のプロセスに環境変数を適用

        警告: os.environを直接変更するため、慎重に使用
        """
        env = self.setup_environment()

        # 現在のプロセスの環境変数を更新
        for key, value in env.items():
            os.environ[key] = value

        # 他プロジェクトの環境変数をクリーンアップ
        self.isolate_from_other_projects()

        print(f"✅ 環境変数を現在のプロセスに適用: {self.namespace}")

    def get_summary(self) -> str:
        """環境変数のサマリーを返す

        Returns:
            str: 整形されたサマリー文字列
        """
        config = self.identity.get_config()
        env = self.setup_environment()

        return f"""
🌍 プロジェクト環境変数サマリー
{'='*60}
プロジェクト: {config['project_name']}
Namespace: {self.namespace}

📍 パス:
  PROJECT_ROOT: {env['PROJECT_ROOT']}
  PYTHONPATH: {env['PYTHONPATH'][:100]}...
  PATH: {env['PATH'][:100]}...

📂 ディレクトリ:
  CACHE_DIR: {env['CACHE_DIR']}
  LOG_DIR: {env['LOG_DIR']}
  PID_DIR: {env['PID_DIR']}
  TMP_DIR: {env['TMP_DIR']}

🔌 ポート:
  PORT_BASE: {env['PORT_BASE']}

🆔 識別子:
  PROJECT_ID: {env['PROJECT_ID']}
  PROJECT_NAMESPACE: {env['PROJECT_NAMESPACE']}
{'='*60}
"""

    def validate(self) -> bool:
        """環境変数の整合性を検証

        Returns:
            bool: 検証成功時True
        """
        try:
            env = self.setup_environment()

            # 必須環境変数のチェック
            required_keys = [
                "PROJECT_ID",
                "PROJECT_ROOT",
                "PROJECT_NAMESPACE",
                "PYTHONPATH",
                "PATH",
                "CACHE_DIR",
                "LOG_DIR",
                "PID_DIR",
            ]

            for key in required_keys:
                if key not in env:
                    print(f"❌ 必須環境変数が存在しません: {key}")
                    return False

            # ディレクトリの存在確認（自動作成）
            for key in ["CACHE_DIR", "LOG_DIR", "PID_DIR", "TMP_DIR"]:
                dir_path = Path(env[key])
                if not dir_path.exists():
                    print(f"📁 ディレクトリ作成: {dir_path}")
                    dir_path.mkdir(parents=True, exist_ok=True)

            print(f"✅ 環境変数検証成功: {self.namespace}")
            return True

        except Exception as e:
            print(f"❌ 環境変数検証エラー: {e}")
            return False


def main() -> None:
    """CLIテスト用エントリーポイント"""
    import sys

    if len(sys.argv) < 2:
        print("Usage: python3 src/project_environment.py <project_root>")
        sys.exit(1)

    project_root = Path(sys.argv[1])
    env_manager = ProjectEnvironment(project_root)

    # サマリー表示
    print(env_manager.get_summary())

    # 検証
    if env_manager.validate():
        print("\n✅ プロジェクト環境管理システム: 正常動作")
    else:
        print("\n❌ プロジェクト環境管理システム: エラー")
        sys.exit(1)


if __name__ == "__main__":
    main()
