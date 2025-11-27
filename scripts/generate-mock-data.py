#!/usr/bin/env python3
"""
Phase 21: モックデータ生成スクリプト
テスト用のupdate_historyとcontributionsデータを生成
"""
import json
from datetime import datetime, timedelta
from pathlib import Path

def generate_mock_data():
    # .tech_cacheディレクトリ作成
    cache_dir = Path(".tech_cache")
    cache_dir.mkdir(exist_ok=True)

    # ダミーリポジトリ更新履歴
    print("📝 Generating update_history.jsonl...")

    repositories = ["tech-repo-alpha", "awesome-lib", "ml-framework", "web-toolkit", "data-pipeline"]
    severities = ["low", "medium", "high"]

    updates = []
    for i in range(50):
        repo = repositories[i % len(repositories)]
        severity = severities[i % len(severities)]
        timestamp = (datetime.now() - timedelta(hours=i * 2)).isoformat()

        update = {
            "repository": repo,
            "timestamp": timestamp,
            "changes": [
                {
                    "field": "stars",
                    "old_value": 1000 + i * 10,
                    "new_value": 1000 + i * 10 + 5,
                    "diff": 5,
                    "severity": severity,
                    "reason": f"Star count increased by 5"
                },
                {
                    "field": "commits",
                    "old_value": 500 + i * 5,
                    "new_value": 500 + i * 5 + 3,
                    "diff": 3,
                    "severity": severity,
                    "reason": f"New commits pushed"
                }
            ],
            "total_severity": severity,
            "summary": f"Updates detected in {repo}",
            "url": f"https://github.com/example/{repo}"
        }
        updates.append(update)

    # JSONL形式で保存
    with open(cache_dir / "update_history.jsonl", "w", encoding="utf-8") as f:
        for update in updates:
            f.write(json.dumps(update, ensure_ascii=False) + "\n")

    print(f"✅ Generated {len(updates)} repository updates")

    # ダミー貢献データ
    print("\n📝 Generating contributions.jsonl...")

    contributions = []
    for i in range(1, 61):
        contrib_type = "pull_request" if i % 3 != 0 else "issue"

        if contrib_type == "pull_request":
            if i % 4 == 0:
                status = "merged"
            elif i % 5 == 0:
                status = "closed"
            else:
                status = "open"
        else:
            status = "open" if i % 2 == 0 else "closed"

        contribution = {
            "contribution_id": f"contrib-{i:04d}",
            "type": contrib_type,
            "status": status,
            "title": f"{'Fix bug' if contrib_type == 'pull_request' else 'Report issue'} #{i}: Improve {repositories[i % len(repositories)]}",
            "repository": f"example/{repositories[i % len(repositories)]}",
            "number": i,  # PR/Issue番号（API必須フィールド）
            "created_at": (datetime.now() - timedelta(days=i)).isoformat(),
            "updated_at": (datetime.now() - timedelta(days=i//2)).isoformat(),
            "url": f"https://github.com/example/{repositories[i % len(repositories)]}/{'pull' if contrib_type == 'pull_request' else 'issues'}/{i}",
            "labels": ["enhancement", "bug"] if i % 3 == 0 else ["documentation"],
            "metadata": {
                "author": "test-user",
                "comments": i % 10
            }
        }

        # マージ済みPRにはmerged_atを追加
        if contrib_type == "pull_request" and status == "merged":
            contribution["merged_at"] = (datetime.now() - timedelta(days=i//3)).isoformat()
        else:
            contribution["merged_at"] = None

        # クローズ済みの場合はclosed_atを追加
        if status in ["closed", "merged"]:
            contribution["closed_at"] = (datetime.now() - timedelta(days=i//4)).isoformat()
        else:
            contribution["closed_at"] = None

        contributions.append(contribution)

    # JSONL形式で保存
    with open(cache_dir / "contributions.jsonl", "w", encoding="utf-8") as f:
        for contrib in contributions:
            f.write(json.dumps(contrib, ensure_ascii=False) + "\n")

    print(f"✅ Generated {len(contributions)} contributions")

    # 統計情報表示
    print("\n📊 Statistics:")
    print(f"  - Update history: {len(updates)} records")
    print(f"  - Contributions: {len(contributions)} records")
    print(f"    - Pull Requests: {sum(1 for c in contributions if c['type'] == 'pull_request')}")
    print(f"    - Issues: {sum(1 for c in contributions if c['type'] == 'issue')}")
    print(f"    - Merged PRs: {sum(1 for c in contributions if c.get('status') == 'merged')}")

    print("\n✅ Mock data generation completed!")
    print(f"Files created:")
    print(f"  - {cache_dir / 'update_history.jsonl'}")
    print(f"  - {cache_dir / 'contributions.jsonl'}")

if __name__ == "__main__":
    generate_mock_data()
