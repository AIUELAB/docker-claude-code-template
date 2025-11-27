#!/usr/bin/env python3
"""
サンプルデータ投入スクリプト

Tech Auto-Adopter のテスト用にサンプルデータを投入
"""

import uuid
from datetime import datetime, timedelta

from src.tech_auto_adopter.web.database import SessionLocal
from src.tech_auto_adopter.web.models_db import Candidate, Discovery, PullRequest


def generate_sample_discoveries() -> list[Discovery]:
    """サンプルDiscoveryデータを生成"""
    now = datetime.now()

    return [
        Discovery(
            id=str(uuid.uuid4()),
            title="Ruff - 超高速Python Linter & Formatter",
            url="https://docs.astral.sh/ruff/",
            source="github",
            category="python",
            package_name="ruff",
            description="Rust製の超高速PythonリンターとフォーマッターRuff v0.7.0でプロジェクトごとの設定が大幅に改善されました。Black、isort、Flake8の代替として使用できます。",
            total_score=92.5,
            popularity_score=95.0,
            quality_score=90.0,
            security_score=92.0,
            compatibility_score=93.0,
            github_stars=32500,
            github_url="https://github.com/astral-sh/ruff",
            documentation_url="https://docs.astral.sh/ruff/",
            status="evaluated",
            discovered_at=now - timedelta(days=2),
            evaluated_at=now - timedelta(days=1),
        ),
        Discovery(
            id=str(uuid.uuid4()),
            title="uv - 超高速Python パッケージマネージャー",
            url="https://docs.astral.sh/uv/",
            source="github",
            category="tool",
            package_name="uv",
            description="Rust製の超高速Pythonパッケージマネージャー。pipの100倍以上高速で、requirements.txtからpyproject.tomlまで対応。",
            total_score=88.0,
            popularity_score=90.0,
            quality_score=87.0,
            security_score=89.0,
            compatibility_score=86.0,
            github_stars=28000,
            github_url="https://github.com/astral-sh/uv",
            documentation_url="https://docs.astral.sh/uv/",
            status="evaluated",
            discovered_at=now - timedelta(days=3),
            evaluated_at=now - timedelta(days=2),
        ),
        Discovery(
            id=str(uuid.uuid4()),
            title="Pydantic V2 - 高速データバリデーション",
            url="https://docs.pydantic.dev/latest/",
            source="qiita",
            category="python",
            package_name="pydantic",
            description="Pydantic V2は、Rustコアを使用して大幅なパフォーマンス向上を実現。FastAPI、LangChainなど多くのフレームワークで使用されています。",
            total_score=95.0,
            popularity_score=98.0,
            quality_score=94.0,
            security_score=95.0,
            compatibility_score=93.0,
            github_stars=21000,
            github_url="https://github.com/pydantic/pydantic",
            documentation_url="https://docs.pydantic.dev/",
            status="approved",
            discovered_at=now - timedelta(days=5),
            evaluated_at=now - timedelta(days=4),
        ),
        Discovery(
            id=str(uuid.uuid4()),
            title="Playwright - モダンWeb自動化ツール",
            url="https://playwright.dev/",
            source="zenn",
            category="tool",
            package_name="playwright",
            description="Microsoft製のWeb自動化ツール。Puppeteerの後継として、Chromium、Firefox、WebKitに対応。E2Eテストに最適。",
            total_score=85.5,
            popularity_score=88.0,
            quality_score=85.0,
            security_score=87.0,
            compatibility_score=82.0,
            github_stars=67000,
            github_url="https://github.com/microsoft/playwright-python",
            documentation_url="https://playwright.dev/python/",
            status="testing",
            discovered_at=now - timedelta(days=1),
            evaluated_at=now - timedelta(hours=12),
        ),
        Discovery(
            id=str(uuid.uuid4()),
            title="LangChain - LLMアプリケーション開発フレームワーク",
            url="https://python.langchain.com/docs/introduction/",
            source="reddit",
            category="python",
            package_name="langchain",
            description="LLMアプリケーション開発のためのフレームワーク。チェーンベースで複雑なLLMワークフローを構築可能。",
            total_score=78.0,
            popularity_score=85.0,
            quality_score=75.0,
            security_score=76.0,
            compatibility_score=76.0,
            github_stars=94000,
            github_url="https://github.com/langchain-ai/langchain",
            documentation_url="https://python.langchain.com/",
            status="evaluating",
            discovered_at=now - timedelta(hours=6),
            evaluated_at=None,
        ),
        Discovery(
            id=str(uuid.uuid4()),
            title="FastAPI - 高速Web APIフレームワーク",
            url="https://fastapi.tiangolo.com/",
            source="hackernews",
            category="python",
            package_name="fastapi",
            description="Pydanticベースの高速Web APIフレームワーク。自動ドキュメント生成、型ヒントサポート、非同期対応。",
            total_score=96.0,
            popularity_score=97.0,
            quality_score=96.0,
            security_score=95.0,
            compatibility_score=96.0,
            github_stars=77000,
            github_url="https://github.com/fastapi/fastapi",
            documentation_url="https://fastapi.tiangolo.com/",
            status="approved",
            discovered_at=now - timedelta(days=30),
            evaluated_at=now - timedelta(days=29),
        ),
        Discovery(
            id=str(uuid.uuid4()),
            title="Polars - 超高速DataFrame ライブラリ",
            url="https://docs.pola.rs/",
            source="github",
            category="python",
            package_name="polars",
            description="Rust製の超高速DataFrameライブラリ。Pandasより最大10倍高速で、メモリ効率も良好。",
            total_score=83.0,
            popularity_score=86.0,
            quality_score=82.0,
            security_score=84.0,
            compatibility_score=80.0,
            github_stars=30000,
            github_url="https://github.com/pola-rs/polars",
            documentation_url="https://docs.pola.rs/",
            status="discovered",
            discovered_at=now - timedelta(hours=2),
            evaluated_at=None,
        ),
    ]


def generate_sample_candidates(discoveries: list[Discovery]) -> list[Candidate]:
    """サンプルCandidateデータを生成"""
    now = datetime.now()
    candidates = []

    # 高スコアのDiscoveryのみCandidateに
    for discovery in discoveries:
        if discovery.total_score >= 85.0 and discovery.status in ("evaluated", "approved"):
            candidates.append(
                Candidate(
                    id=str(uuid.uuid4()),
                    discovery_id=discovery.id,
                    all_tests_passed=discovery.total_score >= 90.0,
                    test_summary={
                        "sandbox_test": {"passed": True, "duration": 2.5},
                        "unit_test": {"passed": True, "tests_run": 245, "tests_failed": 0},
                        "performance_test": {"passed": True, "import_time": 0.15, "memory_increase_mb": 12},
                        "compatibility_test": {"passed": True, "conflicts": 0},
                    },
                    adoption_recommended=discovery.total_score >= 88.0,
                    confidence_score=discovery.total_score / 100.0,
                    recommendation_reason=f"High quality score ({discovery.total_score:.1f}/100) with excellent community support and active development.",
                    tested_at=now - timedelta(hours=1),
                )
            )

    return candidates


def generate_sample_pull_requests(candidates: list[Candidate]) -> list[PullRequest]:
    """サンプルPullRequestデータを生成"""
    now = datetime.now()
    pull_requests = []

    # adoption_recommendedのCandidateのみPR作成
    for candidate in candidates:
        if candidate.adoption_recommended:
            pull_requests.append(
                PullRequest(
                    id=str(uuid.uuid4()),
                    candidate_id=candidate.id,
                    pr_number=1234,
                    pr_url="https://github.com/user/repo/pull/1234",
                    pr_title=f"feat: Add {candidate.discovery.package_name} - Tech Auto-Adopter",
                    pr_body=f"""# 🚀 Tech Auto-Adopter: {candidate.discovery.title}

## 📊 評価結果
- 総合スコア: {candidate.discovery.total_score:.1f}/100
- 信頼度: {candidate.confidence_score:.1%}

## 🧪 テスト結果
✅ 全テスト合格

## 📚 変更内容
- requirements.txt更新
- 使用例追加
""",
                    branch_name=f"feat/tech-adopt-{candidate.discovery.package_name}-{int(now.timestamp())}",
                    pr_status="pending",
                    merged=False,
                    error_message=None,
                    created_at=now - timedelta(minutes=30),
                    merged_at=None,
                )
            )

    return pull_requests


def seed_data():
    """サンプルデータを投入"""
    print("🌱 Seeding sample data...")

    with SessionLocal() as session:
        # Discoveryを作成
        discoveries = generate_sample_discoveries()
        print(f"  Creating {len(discoveries)} discoveries...")
        for discovery in discoveries:
            session.add(discovery)
        session.commit()

        # Candidateを作成
        candidates = generate_sample_candidates(discoveries)
        print(f"  Creating {len(candidates)} candidates...")
        for candidate in candidates:
            session.add(candidate)
        session.commit()

        # PullRequestを作成
        pull_requests = generate_sample_pull_requests(candidates)
        print(f"  Creating {len(pull_requests)} pull requests...")
        for pr in pull_requests:
            session.add(pr)
        session.commit()

        print("✅ Sample data seeded successfully!")
        print(f"\nSummary:")
        print(f"  - Discoveries: {len(discoveries)}")
        print(f"  - Candidates: {len(candidates)}")
        print(f"  - Pull Requests: {len(pull_requests)}")


if __name__ == "__main__":
    seed_data()
