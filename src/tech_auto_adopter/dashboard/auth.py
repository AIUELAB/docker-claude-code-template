#!/usr/bin/env python3
"""
認証ミドルウェア

本番環境用のBasic認証実装
"""

import os
import secrets
from typing import Optional

from fastapi import HTTPException, Request, status
from fastapi.security import HTTPBasic, HTTPBasicCredentials


security = HTTPBasic()


def get_auth_credentials() -> tuple[str, str]:
    """
    環境変数から認証情報を取得

    Returns:
        tuple[str, str]: (username, password)
    """
    username = os.getenv("DASHBOARD_USERNAME", "admin")
    password = os.getenv("DASHBOARD_PASSWORD")

    if not password:
        # パスワードが設定されていない場合は警告
        import logging
        logger = logging.getLogger(__name__)
        logger.warning("DASHBOARD_PASSWORD not set. Using default password. THIS IS INSECURE!")
        password = "changeme123"  # デフォルト（本番では必ず変更）

    return username, password


def verify_credentials(credentials: HTTPBasicCredentials) -> bool:
    """
    認証情報を検証

    Args:
        credentials: HTTPBasic認証情報

    Returns:
        bool: 認証成功ならTrue
    """
    username, password = get_auth_credentials()

    # タイミング攻撃対策のため、secrets.compare_digest を使用
    correct_username = secrets.compare_digest(credentials.username, username)
    correct_password = secrets.compare_digest(credentials.password, password)

    return correct_username and correct_password


async def verify_auth(request: Request) -> None:
    """
    リクエストの認証を検証（ミドルウェア用）

    Args:
        request: FastAPIリクエスト

    Raises:
        HTTPException: 認証失敗時
    """
    # 開発環境では認証をスキップ
    if os.getenv("ENVIRONMENT", "development") == "development":
        return

    # ヘルスチェックエンドポイントは認証不要
    if request.url.path == "/health":
        return

    # Basic認証ヘッダーのチェック
    auth_header = request.headers.get("Authorization")
    if not auth_header or not auth_header.startswith("Basic "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Unauthorized",
            headers={"WWW-Authenticate": "Basic"},
        )

    # 認証情報の抽出と検証
    import base64
    try:
        auth_data = base64.b64decode(auth_header.split(" ")[1]).decode("utf-8")
        username, password = auth_data.split(":", 1)
        credentials = HTTPBasicCredentials(username=username, password=password)

        if not verify_credentials(credentials):
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid credentials",
                headers={"WWW-Authenticate": "Basic"},
            )
    except Exception:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid authorization header",
            headers={"WWW-Authenticate": "Basic"},
        )


class AuthMiddleware:
    """
    認証ミドルウェアクラス
    """

    def __init__(self, app):
        self.app = app

    async def __call__(self, scope, receive, send):
        """
        ASGI アプリケーション呼び出し
        """
        if scope["type"] == "http":
            request = Request(scope, receive)

            # 開発環境または静的ファイルは認証不要
            if (
                os.getenv("ENVIRONMENT", "development") == "development"
                or request.url.path.startswith("/static")
                or request.url.path == "/health"
            ):
                await self.app(scope, receive, send)
                return

            # Basic認証チェック
            auth_header = request.headers.get("Authorization", "")
            if not auth_header.startswith("Basic "):
                # 401 Unauthorized レスポンス
                response_body = b"Unauthorized"
                await send({
                    "type": "http.response.start",
                    "status": 401,
                    "headers": [
                        [b"content-type", b"text/plain"],
                        [b"www-authenticate", b"Basic realm=\"Dashboard\""],
                    ],
                })
                await send({
                    "type": "http.response.body",
                    "body": response_body,
                })
                return

            # 認証情報検証
            import base64
            try:
                auth_data = base64.b64decode(auth_header.split(" ")[1]).decode("utf-8")
                username, password = auth_data.split(":", 1)
                credentials = HTTPBasicCredentials(username=username, password=password)

                if not verify_credentials(credentials):
                    raise ValueError("Invalid credentials")
            except Exception:
                # 401 Unauthorized レスポンス
                response_body = b"Invalid credentials"
                await send({
                    "type": "http.response.start",
                    "status": 401,
                    "headers": [
                        [b"content-type", b"text/plain"],
                        [b"www-authenticate", b"Basic realm=\"Dashboard\""],
                    ],
                })
                await send({
                    "type": "http.response.body",
                    "body": response_body,
                })
                return

        # 認証成功、次のミドルウェアへ
        await self.app(scope, receive, send)
