#!/usr/bin/env python3
"""
Tech Auto-Adopter Web Dashboard - FastAPI Application

リアルタイム技術発見・評価ダッシュボード
"""

import logging
import os
import time
from pathlib import Path

from fastapi import FastAPI, Request, Response, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from starlette.middleware.base import BaseHTTPMiddleware

from .cache import get_cache, init_cache, shutdown_cache
from .models import HealthCheckResponse
from .websocket import ws_manager

logger = logging.getLogger(__name__)

# アプリケーション起動時刻
START_TIME = time.time()


class TrailingSlashMiddleware(BaseHTTPMiddleware):
    """
    末尾スラッシュを自動追加するミドルウェア

    /api/repositories?query=... → /api/repositories/?query=...
    """
    async def dispatch(self, request: Request, call_next):
        url = str(request.url)
        path = request.url.path

        # 末尾スラッシュを追加するパスのパターン
        # 現在は全APIエンドポイントが / なしで動作するため空リスト
        paths_requiring_slash = [
            # "/api/repositories",  # 削除: repositories.pyで / なしのエンドポイントを定義済み
        ]

        # 末尾スラッシュを追加すべきか判定
        should_add_slash = False
        for pattern in paths_requiring_slash:
            if path == pattern or (path.startswith(pattern + "?") and not path.endswith("/")):
                should_add_slash = True
                break

        # リダイレクト処理
        if should_add_slash and not path.endswith("/"):
            new_path = pattern + "/"  # パターンマッチしたprefixを使用
            query_string = request.url.query
            if query_string:
                redirect_url = f"{new_path}?{query_string}"
            else:
                redirect_url = new_path

            return RedirectResponse(url=redirect_url, status_code=307)

        response = await call_next(request)
        return response


class CacheControlMiddleware(BaseHTTPMiddleware):
    """
    Cache-Controlヘッダーを自動追加するミドルウェア（Phase 2）

    APIエンドポイントに適切なキャッシュ制御ヘッダーを設定
    """
    async def dispatch(self, request: Request, call_next):
        response = await call_next(request)
        path = request.url.path

        # APIエンドポイントにCache-Controlヘッダーを追加
        if path.startswith("/api/"):
            # 統計系エンドポイント（2分間キャッシュ）
            if "/stats" in path:
                response.headers["Cache-Control"] = "public, max-age=120"
            # データAPIエンドポイント（1分間キャッシュ）
            elif any(endpoint in path for endpoint in ["/discoveries", "/candidates", "/adopted"]):
                response.headers["Cache-Control"] = "public, max-age=60"
            # その他のAPIエンドポイント（キャッシュなし）
            else:
                response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"

        return response


def create_app() -> FastAPI:
    """
    FastAPIアプリケーションを作成

    Returns:
        FastAPI: 設定済みのFastAPIアプリケーション
    """
    app = FastAPI(
        title="Tech Auto-Adopter Dashboard",
        description="Automated Technology Discovery and Adoption Dashboard",
        version="1.0.0",
        docs_url="/api/docs",
        redoc_url="/api/redoc",
        redirect_slashes=True,  # 末尾スラッシュの有無を自動リダイレクト
    )

    # 末尾スラッシュ自動追加ミドルウェア（CORSより先に登録）
    app.add_middleware(TrailingSlashMiddleware)

    # Cache-Controlヘッダー自動追加ミドルウェア（Phase 2）
    app.add_middleware(CacheControlMiddleware)

    # CORS設定
    app.add_middleware(
        CORSMiddleware,
        allow_origins=["*"],  # 本番環境では適切に制限すること
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    # ライフサイクルイベント
    @app.on_event("startup")
    async def startup_event():
        """アプリケーション起動時の初期化"""
        logger.info("🚀 Tech Auto-Adopter Dashboard起動中...")
        await init_cache()
        logger.info("✅ キャッシュシステム初期化完了")

        # Phase 4: 自動翻訳イベントリスナーのセットアップ
        from . import translation_listeners  # noqa: F401
        logger.info("✅ 自動翻訳イベントリスナー初期化完了")

    @app.on_event("shutdown")
    async def shutdown_event():
        """アプリケーション終了時のクリーンアップ"""
        logger.info("⏹️  Tech Auto-Adopter Dashboardを停止中...")
        await shutdown_cache()
        logger.info("✅ キャッシュシステムクリーンアップ完了")

    # 重要: StaticFilesマウントはルート設定より先に行う
    # （FastAPIは先に定義されたルートを優先するため）

    # フロントエンドの静的ファイル配信（Phase 20B統合）
    frontend_dist = Path(__file__).parent.parent.parent.parent / "frontend" / "dist"
    if frontend_dist.exists():
        # Viteビルド成果物のassetsディレクトリをマウント
        assets_dir = frontend_dist / "assets"
        if assets_dir.exists():
            app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")
        logger.info(f"✅ フロントエンド静的ファイル配信: {frontend_dist}")

    # レガシーstatic配信（後方互換性）
    static_dir = Path(__file__).parent / "static"
    if static_dir.exists():
        app.mount("/static", StaticFiles(directory=str(static_dir)), name="static")

    # ルート登録（StaticFilesマウントの後に実行）
    setup_routes(app)

    return app


def setup_routes(app: FastAPI) -> None:
    """
    ルートをセットアップ

    Args:
        app: FastAPIアプリケーション
    """

    @app.get("/dashboard-v2", response_class=HTMLResponse)
    async def dashboard_v2(response: Response) -> str:
        """
        ダッシュボードv2エンドポイント - 新React UI（Phase 20B統合）

        Returns:
            HTML: React アプリケーションのHTML
        """
        # キャッシュ無効化ヘッダー
        response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"

        # Phase 20B: 新しいReactアプリを配信
        frontend_index = (
            Path(__file__).parent.parent.parent.parent / "frontend" / "dist" / "index.html"
        )
        if frontend_index.exists():
            return frontend_index.read_text(encoding="utf-8")

        # フォールバック: レガシーテンプレート
        template_path = Path(__file__).parent / "templates" / "dashboard-v2.html"
        if template_path.exists():
            return template_path.read_text(encoding="utf-8")

        return "<html><body><h1>Dashboard not found</h1></body></html>"

    @app.get("/")
    async def root(response: Response):
        """
        ルートエンドポイント - React SPA

        Returns:
            HTML: React アプリケーションのHTML
        """
        # キャッシュ無効化
        response.headers["Cache-Control"] = "no-cache, no-store, must-revalidate"
        response.headers["Pragma"] = "no-cache"
        response.headers["Expires"] = "0"

        frontend_index = (
            Path(__file__).parent.parent.parent.parent / "frontend" / "dist" / "index.html"
        )
        if frontend_index.exists():
            return HTMLResponse(content=frontend_index.read_text(encoding="utf-8"))

        return RedirectResponse(url="/dashboard-v2", status_code=302)

    @app.get("/dashboard-v1", response_class=HTMLResponse)
    async def dashboard_v1() -> str:
        """
        レガシーダッシュボード（v1） - 互換性維持用

        Returns:
            HTML: ダッシュボードv1のHTML
        """
        return """
        <!DOCTYPE html>
        <html lang="ja">
        <head>
            <meta charset="UTF-8">
            <meta name="viewport" content="width=device-width, initial-scale=1.0">
            <title>Tech Auto-Adopter Dashboard</title>
            <style>
                * {
                    margin: 0;
                    padding: 0;
                    box-sizing: border-box;
                }

                body {
                    font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Oxygen, Ubuntu, Cantarell, sans-serif;
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                    min-height: 100vh;
                    padding: 20px;
                }

                .container {
                    max-width: 1400px;
                    margin: 0 auto;
                }

                header {
                    background: rgba(255, 255, 255, 0.95);
                    padding: 30px;
                    border-radius: 16px;
                    box-shadow: 0 8px 32px rgba(0, 0, 0, 0.1);
                    margin-bottom: 30px;
                    backdrop-filter: blur(10px);
                }

                h1 {
                    color: #333;
                    font-size: 2.5rem;
                    margin-bottom: 10px;
                    display: flex;
                    align-items: center;
                    gap: 15px;
                }

                .badge {
                    display: inline-block;
                    padding: 6px 16px;
                    border-radius: 20px;
                    font-size: 0.875rem;
                    font-weight: 600;
                    background: linear-gradient(135deg, #10b981 0%, #059669 100%);
                    color: white;
                    animation: pulse 2s infinite;
                }

                @keyframes pulse {
                    0%, 100% { opacity: 1; }
                    50% { opacity: 0.7; }
                }

                .tabs {
                    display: flex;
                    gap: 10px;
                    margin-bottom: 30px;
                    flex-wrap: wrap;
                }

                .tab-button {
                    background: rgba(255, 255, 255, 0.9);
                    border: none;
                    padding: 12px 24px;
                    border-radius: 12px;
                    font-size: 1rem;
                    font-weight: 600;
                    cursor: pointer;
                    transition: all 0.3s ease;
                    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
                }

                .tab-button:hover {
                    transform: translateY(-2px);
                    box-shadow: 0 6px 20px rgba(0, 0, 0, 0.15);
                }

                .tab-button.active {
                    background: linear-gradient(135deg, #667eea 0%, #764ba2 100%);
                    color: white;
                }

                .tab-content {
                    display: none;
                    background: rgba(255, 255, 255, 0.95);
                    padding: 30px;
                    border-radius: 16px;
                    box-shadow: 0 8px 32px rgba(0, 0, 0, 0.1);
                    backdrop-filter: blur(10px);
                    animation: fadeIn 0.3s ease;
                }

                .tab-content.active {
                    display: block;
                }

                @keyframes fadeIn {
                    from { opacity: 0; transform: translateY(10px); }
                    to { opacity: 1; transform: translateY(0); }
                }

                .card-grid {
                    display: grid;
                    grid-template-columns: repeat(auto-fill, minmax(300px, 1fr));
                    gap: 20px;
                    margin-top: 20px;
                }

                .card {
                    background: white;
                    padding: 20px;
                    border-radius: 12px;
                    box-shadow: 0 4px 12px rgba(0, 0, 0, 0.1);
                    transition: all 0.3s ease;
                }

                .card:hover {
                    transform: translateY(-4px);
                    box-shadow: 0 8px 24px rgba(0, 0, 0, 0.15);
                }

                .card h3 {
                    color: #667eea;
                    margin-bottom: 15px;
                    font-size: 1.25rem;
                }

                .link-list {
                    list-style: none;
                }

                .link-list li {
                    margin-bottom: 12px;
                }

                .link-list a {
                    color: #667eea;
                    text-decoration: none;
                    font-weight: 500;
                    display: flex;
                    align-items: center;
                    gap: 8px;
                    transition: all 0.2s ease;
                }

                .link-list a:hover {
                    color: #764ba2;
                    transform: translateX(5px);
                }

                .link-list a::before {
                    content: "→";
                    font-weight: bold;
                }

                .description {
                    color: #666;
                    font-size: 0.875rem;
                    margin-left: 20px;
                }

                code {
                    background: #f3f4f6;
                    padding: 4px 8px;
                    border-radius: 6px;
                    font-family: 'Monaco', 'Courier New', monospace;
                    font-size: 0.875rem;
                    color: #e11d48;
                }

                @media (max-width: 768px) {
                    h1 {
                        font-size: 1.75rem;
                    }

                    .card-grid {
                        grid-template-columns: 1fr;
                    }

                    .tabs {
                        flex-direction: column;
                    }

                    .tab-button {
                        width: 100%;
                    }
                }
            </style>
        </head>
        <body>
            <div class="container">
                <header>
                    <h1>
                        🚀 Tech Auto-Adopter Dashboard
                        <span class="badge">ONLINE</span>
                    </h1>
                    <p style="color: #666; margin-top: 10px;">最新技術の自動発見・評価・導入システム</p>
                </header>

                <div class="tabs">
                    <button class="tab-button active" onclick="showTab('api')">📡 API Endpoints</button>
                    <button class="tab-button" onclick="showTab('youtube')">🎥 YouTube</button>
                    <button class="tab-button" onclick="showTab('notifications')">🔔 通知</button>
                    <button class="tab-button" onclick="showTab('docs')">📚 ドキュメント</button>
                    <button class="tab-button" onclick="showTab('system')">⚙️ システム</button>
                </div>

                <div id="api" class="tab-content active">
                    <div class="card-grid">
                        <div class="card">
                            <h3>🔍 発見・評価</h3>
                            <ul class="link-list">
                                <li><a href="/view/discoveries">📋 発見技術一覧</a><div class="description">見やすいUI表示</div></li>
                                <li><a href="/view/candidates">✅ 導入候補一覧</a><div class="description">テスト済み候補</div></li>
                                <li><a href="/api/discoveries">/api/discoveries (JSON)</a><div class="description">API生データ</div></li>
                                <li><a href="/api/candidates">/api/candidates (JSON)</a><div class="description">API生データ</div></li>
                            </ul>
                        </div>

                        <div class="card">
                            <h3>🔗 GitHub統合</h3>
                            <ul class="link-list">
                                <li><a href="/api/pull-requests">/api/pull-requests</a><div class="description">PR一覧</div></li>
                            </ul>
                        </div>
                    </div>
                </div>

                <div id="youtube" class="tab-content">
                    <div class="card-grid">
                        <div class="card">
                            <h3>📊 YouTube評価</h3>
                            <ul class="link-list">
                                <li><a href="/api/youtube/evaluations">/api/youtube/evaluations</a><div class="description">評価一覧</div></li>
                                <li><a href="/api/youtube/candidates">/api/youtube/candidates</a><div class="description">高スコア候補</div></li>
                                <li><a href="/api/youtube/adopted">/api/youtube/adopted</a><div class="description">自動採用済みURL</div></li>
                            </ul>
                        </div>

                        <div class="card">
                            <h3>📈 YouTube統計</h3>
                            <ul class="link-list">
                                <li><a href="/api/youtube/stats">/api/youtube/stats</a><div class="description">統計情報</div></li>
                            </ul>
                        </div>
                    </div>
                </div>

                <div id="notifications" class="tab-content">
                    <div class="card-grid">
                        <div class="card">
                            <h3>🔔 通知管理</h3>
                            <ul class="link-list">
                                <li><a href="/api/notifications/history">/api/notifications/history</a><div class="description">通知履歴</div></li>
                                <li><a href="/api/notifications/stats">/api/notifications/stats</a><div class="description">通知統計</div></li>
                                <li><a href="/api/notifications/recent">/api/notifications/recent</a><div class="description">最近の通知</div></li>
                            </ul>
                        </div>
                    </div>
                </div>

                <div id="docs" class="tab-content">
                    <div class="card-grid">
                        <div class="card">
                            <h3>📖 APIドキュメント</h3>
                            <ul class="link-list">
                                <li><a href="/api/docs">/api/docs</a><div class="description">Swagger UI - インタラクティブAPI</div></li>
                                <li><a href="/api/redoc">/api/redoc</a><div class="description">ReDoc - 読みやすいドキュメント</div></li>
                            </ul>
                        </div>
                    </div>
                </div>

                <div id="system" class="tab-content">
                    <div class="card-grid">
                        <div class="card">
                            <h3>⚙️ システム情報</h3>
                            <ul class="link-list">
                                <li><a href="/health">/health</a><div class="description">ヘルスチェック</div></li>
                                <li><a href="/api/cache/stats">/api/cache/stats</a><div class="description">キャッシュ統計</div></li>
                            </ul>
                        </div>

                        <div class="card">
                            <h3>🔌 WebSocket</h3>
                            <p style="margin-top: 10px; color: #666;">リアルタイム接続:</p>
                            <code style="display: block; margin-top: 10px;">ws://localhost:8100/ws/realtime</code>
                        </div>
                    </div>
                </div>
            </div>

            <script>
                function showTab(tabId) {
                    // すべてのタブとコンテンツを非アクティブに
                    document.querySelectorAll('.tab-button').forEach(btn => {
                        btn.classList.remove('active');
                    });
                    document.querySelectorAll('.tab-content').forEach(content => {
                        content.classList.remove('active');
                    });

                    // 選択されたタブをアクティブに
                    event.target.classList.add('active');
                    document.getElementById(tabId).classList.add('active');
                }
            </script>
        </body>
        </html>
        """

    @app.get("/view/discoveries", response_class=HTMLResponse)
    async def view_discoveries() -> str:
        """
        発見技術一覧のHTMLビュー

        Returns:
            HTML: 発見技術一覧ページ
        """
        template_path = Path(__file__).parent / "templates" / "discoveries.html"
        return template_path.read_text(encoding="utf-8")

    @app.get("/view/candidates", response_class=HTMLResponse)
    async def view_candidates() -> str:
        """
        導入候補一覧のHTMLビュー

        Returns:
            HTML: 導入候補一覧ページ
        """
        template_path = Path(__file__).parent / "templates" / "candidates.html"
        return template_path.read_text(encoding="utf-8")

    @app.get("/health", response_model=HealthCheckResponse)
    async def health_check() -> HealthCheckResponse:
        """
        ヘルスチェックエンドポイント

        Returns:
            HealthCheckResponse: ヘルスチェック結果
        """
        uptime = time.time() - START_TIME
        return HealthCheckResponse(
            status="ok",
            version="1.0.0",
            uptime_seconds=uptime,
        )

    @app.websocket("/ws/realtime")
    async def websocket_endpoint(websocket: WebSocket) -> None:
        """
        WebSocketエンドポイント - リアルタイム更新

        Args:
            websocket: WebSocket接続
        """
        await ws_manager.connect(websocket)
        try:
            while True:
                # クライアントからのメッセージを受信
                data = await websocket.receive_json()
                await ws_manager.handle_client_message(data, websocket)
        except WebSocketDisconnect:
            ws_manager.disconnect(websocket)
        except Exception as e:
            logger.error(f"WebSocket error: {e}")
            ws_manager.disconnect(websocket)

    @app.get("/api/cache/stats")
    async def get_cache_stats():
        """
        キャッシュ統計情報を取得（Phase 2: 翻訳統計と統合）

        Returns:
            dict: APIキャッシュと翻訳キャッシュの統合統計データ
        """
        from .routes.translate import translation_stats

        cache = get_cache()
        api_cache_stats = cache.get_stats()

        # 翻訳統計を統合
        total_translation_requests = translation_stats["total_requests"]
        translation_cache_hits = translation_stats["db_hits"] + translation_stats["memory_hits"]
        translation_cache_rate = (
            (translation_cache_hits / total_translation_requests * 100)
            if total_translation_requests > 0
            else 0.0
        )

        return {
            "api_cache": api_cache_stats,
            "translation_cache": {
                "total_requests": total_translation_requests,
                "db_hits": translation_stats["db_hits"],
                "memory_hits": translation_stats["memory_hits"],
                "api_calls": translation_stats["api_calls"],
                "cache_hit_rate": f"{translation_cache_rate:.2f}%",
                "api_reduction_rate": f"{translation_cache_rate:.2f}%",
            },
            "summary": {
                "total_api_cache_requests": api_cache_stats["total_requests"],
                "total_translation_requests": total_translation_requests,
                "combined_cache_hit_rate": f"{(api_cache_stats['total_requests'] + translation_cache_hits) / (api_cache_stats['total_requests'] + total_translation_requests) * 100:.2f}%"
                if (api_cache_stats['total_requests'] + total_translation_requests) > 0
                else "0.00%",
            },
        }

    @app.post("/api/cache/invalidate")
    async def invalidate_cache(pattern: str | None = None):
        """
        キャッシュを無効化

        Args:
            pattern: パターン（オプション）

        Returns:
            dict: 無効化結果
        """
        cache = get_cache()
        cache.invalidate(pattern)
        return {
            "success": True,
            "message": f"Cache invalidated{' for pattern: ' + pattern if pattern else ' (all)'}",
        }

    # APIルートを登録
    from .routes import (
        adopted,
        candidates,
        contributions,
        discoveries,
        export,
        extensions,
        favorites,
        github,
        news,
        notifications,
        pull_requests,
        repositories,
        tips,
        translate,
        updates,
        youtube,
    )

    app.include_router(discoveries.router, prefix="/api", tags=["discoveries"])
    app.include_router(repositories.router, prefix="/api", tags=["repositories"])
    app.include_router(candidates.router, prefix="/api", tags=["candidates"])
    app.include_router(adopted.router, tags=["adopted"])  # プレフィックスは/api/adoptedで既に定義済み
    app.include_router(pull_requests.router, prefix="/api", tags=["pull-requests"])
    app.include_router(export.router, tags=["export"])  # プレフィックスは/api/exportで既に定義済み
    app.include_router(youtube.router, prefix="/api", tags=["youtube"])
    app.include_router(notifications.router, prefix="/api", tags=["notifications"])
    app.include_router(news.router, prefix="/api", tags=["news"])
    app.include_router(github.router, prefix="/api", tags=["github"])
    app.include_router(extensions.router, tags=["extensions"])
    app.include_router(translate.router, prefix="/api", tags=["translate"])  # Phase 14-D: 翻訳API
    # Phase 18: 新規APIルーター
    app.include_router(updates.router, tags=["updates"])  # Phase 18: 更新履歴API
    app.include_router(contributions.router, tags=["contributions"])  # Phase 18: GitHub貢献管理API (/api/contributions)
    # Phase 3: Tips API
    app.include_router(tips.router, prefix="/api", tags=["tips"])  # Phase 3: 実践的Tips管理API
    # Phase 8.1: Favorites API
    app.include_router(favorites.router, prefix="/api", tags=["favorites"])  # Phase 8.1: お気に入り管理API

    # Phase 20B: ダッシュボード専用ルート（React SPAを使用）
    @app.get("/dashboard")
    async def dashboard_route():
        """
        ダッシュボードページ - React SPAを返す
        """
        # Reactアプリのindex.htmlパス
        index_path = Path(__file__).parent.parent.parent.parent / "frontend" / "dist" / "index.html"

        # 強力なキャッシュ無効化ヘッダー
        cache_headers = {
            "Cache-Control": "no-cache, no-store, must-revalidate, max-age=0",
            "Pragma": "no-cache",
            "Expires": "0",
            "X-Content-Type-Options": "nosniff",
        }

        if index_path.exists():
            return HTMLResponse(
                content=index_path.read_text(encoding="utf-8"),
                headers=cache_headers
            )

        return HTMLResponse(
            content="<html><body><h1>Dashboard not found. Please run 'npm run build' in frontend directory.</h1></body></html>",
            status_code=404,
            headers=cache_headers
        )

    # Phase 20B: SPA フォールバックルート（すべてのAPIルートより後、StaticFilesマウント後に配置）
    @app.get("/{full_path:path}")
    async def spa_fallback(full_path: str):
        """
        SPAフォールバック - React Routerのクライアントサイドルーティング対応

        /api/* 以外のすべてのパスをReact SPAのindex.htmlにフォールバック
        /assets/* と /static/* はapp.mount()で先に処理されるためここには到達しない
        """
        # APIパスとFastAPI特別パスはSPAフォールバックから除外
        # これらのパスは登録されたAPIルートで処理されるべき
        # full_pathにはスラッシュが含まれない場合があるため、両方チェック
        excluded_prefixes = ["api/", "api", "docs", "redoc", "openapi.json", "websocket"]

        # APIパスまたは特別パスの場合は、このフォールバックをスキップ
        # FastAPIの登録されたルートが優先されるため、ここでは何もしない
        # ルートが見つからない場合は、FastAPIのデフォルトの404が返される
        is_api_path = any(full_path.startswith(prefix) or full_path == prefix for prefix in excluded_prefixes)
        if is_api_path:
            # APIパスなので、登録されたAPIルートに処理を委譲
            # ルートが見つからない場合は404が返される（ここでは何もしない）
            from fastapi import HTTPException
            raise HTTPException(status_code=404, detail="Not Found")

        # API以外のパスの場合は、React SPAのindex.htmlを返す
        frontend_index = (
            Path(__file__).parent.parent.parent.parent / "frontend" / "dist" / "index.html"
        )

        # 強力なキャッシュ無効化ヘッダー
        cache_headers = {
            "Cache-Control": "no-cache, no-store, must-revalidate, max-age=0",
            "Pragma": "no-cache",
            "Expires": "0",
            "X-Content-Type-Options": "nosniff",
        }

        if frontend_index.exists():
            return HTMLResponse(
                content=frontend_index.read_text(encoding="utf-8"),
                headers=cache_headers
            )

        return HTMLResponse(
            content="<html><body><h1>Page not found</h1></body></html>",
            status_code=404,
            headers=cache_headers
        )


# アプリケーションインスタンス
app = create_app()


if __name__ == "__main__":
    import uvicorn

    uvicorn.run(
        "src.tech_auto_adopter.web.app:app",
        host="0.0.0.0",  # noqa: S104 - 開発環境用、本番では適切に設定
        port=int(os.getenv("DASHBOARD_PORT", "8100")),  # 環境変数から取得、デフォルト8100
        reload=True,
        log_level="info",
    )
