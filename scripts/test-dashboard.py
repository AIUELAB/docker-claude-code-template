#!/usr/bin/env python3
"""
Tech Auto-Adopter Dashboard テストスクリプト

ダッシュボードのインポートと基本動作を確認
"""

import asyncio
import logging
import sys
from pathlib import Path

# プロジェクトルートをパスに追加
project_root = Path(__file__).parent.parent
sys.path.insert(0, str(project_root))

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


async def test_imports() -> bool:
    """インポートテスト"""
    logger.info("🧪 Testing imports...")

    try:
        # Web dashboard imports
        from src.tech_auto_adopter.web import (
            app,
            create_app,
            DiscoveryResponse,
            CandidateResponse,
            PullRequestResponse,
            StatsResponse,
        )

        from src.tech_auto_adopter.web.websocket import ws_manager
        from src.tech_auto_adopter.web.models import (
            TechSourceType,
            TechCategoryType,
            AdoptionStatus,
            RealtimeEvent,
            HealthCheckResponse,
        )

        logger.info("✅ All imports successful")
        return True

    except ImportError as e:
        logger.error(f"❌ Import test failed: {e}")
        return False


async def test_app_creation() -> bool:
    """アプリケーション作成テスト"""
    logger.info("\n🧪 Testing app creation...")

    try:
        from src.tech_auto_adopter.web import create_app

        app = create_app()

        # アプリケーションの基本情報を確認
        assert app.title == "Tech Auto-Adopter Dashboard"
        assert app.version == "1.0.0"

        logger.info(f"   ✅ App created: {app.title} v{app.version}")
        logger.info(f"   ✅ Routes: {len(app.routes)} registered")

        return True

    except Exception as e:
        logger.error(f"❌ App creation test failed: {e}")
        return False


async def test_models() -> bool:
    """モデルバリデーションテスト"""
    logger.info("\n🧪 Testing Pydantic models...")

    try:
        from datetime import datetime
        from src.tech_auto_adopter.web.models import (
            DiscoveryResponse,
            TechSourceType,
            TechCategoryType,
            AdoptionStatus,
        )

        # テストデータ作成
        discovery = DiscoveryResponse(
            id="test-001",
            title="Test Package",
            url="https://example.com",
            source=TechSourceType.GITHUB,
            category=TechCategoryType.PYTHON_PACKAGE,
            discovered_at=datetime.now(),
            popularity_score=85.0,
            quality_score=90.0,
            security_score=80.0,
            compatibility_score=85.0,
            total_score=85.0,
            status=AdoptionStatus.DISCOVERED,
        )

        # バリデーション確認
        assert discovery.id == "test-001"
        assert discovery.total_score == 85.0
        assert discovery.status == AdoptionStatus.DISCOVERED

        logger.info("   ✅ Discovery model validated")

        return True

    except Exception as e:
        logger.error(f"❌ Model test failed: {e}")
        return False


async def test_websocket_manager() -> bool:
    """WebSocketマネージャーテスト"""
    logger.info("\n🧪 Testing WebSocket manager...")

    try:
        from src.tech_auto_adopter.web.websocket import WebSocketManager
        from src.tech_auto_adopter.web.models import RealtimeEvent

        manager = WebSocketManager()

        # 初期状態確認
        assert len(manager.active_connections) == 0
        logger.info("   ✅ Manager initialized")

        # イベント作成テスト
        event = RealtimeEvent(
            event_type="test_event",
            data={"message": "test"},
            message="Test event",
        )

        assert event.event_type == "test_event"
        logger.info("   ✅ Event created")

        return True

    except Exception as e:
        logger.error(f"❌ WebSocket manager test failed: {e}")
        return False


async def test_routes() -> bool:
    """ルートハンドラーテスト"""
    logger.info("\n🧪 Testing route handlers...")

    try:
        from src.tech_auto_adopter.web.routes import discoveries, candidates, pull_requests

        # ルーターの存在確認
        assert discoveries.router is not None
        assert candidates.router is not None
        assert pull_requests.router is not None

        logger.info("   ✅ Discoveries router loaded")
        logger.info("   ✅ Candidates router loaded")
        logger.info("   ✅ Pull requests router loaded")

        return True

    except Exception as e:
        logger.error(f"❌ Routes test failed: {e}")
        return False


async def main() -> int:
    """メイン関数"""
    logger.info("🚀 Tech Auto-Adopter Dashboard Test Suite")
    logger.info("=" * 60)

    results = []

    # 各テストを実行
    results.append(("Imports", await test_imports()))
    results.append(("App Creation", await test_app_creation()))
    results.append(("Models", await test_models()))
    results.append(("WebSocket Manager", await test_websocket_manager()))
    results.append(("Routes", await test_routes()))

    # 結果サマリー
    logger.info("\n" + "=" * 60)
    logger.info("📊 TEST SUMMARY")
    logger.info("=" * 60)

    all_passed = True
    for test_name, passed in results:
        status = "✅ PASSED" if passed else "❌ FAILED"
        logger.info(f"{test_name}: {status}")
        if not passed:
            all_passed = False

    logger.info("=" * 60)

    if all_passed:
        logger.info("\n🎉 All tests passed!")
        logger.info("\n次のコマンドでダッシュボードを起動できます:")
        logger.info("  ./scripts/run-dashboard.sh")
        logger.info("\nまたは:")
        logger.info("  python -m uvicorn src.tech_auto_adopter.web.app:app --reload")
        return 0
    else:
        logger.info("\n❌ Some tests failed")
        return 1


if __name__ == "__main__":
    exit_code = asyncio.run(main())
    sys.exit(exit_code)
