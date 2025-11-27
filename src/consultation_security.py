#!/usr/bin/env python3
"""
協議システムエンタープライズセキュリティ

このモジュールはエンタープライズ環境で協議システムを
安全に運用するためのセキュリティ機能を提供します。
"""

import asyncio
import base64
import json
import logging
import re
import secrets
from collections.abc import Callable
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
from enum import Enum
from functools import wraps
from pathlib import Path
from typing import Any

import aiofiles
import jwt
from cryptography.fernet import Fernet
from cryptography.hazmat.backends import default_backend
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2

# ロギング設定
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ===========================================
# セキュリティ設定
# ===========================================


class SecurityLevel(Enum):
    """セキュリティレベル"""

    LOW = 1  # 開発環境
    MEDIUM = 2  # ステージング環境
    HIGH = 3  # 本番環境
    CRITICAL = 4  # 規制対象環境（HIPAA, PCI-DSS等）


@dataclass
class SecurityConfig:
    """セキュリティ設定"""

    level: SecurityLevel
    encryption_enabled: bool
    audit_logging: bool
    rate_limiting: bool
    ip_whitelist: list[str]
    max_request_size: int  # bytes
    session_timeout: int  # seconds
    require_mfa: bool
    sensitive_data_patterns: list[str]


# デフォルトセキュリティ設定
DEFAULT_SECURITY_CONFIG = SecurityConfig(
    level=SecurityLevel.HIGH,
    encryption_enabled=True,
    audit_logging=True,
    rate_limiting=True,
    ip_whitelist=[],
    max_request_size=10 * 1024 * 1024,  # 10MB
    session_timeout=3600,  # 1 hour
    require_mfa=False,
    sensitive_data_patterns=[
        r"\b[A-Za-z0-9._%+-]+@[A-Za-z0-9.-]+\.[A-Z|a-z]{2,}\b",  # Email
        r"\b\d{3}-\d{2}-\d{4}\b",  # SSN
        r"\b\d{16}\b",  # Credit card
        r"(?i)(password|passwd|pwd|api[_-]?key|token|secret)[\s]*[:=][\s]*[^\s]+",
    ],
)

# ===========================================
# 暗号化
# ===========================================


class EncryptionManager:
    """暗号化管理"""

    def __init__(self, master_key: str | None = None) -> None:
        if master_key:
            self.master_key = master_key.encode()
        else:
            self.master_key = Fernet.generate_key()

        self.cipher_suite = Fernet(self.master_key)

    def encrypt(self, data: str) -> str:
        """データ暗号化"""
        encrypted = self.cipher_suite.encrypt(data.encode())
        return base64.b64encode(encrypted).decode()

    def decrypt(self, encrypted_data: str) -> str:
        """データ復号化"""
        decoded = base64.b64decode(encrypted_data.encode())
        decrypted = self.cipher_suite.decrypt(decoded)
        return decrypted.decode()

    def encrypt_dict(self, data: dict[str, Any]) -> str:
        """辞書データ暗号化"""
        json_str = json.dumps(data)
        return self.encrypt(json_str)

    def decrypt_dict(self, encrypted_data: str) -> dict[str, Any]:
        """辞書データ復号化"""
        json_str = self.decrypt(encrypted_data)
        return json.loads(json_str)

    @staticmethod
    def generate_key_from_password(password: str, salt: bytes) -> bytes:
        """パスワードからキー生成"""
        kdf = PBKDF2(
            algorithm=hashes.SHA256(),
            length=32,
            salt=salt,
            iterations=100000,
            backend=default_backend(),
        )
        key = base64.urlsafe_b64encode(kdf.derive(password.encode()))
        return key


# ===========================================
# 認証・認可
# ===========================================


@dataclass
class User:
    """ユーザーモデル"""

    id: str
    username: str
    email: str
    roles: list[str]
    permissions: list[str]
    mfa_enabled: bool
    last_login: datetime | None


class AuthenticationManager:
    """認証管理"""

    def __init__(self, secret_key: str) -> None:
        self.secret_key = secret_key
        self.sessions: dict[str, dict[str, Any]] = {}
        self.failed_attempts: dict[str, list[datetime]] = {}
        self.max_failed_attempts = 5
        self.lockout_duration = timedelta(minutes=30)

    def create_token(self, user: User, expires_delta: timedelta = timedelta(hours=1)) -> str:
        """JWTトークン生成"""
        expire = datetime.utcnow() + expires_delta
        payload = {
            "sub": user.id,
            "username": user.username,
            "roles": user.roles,
            "exp": expire,
            "iat": datetime.utcnow(),
            "jti": secrets.token_urlsafe(16),  # JWT ID
        }

        token = jwt.encode(payload, self.secret_key, algorithm="HS256")
        return token

    def verify_token(self, token: str) -> dict[str, Any] | None:
        """トークン検証"""
        try:
            payload = jwt.decode(token, self.secret_key, algorithms=["HS256"])

            # トークン無効化チェック
            if self._is_token_blacklisted(payload.get("jti")):
                return None

            return payload
        except jwt.ExpiredSignatureError:
            logger.warning("Expired token")
            return None
        except jwt.InvalidTokenError as e:
            logger.warning(f"Invalid token: {e}")
            return None

    def check_permission(self, user: User, required_permission: str) -> bool:
        """権限チェック"""
        return required_permission in user.permissions

    def check_role(self, user: User, required_role: str) -> bool:
        """ロールチェック"""
        return required_role in user.roles

    def record_failed_attempt(self, identifier: str) -> None:
        """失敗試行記録"""
        if identifier not in self.failed_attempts:
            self.failed_attempts[identifier] = []

        self.failed_attempts[identifier].append(datetime.utcnow())

        # 古い記録を削除
        cutoff_time = datetime.utcnow() - self.lockout_duration
        self.failed_attempts[identifier] = [
            attempt for attempt in self.failed_attempts[identifier] if attempt > cutoff_time
        ]

    def is_locked_out(self, identifier: str) -> bool:
        """ロックアウト状態チェック"""
        if identifier not in self.failed_attempts:
            return False

        recent_attempts = self.failed_attempts[identifier]
        return len(recent_attempts) >= self.max_failed_attempts

    def _is_token_blacklisted(self, jti: str) -> bool:
        """トークンブラックリストチェック"""
        # 実装: Redis等でブラックリスト管理
        return False


# ===========================================
# データサニタイズ
# ===========================================


class DataSanitizer:
    """データサニタイザー"""

    def __init__(self, config: SecurityConfig) -> None:
        self.config = config
        self.sensitive_patterns = [
            re.compile(pattern) for pattern in config.sensitive_data_patterns
        ]

    def sanitize(self, data: Any) -> Any:
        """データサニタイズ"""
        if isinstance(data, str):
            return self._sanitize_string(data)
        elif isinstance(data, dict):
            return self._sanitize_dict(data)
        elif isinstance(data, list):
            return [self.sanitize(item) for item in data]
        else:
            return data

    def _sanitize_string(self, text: str) -> str:
        """文字列サニタイズ"""
        sanitized = text

        # センシティブデータをマスク
        for pattern in self.sensitive_patterns:
            sanitized = pattern.sub("[REDACTED]", sanitized)

        # SQLインジェクション対策
        sql_keywords = ["DROP", "DELETE", "INSERT", "UPDATE", "SELECT", "UNION"]
        for keyword in sql_keywords:
            sanitized = re.sub(
                rf"\b{keyword}\b", f"[{keyword}_BLOCKED]", sanitized, flags=re.IGNORECASE
            )

        # XSS対策
        sanitized = sanitized.replace("<", "&lt;").replace(">", "&gt;")

        return sanitized

    def _sanitize_dict(self, data: dict[str, Any]) -> dict[str, Any]:
        """辞書データサニタイズ"""
        sanitized = {}

        sensitive_keys = ["password", "token", "api_key", "secret", "credential"]

        for key, value in data.items():
            # センシティブなキーをマスク
            if any(sk in key.lower() for sk in sensitive_keys):
                sanitized[key] = "[REDACTED]"
            else:
                sanitized[key] = self.sanitize(value)

        return sanitized

    def validate_input(self, data: str, input_type: str = "general") -> tuple[bool, str | None]:
        """入力検証"""
        validators = {
            "email": r"^[a-zA-Z0-9._%+-]+@[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}$",
            "url": r"^https?://[a-zA-Z0-9.-]+\.[a-zA-Z]{2,}",
            "alphanumeric": r"^[a-zA-Z0-9]+$",
            "general": r"^[^<>&]*$",  # 基本的なXSS文字を除外
        }

        pattern = validators.get(input_type, validators["general"])

        if re.match(pattern, data):
            return True, None
        else:
            return False, f"Invalid {input_type} format"


# ===========================================
# 監査ログ
# ===========================================


@dataclass
class AuditLog:
    """監査ログエントリー"""

    timestamp: datetime
    user_id: str
    action: str
    resource: str
    ip_address: str
    user_agent: str
    success: bool
    details: dict[str, Any]


class AuditLogger:
    """監査ロガー"""

    def __init__(self, log_dir: Path = Path("audit_logs")) -> None:
        self.log_dir = log_dir
        self.log_dir.mkdir(exist_ok=True)
        self.current_log_file = None
        self.encryption_manager = None

    def enable_encryption(self, encryption_manager: EncryptionManager) -> None:
        """ログ暗号化有効化"""
        self.encryption_manager = encryption_manager

    async def log(self, audit_log: AuditLog) -> None:
        """監査ログ記録"""
        log_entry = asdict(audit_log)
        log_entry["timestamp"] = audit_log.timestamp.isoformat()

        # サニタイズ
        sanitizer = DataSanitizer(DEFAULT_SECURITY_CONFIG)
        log_entry = sanitizer.sanitize(log_entry)

        # 暗号化
        if self.encryption_manager:
            log_data = self.encryption_manager.encrypt_dict(log_entry)
        else:
            log_data = json.dumps(log_entry)

        # ファイルに書き込み
        log_file = self.log_dir / f"audit_{datetime.now().strftime('%Y%m%d')}.log"

        async with asyncio.Lock():
            async with aiofiles.open(log_file, "a") as f:
                await f.write(log_data + "\n")

    async def search_logs(self, criteria: dict[str, Any]) -> list[AuditLog]:
        """ログ検索"""
        logs = []

        for log_file in self.log_dir.glob("audit_*.log"):
            async with aiofiles.open(log_file) as f:
                content = await f.read()
                for line in content.splitlines():
                    if self.encryption_manager:
                        log_entry = self.encryption_manager.decrypt_dict(line.strip())
                    else:
                        log_entry = json.loads(line.strip())

                    # 条件マッチング
                    if self._matches_criteria(log_entry, criteria):
                        logs.append(self._dict_to_audit_log(log_entry))

        return logs

    def _matches_criteria(self, log_entry: dict[str, Any], criteria: dict[str, Any]) -> bool:
        """条件マッチング"""
        for key, value in criteria.items():
            if key not in log_entry or log_entry[key] != value:
                return False
        return True

    def _dict_to_audit_log(self, data: dict[str, Any]) -> AuditLog:
        """辞書からAuditLogへ変換"""
        data["timestamp"] = datetime.fromisoformat(data["timestamp"])
        return AuditLog(**data)


# ===========================================
# レート制限
# ===========================================


class RateLimiter:
    """レート制限"""

    def __init__(self, max_requests: int = 100, window_seconds: int = 60) -> None:
        self.max_requests = max_requests
        self.window_seconds = window_seconds
        self.requests: dict[str, list[datetime]] = {}

    def check_limit(self, identifier: str) -> tuple[bool, int | None]:
        """レート制限チェック"""
        now = datetime.utcnow()
        window_start = now - timedelta(seconds=self.window_seconds)

        if identifier not in self.requests:
            self.requests[identifier] = []

        # 古いリクエストを削除
        self.requests[identifier] = [
            req_time for req_time in self.requests[identifier] if req_time > window_start
        ]

        # 制限チェック
        if len(self.requests[identifier]) >= self.max_requests:
            # 次のリクエストが可能になるまでの秒数
            oldest_request = min(self.requests[identifier])
            retry_after = int(
                (oldest_request + timedelta(seconds=self.window_seconds) - now).total_seconds()
            )
            return False, retry_after

        # リクエスト記録
        self.requests[identifier].append(now)
        return True, None


# ===========================================
# セキュリティデコレータ
# ===========================================


def require_authentication(f) -> Callable:
    """認証要求デコレータ"""

    @wraps(f)
    async def decorated_function(*args, **kwargs):
        # トークンチェック（実装簡略化）
        token = kwargs.get("token")
        if not token:
            raise PermissionError("Authentication required")
        return await f(*args, **kwargs)

    return decorated_function


def require_permission(permission: str) -> Callable:
    """権限要求デコレータ"""

    def decorator(f):
        @wraps(f)
        async def decorated_function(*args, **kwargs):
            user = kwargs.get("user")
            if not user or permission not in user.permissions:
                raise PermissionError(f"Permission '{permission}' required")
            return await f(*args, **kwargs)

        return decorated_function

    return decorator


def rate_limit(max_requests: int = 100, window_seconds: int = 60) -> Callable:
    """レート制限デコレータ"""
    limiter = RateLimiter(max_requests, window_seconds)

    def decorator(f):
        @wraps(f)
        async def decorated_function(*args, **kwargs):
            identifier = kwargs.get("user_id", "anonymous")
            allowed, retry_after = limiter.check_limit(identifier)

            if not allowed:
                raise Exception(f"Rate limit exceeded. Retry after {retry_after} seconds")

            return await f(*args, **kwargs)

        return decorated_function

    return decorator


def audit_log(action: str) -> Callable:
    """監査ログデコレータ"""

    def decorator(f):
        @wraps(f)
        async def decorated_function(*args, **kwargs):
            audit_logger = AuditLogger()
            user_id = kwargs.get("user_id", "system")

            try:
                result = await f(*args, **kwargs)

                # 成功ログ
                await audit_logger.log(
                    AuditLog(
                        timestamp=datetime.utcnow(),
                        user_id=user_id,
                        action=action,
                        resource=f.__name__,
                        ip_address=kwargs.get("ip_address", "unknown"),
                        user_agent=kwargs.get("user_agent", "unknown"),
                        success=True,
                        details={"result": "success"},
                    )
                )

                return result

            except Exception as e:
                # 失敗ログ
                await audit_logger.log(
                    AuditLog(
                        timestamp=datetime.utcnow(),
                        user_id=user_id,
                        action=action,
                        resource=f.__name__,
                        ip_address=kwargs.get("ip_address", "unknown"),
                        user_agent=kwargs.get("user_agent", "unknown"),
                        success=False,
                        details={"error": str(e)},
                    )
                )
                raise

        return decorated_function

    return decorator


# ===========================================
# セキュア協議システム
# ===========================================


class SecureConsultationSystem:
    """セキュア協議システム"""

    def __init__(self, config: SecurityConfig) -> None:
        self.config = config
        self.encryption_manager = EncryptionManager()
        self.auth_manager = AuthenticationManager(secrets.token_urlsafe(32))
        self.sanitizer = DataSanitizer(config)
        self.audit_logger = AuditLogger()
        self.rate_limiter = RateLimiter()

        if config.encryption_enabled:
            self.audit_logger.enable_encryption(self.encryption_manager)

    @require_authentication
    @require_permission("consultation.execute")
    @rate_limit(max_requests=50, window_seconds=60)
    @audit_log("consultation_request")
    async def secure_consultation(self, task: str, user: User, **kwargs) -> dict[str, Any]:
        """セキュア協議実行"""
        # 入力サニタイズ
        sanitized_task = self.sanitizer.sanitize(task)

        # センシティブデータチェック
        if self._contains_sensitive_data(task):
            raise ValueError("Task contains sensitive data")

        # 協議実行（実装簡略化）
        result = {
            "task": sanitized_task,
            "user_id": user.id,
            "timestamp": datetime.utcnow().isoformat(),
            "result": "Consultation completed securely",
        }

        # 結果暗号化
        if self.config.encryption_enabled:
            result = self.encryption_manager.encrypt_dict(result)

        return result

    def _contains_sensitive_data(self, text: str) -> bool:
        """センシティブデータ検出"""
        for pattern in self.config.sensitive_data_patterns:
            if re.search(pattern, text):
                return True
        return False


# ===========================================
# メイン実行
# ===========================================


async def demonstrate_security() -> None:
    """セキュリティ機能デモ"""
    # セキュリティ設定
    config = SecurityConfig(
        level=SecurityLevel.HIGH,
        encryption_enabled=True,
        audit_logging=True,
        rate_limiting=True,
        ip_whitelist=["192.168.1.0/24"],
        max_request_size=5 * 1024 * 1024,
        session_timeout=1800,
        require_mfa=True,
        sensitive_data_patterns=DEFAULT_SECURITY_CONFIG.sensitive_data_patterns,
    )

    # セキュアシステム初期化
    secure_system = SecureConsultationSystem(config)

    # ユーザー作成
    user = User(
        id="user123",
        username="john_doe",
        email="john@example.com",
        roles=["developer", "reviewer"],
        permissions=["consultation.execute", "consultation.view"],
        mfa_enabled=True,
        last_login=datetime.utcnow(),
    )

    # トークン生成
    token = secure_system.auth_manager.create_token(user)
    print(f"Generated token: {token[:20]}...")

    # セキュア協議実行
    try:
        result = await secure_system.secure_consultation(
            task="Implement secure authentication system",
            user=user,
            token=token,
            user_id=user.id,
            ip_address="192.168.1.100",
            user_agent="SecureClient/1.0",
        )
        print(f"Consultation result: {result}")
    except Exception as e:
        print(f"Error: {e}")


if __name__ == "__main__":
    asyncio.run(demonstrate_security())
