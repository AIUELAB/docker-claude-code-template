"""
リソース名前空間分離システム (Resource Isolator)

目的: プロジェクトリソース（キャッシュ、ログ、PID）の完全分離
対応: RC-5.4 プロジェクト分離メカニズムの欠如（リソース分離）
"""

import json
from datetime import datetime
from pathlib import Path

try:
    from .project_identity import ProjectIdentity
except ImportError:
    from project_identity import ProjectIdentity


class ResourceIsolator:
    """プロジェクトリソースの完全分離"""

    def __init__(self, project_root: Path) -> None:
        self.identity = ProjectIdentity(project_root)
        self.namespace = self.identity.get_namespace()
        self.project_root = self.identity.project_root

    def get_cache_dir(self) -> Path:
        """プロジェクト固有のキャッシュディレクトリ

        Returns:
            Path: キャッシュディレクトリパス
        """
        cache_dir = self.project_root / f".cache_{self.namespace}"
        cache_dir.mkdir(parents=True, exist_ok=True)
        return cache_dir

    def get_log_dir(self) -> Path:
        """プロジェクト固有のログディレクトリ

        Returns:
            Path: ログディレクトリパス
        """
        log_dir = self.project_root / "logs" / self.namespace
        log_dir.mkdir(parents=True, exist_ok=True)
        return log_dir

    def get_log_file(self, service_name: str) -> Path:
        """プロジェクト固有のログファイル

        Args:
            service_name (str): サービス名

        Returns:
            Path: ログファイルパス
        """
        log_dir = self.get_log_dir()
        return log_dir / f"{service_name}.log"

    def get_pid_dir(self) -> Path:
        """プロジェクト固有のPIDディレクトリ

        Returns:
            Path: PIDディレクトリパス
        """
        pid_dir = self.project_root / ".pids" / self.namespace
        pid_dir.mkdir(parents=True, exist_ok=True)
        return pid_dir

    def get_pid_file(self, service_name: str) -> Path:
        """プロジェクト固有のPIDファイル

        Args:
            service_name (str): サービス名

        Returns:
            Path: PIDファイルパス
        """
        pid_dir = self.get_pid_dir()
        return pid_dir / f"{service_name}.json"

    def get_tmp_dir(self) -> Path:
        """プロジェクト固有の一時ディレクトリ

        Returns:
            Path: 一時ディレクトリパス
        """
        tmp_dir = self.project_root / ".tmp" / self.namespace
        tmp_dir.mkdir(parents=True, exist_ok=True)
        return tmp_dir

    def cleanup_stale_resources(self) -> None:
        """古いリソースのクリーンアップ

        注意: 他プロジェクトのnamespaceを持つリソースは削除しない
        自プロジェクトの古いリソース（7日以上前）のみクリーンアップ
        """
        import time

        current_time = time.time()
        cleanup_threshold = 7 * 24 * 3600  # 7日（秒単位）

        print(f"🧹 古いリソースのクリーンアップ: {self.namespace}")

        # キャッシュクリーンアップ
        cache_dir = self.get_cache_dir()
        if cache_dir.exists():
            for file in cache_dir.rglob("*"):
                if file.is_file():
                    file_age = current_time - file.stat().st_mtime
                    if file_age > cleanup_threshold:
                        print(f"  🗑️  削除: {file.relative_to(self.project_root)}")
                        file.unlink()

        # 一時ファイルクリーンアップ
        tmp_dir = self.get_tmp_dir()
        if tmp_dir.exists():
            for file in tmp_dir.rglob("*"):
                if file.is_file():
                    file_age = current_time - file.stat().st_mtime
                    if file_age > cleanup_threshold:
                        print(f"  🗑️  削除: {file.relative_to(self.project_root)}")
                        file.unlink()

        print("✅ クリーンアップ完了")

    def get_isolated_resource_path(
        self, resource_type: str, resource_name: str, create_parent: bool = True
    ) -> Path:
        """汎用的な名前空間分離リソースパス取得

        Args:
            resource_type (str): リソースタイプ（cache, log, pid, tmp）
            resource_name (str): リソース名
            create_parent (bool): 親ディレクトリを自動作成するか

        Returns:
            Path: 名前空間分離されたリソースパス
        """
        type_map = {
            "cache": self.get_cache_dir(),
            "log": self.get_log_dir(),
            "pid": self.get_pid_dir(),
            "tmp": self.get_tmp_dir(),
        }

        if resource_type not in type_map:
            raise ValueError(f"Unknown resource type: {resource_type}")

        base_dir = type_map[resource_type]
        if create_parent:
            base_dir.mkdir(parents=True, exist_ok=True)

        return base_dir / resource_name

    def write_pid_file(self, service_name: str, pid: int, port: int | None = None) -> Path:
        """PIDファイルを書き込み

        Args:
            service_name (str): サービス名
            pid (int): プロセスID
            port (Optional[int]): ポート番号

        Returns:
            Path: 作成されたPIDファイルパス
        """
        pid_file = self.get_pid_file(service_name)

        pid_data = {
            "name": service_name,
            "pid": pid,
            "port": port,
            "project_id": self.identity.get_or_create_id(),
            "namespace": self.namespace,
            "started_at": datetime.now().isoformat(),
        }

        pid_file.write_text(json.dumps(pid_data, indent=2))
        print(f"📝 PIDファイル書き込み: {pid_file}")
        return pid_file

    def read_pid_file(self, service_name: str) -> dict | None:
        """PIDファイルを読み込み

        Args:
            service_name (str): サービス名

        Returns:
            Optional[dict]: PIDデータ、存在しない場合None
        """
        pid_file = self.get_pid_file(service_name)

        if not pid_file.exists():
            return None

        try:
            return json.loads(pid_file.read_text())
        except json.JSONDecodeError as e:
            print(f"⚠️  PIDファイル破損: {pid_file} ({e})")
            return None

    def get_summary(self) -> str:
        """リソース分離のサマリーを返す

        Returns:
            str: 整形されたサマリー文字列
        """
        cache_dir = self.get_cache_dir()
        log_dir = self.get_log_dir()
        pid_dir = self.get_pid_dir()
        tmp_dir = self.get_tmp_dir()

        # ディスク使用量計算
        def get_dir_size(path: Path) -> int:
            """ディレクトリサイズ計算（バイト単位）"""
            if not path.exists():
                return 0
            return sum(f.stat().st_size for f in path.rglob("*") if f.is_file())

        cache_size = get_dir_size(cache_dir)
        log_size = get_dir_size(log_dir)
        tmp_size = get_dir_size(tmp_dir)

        # ファイル数カウント
        def count_files(path: Path) -> int:
            """ファイル数カウント"""
            if not path.exists():
                return 0
            return sum(1 for _ in path.rglob("*") if _.is_file())

        cache_files = count_files(cache_dir)
        log_files = count_files(log_dir)
        pid_files = count_files(pid_dir)
        tmp_files = count_files(tmp_dir)

        return f"""
📦 リソース分離サマリー
{'='*60}
Namespace: {self.namespace}
Project: {self.identity.project_root.name}

📂 ディレクトリ:
  キャッシュ: {cache_dir}
    ファイル数: {cache_files}, サイズ: {cache_size / 1024:.1f} KB

  ログ: {log_dir}
    ファイル数: {log_files}, サイズ: {log_size / 1024:.1f} KB

  PID: {pid_dir}
    ファイル数: {pid_files}

  一時: {tmp_dir}
    ファイル数: {tmp_files}, サイズ: {tmp_size / 1024:.1f} KB

💾 合計ディスク使用量: {(cache_size + log_size + tmp_size) / 1024 / 1024:.2f} MB
{'='*60}
"""

    def validate(self) -> bool:
        """リソース分離の整合性を検証

        Returns:
            bool: 検証成功時True
        """
        try:
            # ディレクトリの存在確認（自動作成）
            dirs = [
                ("キャッシュ", self.get_cache_dir()),
                ("ログ", self.get_log_dir()),
                ("PID", self.get_pid_dir()),
                ("一時", self.get_tmp_dir()),
            ]

            for name, dir_path in dirs:
                if not dir_path.exists():
                    print(f"📁 {name}ディレクトリ作成: {dir_path}")
                    dir_path.mkdir(parents=True, exist_ok=True)
                else:
                    print(f"✅ {name}ディレクトリ: 存在")

            # namespace一致確認
            for _, dir_path in dirs:
                if self.namespace not in str(dir_path):
                    print(f"⚠️  namespace不一致: {dir_path}")

            print(f"✅ リソース分離検証成功: {self.namespace}")
            return True

        except Exception as e:
            print(f"❌ リソース分離検証エラー: {e}")
            return False


def main() -> None:
    """CLIテスト用エントリーポイント"""
    import sys

    if len(sys.argv) < 2:
        print("Usage: python3 src/resource_isolator.py <project_root>")
        sys.exit(1)

    project_root = Path(sys.argv[1])
    isolator = ResourceIsolator(project_root)

    # サマリー表示
    print(isolator.get_summary())

    # 検証
    if isolator.validate():
        print("\n✅ リソース分離システム: 正常動作")

        # テスト: PIDファイル書き込み
        print("\n🧪 テスト: PIDファイル書き込み")
        pid_file = isolator.write_pid_file("test_service", 12345, 8080)
        print(f"  作成: {pid_file}")

        # テスト: PIDファイル読み込み
        pid_data = isolator.read_pid_file("test_service")
        print(f"  読み込み: {pid_data}")

    else:
        print("\n❌ リソース分離システム: エラー")
        sys.exit(1)


if __name__ == "__main__":
    main()
