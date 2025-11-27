#!/usr/bin/env python3
"""
OpenAI Cost Tracking GitHub Integration

GitHub Issues自動作成・PRコメント機能
予算超過やコスト異常時に自動的にIssue/PRコメントを作成
"""

import os
from dataclasses import dataclass
from datetime import datetime
from typing import Any

import requests

from .openai_cost_tracker import OpenAICostTracker, get_cost_tracker


@dataclass
class GitHubConfig:
    """GitHub設定"""

    token: str
    owner: str
    repo: str
    base_url: str = "https://api.github.com"


class GitHubIntegration:
    """GitHub統合クラス"""

    def __init__(self, config: GitHubConfig) -> None:
        """
        初期化

        Args:
            config: GitHub設定
        """
        self.config = config
        self.headers = {
            "Authorization": f"token {config.token}",
            "Accept": "application/vnd.github.v3+json",
            "User-Agent": "OpenAI-Cost-Tracker/1.2.0",
        }

    def create_issue(
        self,
        title: str,
        body: str,
        labels: list[str] | None = None,
        assignees: list[str] | None = None,
    ) -> dict[str, Any]:
        """
        GitHub Issueを作成

        Args:
            title: Issueタイトル
            body: Issue本文
            labels: ラベルリスト
            assignees: アサイン先リスト

        Returns:
            作成されたIssue情報
        """
        url = f"{self.config.base_url}/repos/{self.config.owner}/{self.config.repo}/issues"

        payload = {"title": title, "body": body}

        if labels:
            payload["labels"] = labels

        if assignees:
            payload["assignees"] = assignees

        response = requests.post(url, headers=self.headers, json=payload, timeout=30)
        response.raise_for_status()

        return response.json()

    def create_pr_comment(self, pr_number: int, body: str) -> dict[str, Any]:
        """
        PRにコメントを追加

        Args:
            pr_number: PR番号
            body: コメント本文

        Returns:
            作成されたコメント情報
        """
        url = f"{self.config.base_url}/repos/{self.config.owner}/{self.config.repo}/issues/{pr_number}/comments"

        payload = {"body": body}

        response = requests.post(url, headers=self.headers, json=payload, timeout=30)
        response.raise_for_status()

        return response.json()

    def update_pr_comment(self, comment_id: int, body: str) -> dict[str, Any]:
        """
        PRコメントを更新

        Args:
            comment_id: コメントID
            body: 新しいコメント本文

        Returns:
            更新されたコメント情報
        """
        url = f"{self.config.base_url}/repos/{self.config.owner}/{self.config.repo}/issues/comments/{comment_id}"

        payload = {"body": body}

        response = requests.patch(url, headers=self.headers, json=payload, timeout=30)
        response.raise_for_status()

        return response.json()

    def find_issue_by_title(self, title: str) -> dict[str, Any] | None:
        """
        タイトルでIssueを検索

        Args:
            title: 検索するタイトル

        Returns:
            見つかったIssue（存在しない場合None）
        """
        url = f"{self.config.base_url}/search/issues"

        params = {"q": f'repo:{self.config.owner}/{self.config.repo} is:issue "{title}" in:title'}

        response = requests.get(url, headers=self.headers, params=params, timeout=30)
        response.raise_for_status()

        data = response.json()
        if data["total_count"] > 0:
            return data["items"][0]

        return None

    def close_issue(self, issue_number: int) -> dict[str, Any]:
        """
        Issueをクローズ

        Args:
            issue_number: Issue番号

        Returns:
            更新されたIssue情報
        """
        url = f"{self.config.base_url}/repos/{self.config.owner}/{self.config.repo}/issues/{issue_number}"

        payload = {"state": "closed"}

        response = requests.patch(url, headers=self.headers, json=payload, timeout=30)
        response.raise_for_status()

        return response.json()


class CostBudgetIssueManager:
    """予算超過Issue管理"""

    def __init__(self, github: GitHubIntegration, tracker: OpenAICostTracker | None = None) -> None:
        """
        初期化

        Args:
            github: GitHub統合
            tracker: コストトラッカー
        """
        self.github = github
        self.tracker = tracker or get_cost_tracker()

    def create_budget_exceeded_issue(
        self, project_id: str, current_cost: float, budget_limit: float, percentage: float
    ) -> dict[str, Any]:
        """
        予算超過Issueを作成

        Args:
            project_id: プロジェクトID
            current_cost: 現在のコスト
            budget_limit: 予算上限
            percentage: 超過率

        Returns:
            作成されたIssue
        """
        title = f"🚨 Budget Exceeded Alert: {project_id} ({percentage:.1f}%)"

        # 既存Issueチェック
        existing = self.github.find_issue_by_title(title)
        if existing and existing.get("state") == "open":
            return existing

        # コストサマリー取得
        summary = self.tracker.get_summary()

        body = f"""## 🚨 予算超過アラート

**プロジェクト**: `{project_id}`
**現在のコスト**: ${current_cost:.2f} (¥{current_cost * self.tracker.usd_to_jpy:.0f})
**予算上限**: ${budget_limit:.2f}
**超過率**: {percentage:.1f}%

---

### 📊 コストサマリー

- **総リクエスト数**: {summary.total_requests:,}
- **総トークン数**: {summary.total_tokens:,}
- **総コスト**: ${summary.total_cost_usd:.2f} (¥{summary.total_cost_jpy:.0f})

---

### 🔍 推奨アクション

1. **即座の対応**:
   - [ ] APIキーの使用を一時停止
   - [ ] 不要なリクエストを停止
   - [ ] コスト発生源を特定

2. **中期的対応**:
   - [ ] 予算を見直し・調整
   - [ ] リクエスト最適化
   - [ ] キャッシュ戦略の導入

3. **長期的対応**:
   - [ ] コスト監視アラートの強化
   - [ ] 自動スケーリング戦略の検討

---

**生成日時**: {datetime.now().isoformat()}
**自動生成**: OpenAI Cost Tracker v1.2
"""

        return self.github.create_issue(
            title=title, body=body, labels=["cost-alert", "budget-exceeded", "urgent"]
        )

    def create_cost_anomaly_issue(
        self, project_id: str, anomaly_description: str, detected_cost: float, expected_cost: float
    ) -> dict[str, Any]:
        """
        コスト異常検知Issueを作成

        Args:
            project_id: プロジェクトID
            anomaly_description: 異常の説明
            detected_cost: 検出されたコスト
            expected_cost: 期待されたコスト

        Returns:
            作成されたIssue
        """
        title = f"⚠️ Cost Anomaly Detected: {project_id}"

        body = f"""## ⚠️ コスト異常検知

**プロジェクト**: `{project_id}`
**検出日時**: {datetime.now().isoformat()}

---

### 📈 異常内容

{anomaly_description}

- **検出コスト**: ${detected_cost:.2f}
- **期待コスト**: ${expected_cost:.2f}
- **乖離率**: {abs(detected_cost - expected_cost) / expected_cost * 100:.1f}%

---

### 🔍 調査項目

- [ ] 最近のコード変更を確認
- [ ] API呼び出しパターンの分析
- [ ] 異常なトークン使用の特定
- [ ] エラーログの確認

---

**自動生成**: OpenAI Cost Tracker v1.2
"""

        return self.github.create_issue(
            title=title, body=body, labels=["cost-alert", "anomaly", "investigation"]
        )


class PRCostReporter:
    """PR向けコストレポート"""

    def __init__(self, github: GitHubIntegration, tracker: OpenAICostTracker | None = None) -> None:
        """
        初期化

        Args:
            github: GitHub統合
            tracker: コストトラッカー
        """
        self.github = github
        self.tracker = tracker or get_cost_tracker()

    def post_cost_report(
        self,
        pr_number: int,
        project_id: str,
        start_date: str | None = None,
        end_date: str | None = None,
    ) -> dict[str, Any]:
        """
        PRにコストレポートをコメント

        Args:
            pr_number: PR番号
            project_id: プロジェクトID
            start_date: 開始日
            end_date: 終了日

        Returns:
            作成されたコメント
        """
        # プロジェクトのコストデータ取得
        projects = self.tracker.list_projects()
        project_data = next((p for p in projects if p["project_id"] == project_id), None)

        if not project_data:
            body = f"⚠️ プロジェクト `{project_id}` のコストデータが見つかりませんでした。"
        else:
            body = self._generate_cost_report(project_data, start_date, end_date)

        return self.github.create_pr_comment(pr_number=pr_number, body=body)

    def _generate_cost_report(
        self, project_data: dict[str, Any], start_date: str | None, end_date: str | None
    ) -> str:
        """
        コストレポート本文を生成

        Args:
            project_data: プロジェクトデータ
            start_date: 開始日
            end_date: 終了日

        Returns:
            レポート本文
        """
        report = f"""## 💰 OpenAI API Cost Report

**プロジェクト**: `{project_data['project_id']}`
**期間**: {start_date or project_data['first_request']} → {end_date or project_data['last_request']}

---

### 📊 コストサマリー

| 項目 | 値 |
|------|-----|
| **総リクエスト数** | {project_data['total_requests']:,} |
| **総トークン数** | {project_data['total_tokens']:,} |
| **総コスト (USD)** | ${project_data['total_cost_usd']:.2f} |
| **総コスト (JPY)** | ¥{project_data['total_cost_jpy']:.0f} |
| **平均コスト/リクエスト** | ${project_data['total_cost_usd'] / max(project_data['total_requests'], 1):.4f} |

---

### 📈 コスト推移

このPRのマージによるコスト影響を確認してください。

---

<details>
<summary>📖 詳細情報</summary>

- **最初のリクエスト**: {project_data['first_request']}
- **最新のリクエスト**: {project_data['last_request']}
- **レポート生成日時**: {datetime.now().isoformat()}

</details>

---

*自動生成: OpenAI Cost Tracker v1.2*
"""
        return report


def get_github_integration(
    token: str | None = None, owner: str | None = None, repo: str | None = None
) -> GitHubIntegration:
    """
    GitHub統合を取得

    Args:
        token: GitHubトークン（環境変数から取得可能）
        owner: リポジトリオーナー
        repo: リポジトリ名

    Returns:
        GitHub統合インスタンス
    """
    token = token or os.getenv("GITHUB_TOKEN") or os.getenv("GH_TOKEN")
    if not token:
        raise ValueError("GitHub token not found. Set GITHUB_TOKEN environment variable.")

    owner = owner or os.getenv("GITHUB_REPOSITORY_OWNER")
    repo = repo or os.getenv("GITHUB_REPOSITORY_NAME")

    if not owner or not repo:
        # GITHUB_REPOSITORY形式（owner/repo）から抽出を試みる
        full_repo = os.getenv("GITHUB_REPOSITORY")
        if full_repo and "/" in full_repo:
            owner, repo = full_repo.split("/", 1)
        else:
            raise ValueError(
                "GitHub owner/repo not specified. Set GITHUB_REPOSITORY_OWNER and GITHUB_REPOSITORY_NAME."
            )

    config = GitHubConfig(token=token, owner=owner, repo=repo)
    return GitHubIntegration(config)
