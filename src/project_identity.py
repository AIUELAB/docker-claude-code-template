"""
プロジェクト識別システム (Project Identity System)

目的: 各プロジェクトに固有のIDとnamespaceを付与し、完全な独立性を実現
対応: RC-5.4 プロジェクト分離メカニズムの欠如
"""

import hashlib
import json
from datetime import datetime
from pathlib import Path


class ProjectIdentity:
    """プロジェクト固有の識別情報を管理"""

    def __init__(self, project_root: Path) -> None:
        self.project_root = Path(project_root).resolve()
        self.id_file = self.project_root / ".project_id"
        self.config_file = self.project_root / ".project_config.json"

    def get_or_create_id(self) -> str:
        """プロジェクトIDを取得または生成

        Returns:
            str: プロジェクトID（例: "aiuelab-project-grow-up-a1b2c3d4"）
        """
        if self.id_file.exists():
            return self.id_file.read_text().strip()

        # 新規ID生成（プロジェクトパスベース）
        project_id = self._generate_id()
        self.id_file.write_text(project_id)
        print(f"✨ プロジェクトID生成: {project_id}")
        return project_id

    def _generate_id(self) -> str:
        """安定したプロジェクトID生成

        Returns:
            str: プロジェクト名-パスハッシュの形式
        """
        # プロジェクト名 + パスハッシュの短縮形
        project_name = self.project_root.name
        path_hash = hashlib.sha256(str(self.project_root).encode()).hexdigest()[:8]
        return f"{project_name}-{path_hash}"

    def get_namespace(self) -> str:
        """プロジェクトnamespaceを返す

        Returns:
            str: アンダースコア形式のnamespace（例: "aiuelab_project_grow_up_a1b2c3d4"）
        """
        return self.get_or_create_id().replace("-", "_")

    def get_config(self) -> dict:
        """プロジェクト設定を取得

        Returns:
            dict: プロジェクト設定辞書
        """
        if not self.config_file.exists():
            return self._create_default_config()
        return json.loads(self.config_file.read_text())

    def _create_default_config(self) -> dict:
        """デフォルト設定を作成

        Returns:
            dict: デフォルト設定辞書
        """
        config = {
            "project_id": self.get_or_create_id(),
            "project_name": self.project_root.name,
            "project_root": str(self.project_root),
            "namespace": self.get_namespace(),
            "port_base": self._allocate_port_base(),
            "created_at": datetime.now().isoformat(),
            "version": "1.0.0",
        }
        self.config_file.write_text(json.dumps(config, indent=2))
        print(f"📋 プロジェクト設定作成: {self.config_file}")
        return config

    def _allocate_port_base(self) -> int:
        """プロジェクト固有のベースポート割り当て

        プロジェクトIDから決定論的にベースポートを計算。
        8000-8900の範囲で100ポートずつ割り当て。

        Returns:
            int: ベースポート番号（8000, 8100, 8200, ..., 8900）
        """
        # プロジェクトIDからポートベースを計算
        id_hash = int(hashlib.sha256(self.get_or_create_id().encode()).hexdigest()[:4], 16)
        # 8000-8900の範囲で100ポートずつ割り当て（10プロジェクトまで）
        return 8000 + (id_hash % 10) * 100

    def get_summary(self) -> str:
        """プロジェクト情報のサマリーを返す

        Returns:
            str: 整形されたサマリー文字列
        """
        config = self.get_config()
        return f"""
📁 プロジェクト: {config['project_name']}
🆔 ID: {config['project_id']}
🏷️  Namespace: {config['namespace']}
🔌 Port Base: {config['port_base']}
📍 Root: {config['project_root']}
📅 作成日: {config['created_at']}
"""

    def validate(self) -> bool:
        """プロジェクト設定の整合性を検証

        Returns:
            bool: 検証成功時True
        """
        try:
            # IDファイルの存在確認
            if not self.id_file.exists():
                print("❌ .project_id ファイルが存在しません")
                return False

            # 設定ファイルの存在確認
            if not self.config_file.exists():
                print("❌ .project_config.json ファイルが存在しません")
                return False

            # 設定の整合性確認
            config = self.get_config()
            required_keys = [
                "project_id",
                "project_name",
                "project_root",
                "namespace",
                "port_base",
            ]
            for key in required_keys:
                if key not in config:
                    print(f"❌ 設定に {key} が存在しません")
                    return False

            # IDの一致確認
            if config["project_id"] != self.get_or_create_id():
                print("❌ プロジェクトIDが一致しません")
                return False

            print("✅ プロジェクト設定は正常です")
            return True

        except Exception as e:
            print(f"❌ 検証エラー: {e}")
            return False


def main() -> None:
    """CLIテスト用エントリーポイント"""
    import sys

    if len(sys.argv) < 2:
        print("Usage: python3 src/project_identity.py <project_root>")
        sys.exit(1)

    project_root = Path(sys.argv[1])
    identity = ProjectIdentity(project_root)

    # サマリー表示
    print(identity.get_summary())

    # 検証
    if identity.validate():
        print("\n✅ プロジェクト識別システム: 正常動作")
    else:
        print("\n❌ プロジェクト識別システム: エラー")
        sys.exit(1)


if __name__ == "__main__":
    main()
