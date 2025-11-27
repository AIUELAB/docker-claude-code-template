#!/usr/bin/env python3
"""
Git Operations - Git操作管理システム

Phase 17: PR Generator Complete Implementation
"""

import logging
import shutil
from pathlib import Path
from typing import List, Optional

from git import Repo
from git.exc import GitCommandError

logger = logging.getLogger(__name__)


class GitOperations:
    """
    Git操作管理システム

    Features:
    - リポジトリクローン
    - ブランチ作成・切り替え
    - ファイル変更のコミット
    - ブランチのプッシュ
    - ローカルリポジトリのクリーンアップ
    """

    def __init__(self, work_dir: Optional[Path] = None):
        """
        Args:
            work_dir: 作業ディレクトリ（デフォルト: /tmp/tech-auto-adopter）
        """
        self.work_dir = work_dir or Path("/tmp/tech-auto-adopter")
        self.work_dir.mkdir(parents=True, exist_ok=True)

    def clone_repository(
        self, clone_url: str, local_path: Path, token: Optional[str] = None
    ) -> Optional[Repo]:
        """
        リポジトリをクローン

        Args:
            clone_url: クローンURL（HTTPS推奨）
            local_path: ローカルパス
            token: GitHub Token（HTTPS認証用）

        Returns:
            Repo: Gitリポジトリオブジェクト
            None: 失敗時
        """
        logger.info(f"📥 Cloning repository: {clone_url}")

        try:
            # トークン認証を含むURLを構築（HTTPS）
            if token and clone_url.startswith("https://"):
                # https://github.com/... → https://TOKEN@github.com/...
                auth_url = clone_url.replace(
                    "https://", f"https://{token}@"
                )
            else:
                auth_url = clone_url

            # クローン実行
            repo = Repo.clone_from(auth_url, local_path, depth=1)

            logger.info(f"✅ Cloned successfully to: {local_path}")

            return repo

        except GitCommandError as e:
            logger.error(f"❌ Git clone failed: {e}")
            return None
        except Exception as e:
            logger.error(f"❌ Error cloning repository: {e}")
            return None

    def create_branch(self, repo: Repo, branch_name: str) -> bool:
        """
        ブランチを作成して切り替え

        Args:
            repo: Gitリポジトリオブジェクト
            branch_name: ブランチ名

        Returns:
            bool: 成功したらTrue
        """
        logger.info(f"🌿 Creating branch: {branch_name}")

        try:
            # ブランチ作成
            new_branch = repo.create_head(branch_name)

            # ブランチを切り替え
            new_branch.checkout()

            logger.info(f"✅ Branch created and checked out: {branch_name}")

            return True

        except GitCommandError as e:
            logger.error(f"❌ Failed to create branch: {e}")
            return False
        except Exception as e:
            logger.error(f"❌ Error creating branch: {e}")
            return False

    def commit_changes(
        self, repo: Repo, message: str, files: Optional[List[str]] = None
    ) -> bool:
        """
        変更をコミット

        Args:
            repo: Gitリポジトリオブジェクト
            message: コミットメッセージ
            files: コミット対象ファイル（Noneの場合は全変更ファイル）

        Returns:
            bool: 成功したらTrue
        """
        logger.info(f"💾 Committing changes: {message[:50]}...")

        try:
            # ファイルをステージング
            if files:
                # 指定ファイルのみ
                repo.index.add(files)
                logger.debug(f"   Added files: {files}")
            else:
                # 全変更ファイル
                repo.git.add(A=True)
                logger.debug("   Added all changes")

            # コミット実行
            commit = repo.index.commit(message)

            logger.info(f"✅ Committed: {commit.hexsha[:7]} - {message[:50]}")

            return True

        except GitCommandError as e:
            logger.error(f"❌ Failed to commit: {e}")
            return False
        except Exception as e:
            logger.error(f"❌ Error committing changes: {e}")
            return False

    def push_branch(
        self, repo: Repo, branch_name: str, remote: str = "origin", force: bool = False
    ) -> bool:
        """
        ブランチをプッシュ

        Args:
            repo: Gitリポジトリオブジェクト
            branch_name: ブランチ名
            remote: リモート名（デフォルト: origin）
            force: force pushするか（デフォルト: False）

        Returns:
            bool: 成功したらTrue
        """
        logger.info(f"📤 Pushing branch: {branch_name} to {remote}")

        try:
            # プッシュ実行
            if force:
                repo.git.push(remote, branch_name, force=True)
                logger.warning(f"⚠️  Force pushed: {branch_name}")
            else:
                repo.git.push(remote, branch_name, set_upstream=True)
                logger.info(f"✅ Pushed: {branch_name}")

            return True

        except GitCommandError as e:
            logger.error(f"❌ Failed to push: {e}")
            return False
        except Exception as e:
            logger.error(f"❌ Error pushing branch: {e}")
            return False

    def cleanup_local_repo(self, local_path: Path) -> bool:
        """
        ローカルリポジトリを削除

        Args:
            local_path: 削除対象のパス

        Returns:
            bool: 成功したらTrue
        """
        logger.info(f"🗑️  Cleaning up: {local_path}")

        try:
            if local_path.exists():
                shutil.rmtree(local_path)
                logger.info(f"✅ Cleaned up: {local_path}")
                return True
            else:
                logger.warning(f"⚠️  Path does not exist: {local_path}")
                return False

        except Exception as e:
            logger.error(f"❌ Error cleaning up: {e}")
            return False

    def get_current_branch(self, repo: Repo) -> str:
        """
        現在のブランチ名を取得

        Args:
            repo: Gitリポジトリオブジェクト

        Returns:
            str: ブランチ名
        """
        return repo.active_branch.name

    def has_changes(self, repo: Repo) -> bool:
        """
        変更があるかチェック

        Args:
            repo: Gitリポジトリオブジェクト

        Returns:
            bool: 変更があればTrue
        """
        return repo.is_dirty(untracked_files=True)

    def get_changed_files(self, repo: Repo) -> List[str]:
        """
        変更ファイル一覧を取得

        Args:
            repo: Gitリポジトリオブジェクト

        Returns:
            List[str]: 変更ファイルパス一覧
        """
        changed = []

        # Staged changes
        changed.extend([item.a_path for item in repo.index.diff("HEAD")])

        # Unstaged changes
        changed.extend([item.a_path for item in repo.index.diff(None)])

        # Untracked files
        changed.extend(repo.untracked_files)

        return list(set(changed))


def main():
    """デモ実行"""
    import tempfile

    # Git Operations初期化
    git_ops = GitOperations()

    # テストリポジトリ（小さいリポジトリ）
    test_url = "https://github.com/anthropics/anthropic-quickstarts.git"

    # 一時ディレクトリでテスト
    with tempfile.TemporaryDirectory() as tmpdir:
        local_path = Path(tmpdir) / "test-repo"

        print(f"\n🔧 Testing Git Operations")
        print(f"   Clone URL: {test_url}")
        print(f"   Local path: {local_path}")

        # 1. クローン
        repo = git_ops.clone_repository(test_url, local_path)

        if repo:
            print(f"\n✅ Clone successful")

            # 2. ブランチ作成
            branch_success = git_ops.create_branch(repo, "feature/test-branch")

            if branch_success:
                print(f"✅ Branch created: {git_ops.get_current_branch(repo)}")

                # 3. ファイル変更（テスト）
                test_file = local_path / "TEST.md"
                test_file.write_text("# Test File\n\nThis is a test.")

                # 4. 変更確認
                if git_ops.has_changes(repo):
                    print(f"✅ Changes detected")
                    print(f"   Changed files: {git_ops.get_changed_files(repo)}")

                    # 5. コミット
                    commit_success = git_ops.commit_changes(
                        repo, "test: Add test file", ["TEST.md"]
                    )

                    if commit_success:
                        print(f"✅ Commit successful")

                        # 6. プッシュ（ドライラン - 実際には実行しない）
                        print(f"\n⚠️  Skipping push (dry-run mode)")
                        # push_success = git_ops.push_branch(repo, "feature/test-branch")

        # 7. クリーンアップ（自動）
        print(f"\n🗑️  Cleanup will be done automatically (tempdir)")


if __name__ == "__main__":
    logging.basicConfig(
        level=logging.INFO,
        format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
    )

    main()
