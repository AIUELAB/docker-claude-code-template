"""
OpenAI API コスト追跡・表示システム

GPT-5 Pro、Sora 2、gpt-realtime-miniなどの使用コストをリアルタイムで計算・表示
"""

import json
import sqlite3
from dataclasses import asdict, dataclass
from datetime import datetime, timedelta
from enum import Enum
from pathlib import Path


class BudgetAlertLevel(str, Enum):
    """予算アラートレベル"""

    WARNING = "warning"  # 75%
    DANGER = "danger"  # 90%
    CRITICAL = "critical"  # 100%


class OpenAIModel(str, Enum):
    """OpenAI モデル一覧"""

    GPT_5_PRO = "gpt-5-pro"
    GPT_4O = "gpt-4o"
    GPT_4O_MINI = "gpt-4o-mini"
    SORA_2 = "sora-2"
    GPT_REALTIME_MINI = "gpt-realtime-mini"
    WHISPER = "whisper-1"
    TTS_1 = "tts-1"
    TTS_1_HD = "tts-1-hd"


# OpenAI料金表（2025年10月時点の推定値）
# 実際の料金はOpenAI公式サイトで確認してください
PRICING = {
    OpenAIModel.GPT_5_PRO: {
        "input": 0.030,  # $0.03 per 1K tokens (推定)
        "output": 0.120,  # $0.12 per 1K tokens (推定)
        "currency": "USD",
    },
    OpenAIModel.GPT_4O: {
        "input": 0.005,  # $0.005 per 1K tokens
        "output": 0.015,  # $0.015 per 1K tokens
        "currency": "USD",
    },
    OpenAIModel.GPT_4O_MINI: {
        "input": 0.00015,  # $0.00015 per 1K tokens
        "output": 0.0006,  # $0.0006 per 1K tokens
        "currency": "USD",
    },
    OpenAIModel.SORA_2: {
        "per_second": 0.50,  # $0.50 per second of video (推定)
        "currency": "USD",
    },
    OpenAIModel.GPT_REALTIME_MINI: {
        "input": 0.006,  # $0.006 per 1K tokens (推定、Advanced Voiceの30%)
        "output": 0.024,  # $0.024 per 1K tokens (推定)
        "currency": "USD",
    },
    OpenAIModel.WHISPER: {
        "per_minute": 0.006,  # $0.006 per minute
        "currency": "USD",
    },
    OpenAIModel.TTS_1: {
        "per_1m_chars": 15.00,  # $15.00 per 1M characters
        "currency": "USD",
    },
    OpenAIModel.TTS_1_HD: {
        "per_1m_chars": 30.00,  # $30.00 per 1M characters
        "currency": "USD",
    },
}


@dataclass
class APIUsage:
    """API使用記録"""

    timestamp: str
    model: str
    input_tokens: int
    output_tokens: int
    total_tokens: int
    input_cost_usd: float
    output_cost_usd: float
    total_cost_usd: float
    request_id: str
    purpose: str = ""
    metadata: dict = None

    def to_dict(self) -> dict:
        """辞書に変換"""
        return asdict(self)


@dataclass
class CostSummary:
    """コストサマリー"""

    total_requests: int
    total_tokens: int
    total_cost_usd: float
    total_cost_jpy: float  # JPY換算（1 USD = 150 JPY想定）
    by_model: dict[str, dict[str, float]]
    period_start: str
    period_end: str


class OpenAICostTracker:
    """OpenAI APIコスト追跡システム"""

    def __init__(
        self,
        project_root: Path | None = None,
        usd_to_jpy: float = 150.0,
        project_id: str | None = None,
    ) -> None:
        """
        初期化

        Args:
            project_root: プロジェクトルート
            usd_to_jpy: USD→JPY為替レート（デフォルト150円）
            project_id: プロジェクトID（未指定の場合は"default"）
        """
        self.project_root = Path(project_root or Path.cwd()).resolve()
        self.db_path = self.project_root / ".openai_cost" / "usage.db"
        self.db_path.parent.mkdir(parents=True, exist_ok=True)
        self.usd_to_jpy = usd_to_jpy
        self.project_id = project_id or "default"

        self._init_database()

    def _init_database(self) -> None:
        """データベース初期化"""
        with sqlite3.connect(str(self.db_path)) as conn:
            conn.execute("""
                CREATE TABLE IF NOT EXISTS usage (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    timestamp TEXT NOT NULL,
                    model TEXT NOT NULL,
                    input_tokens INTEGER NOT NULL,
                    output_tokens INTEGER NOT NULL,
                    total_tokens INTEGER NOT NULL,
                    input_cost_usd REAL NOT NULL,
                    output_cost_usd REAL NOT NULL,
                    total_cost_usd REAL NOT NULL,
                    request_id TEXT UNIQUE NOT NULL,
                    purpose TEXT DEFAULT '',
                    metadata TEXT DEFAULT '{}',
                    project_id TEXT DEFAULT 'default'
                )
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_timestamp
                ON usage(timestamp)
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_model
                ON usage(model)
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_project_id
                ON usage(project_id)
            """)
            conn.execute("""
                CREATE INDEX IF NOT EXISTS idx_project_timestamp
                ON usage(project_id, timestamp)
            """)
            conn.commit()

    def calculate_cost(
        self, model: OpenAIModel, input_tokens: int, output_tokens: int
    ) -> tuple[float, float, float]:
        """
        コスト計算

        Args:
            model: モデル名
            input_tokens: 入力トークン数
            output_tokens: 出力トークン数

        Returns:
            (input_cost, output_cost, total_cost) in USD
        """
        if model not in PRICING:
            raise ValueError(f"Unknown model: {model}")

        pricing = PRICING[model]

        # 動画・音声モデルは別計算
        if model == OpenAIModel.SORA_2:
            # Sora 2は秒数ベース（トークン数を秒数として扱う）
            total_cost = (input_tokens / 1000) * pricing["per_second"]
            return (0.0, 0.0, total_cost)

        if model in [OpenAIModel.WHISPER, OpenAIModel.TTS_1, OpenAIModel.TTS_1_HD]:
            # 音声モデルは分/文字ベース
            return (0.0, 0.0, 0.0)  # 別途実装

        # テキストモデル
        input_cost = (input_tokens / 1000) * pricing["input"]
        output_cost = (output_tokens / 1000) * pricing["output"]
        total_cost = input_cost + output_cost

        return (input_cost, output_cost, total_cost)

    def record_usage(
        self,
        model: OpenAIModel,
        input_tokens: int,
        output_tokens: int,
        request_id: str,
        purpose: str = "",
        metadata: dict | None = None,
    ) -> APIUsage:
        """
        API使用を記録

        Args:
            model: モデル名
            input_tokens: 入力トークン数
            output_tokens: 出力トークン数
            request_id: リクエストID
            purpose: 用途
            metadata: 追加メタデータ

        Returns:
            APIUsage記録
        """
        input_cost, output_cost, total_cost = self.calculate_cost(
            model, input_tokens, output_tokens
        )

        usage = APIUsage(
            timestamp=datetime.now().isoformat(),
            model=model.value,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            total_tokens=input_tokens + output_tokens,
            input_cost_usd=input_cost,
            output_cost_usd=output_cost,
            total_cost_usd=total_cost,
            request_id=request_id,
            purpose=purpose,
            metadata=metadata or {},
        )

        # データベースに保存
        with sqlite3.connect(str(self.db_path)) as conn:
            conn.execute(
                """
                INSERT OR IGNORE INTO usage
                (timestamp, model, input_tokens, output_tokens, total_tokens,
                 input_cost_usd, output_cost_usd, total_cost_usd, request_id, purpose, metadata, project_id)
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
                (
                    usage.timestamp,
                    usage.model,
                    usage.input_tokens,
                    usage.output_tokens,
                    usage.total_tokens,
                    usage.input_cost_usd,
                    usage.output_cost_usd,
                    usage.total_cost_usd,
                    usage.request_id,
                    usage.purpose,
                    json.dumps(usage.metadata),
                    self.project_id,
                ),
            )
            conn.commit()

        return usage

    def get_summary(
        self,
        hours: int | None = None,
        model: OpenAIModel | None = None,
        project_id: str | None = None,
    ) -> CostSummary:
        """
        コストサマリー取得

        Args:
            hours: 過去N時間（Noneの場合は全期間）
            model: 特定モデルのみ（Noneの場合は全モデル）
            project_id: プロジェクトID（Noneの場合は現在のproject_id）

        Returns:
            CostSummary
        """
        target_project = project_id or self.project_id

        with sqlite3.connect(str(self.db_path)) as conn:
            conn.row_factory = sqlite3.Row

            # パラメータ化クエリでSQLインジェクションを防止
            params = []
            filter_clauses = []

            # プロジェクトフィルタ（必須）
            filter_clauses.append("project_id = ?")
            params.append(target_project)

            # 期間フィルタ
            if hours:
                cutoff = (datetime.now() - timedelta(hours=hours)).isoformat()
                filter_clauses.append("timestamp >= ?")
                params.append(cutoff)

            # モデルフィルタ
            if model:
                filter_clauses.append("model = ?")
                params.append(model.value)

            where_clause = "WHERE " + " AND ".join(filter_clauses)

            # 全体サマリー
            # SECURITY NOTE: This f-string is safe from SQL injection.
            # where_clause is constructed from static strings ("model = ?", "timestamp >= ?")
            # and all user values are passed via the params list with parameterized queries.
            query = f"""
                SELECT
                    COUNT(*) as total_requests,
                    SUM(total_tokens) as total_tokens,
                    SUM(total_cost_usd) as total_cost_usd,
                    MIN(timestamp) as period_start,
                    MAX(timestamp) as period_end
                FROM usage
                {where_clause}
            """
            row = conn.execute(query, params).fetchone()

            total_requests = row["total_requests"] or 0
            total_tokens = row["total_tokens"] or 0
            total_cost_usd = row["total_cost_usd"] or 0.0
            period_start = row["period_start"] or ""
            period_end = row["period_end"] or ""

            # モデル別サマリー
            # SECURITY NOTE: This f-string is safe from SQL injection (same reasoning as above).
            query = f"""
                SELECT
                    model,
                    COUNT(*) as requests,
                    SUM(total_tokens) as tokens,
                    SUM(total_cost_usd) as cost_usd
                FROM usage
                {where_clause}
                GROUP BY model
            """
            by_model = {}
            for row in conn.execute(query, params):
                by_model[row["model"]] = {
                    "requests": row["requests"],
                    "tokens": row["tokens"],
                    "cost_usd": row["cost_usd"],
                    "cost_jpy": row["cost_usd"] * self.usd_to_jpy,
                }

            return CostSummary(
                total_requests=total_requests,
                total_tokens=total_tokens,
                total_cost_usd=total_cost_usd,
                total_cost_jpy=total_cost_usd * self.usd_to_jpy,
                by_model=by_model,
                period_start=period_start,
                period_end=period_end,
            )

    def print_usage_summary(self, usage: APIUsage, show_jpy: bool = True) -> str:
        """
        使用サマリーを整形して表示

        Args:
            usage: APIUsage記録
            show_jpy: JPY換算も表示するか

        Returns:
            整形されたサマリー文字列
        """
        lines = [
            "=" * 60,
            "💰 OpenAI API 使用コスト",
            "=" * 60,
            f"⏰ 時刻: {usage.timestamp}",
            f"🤖 モデル: {usage.model}",
            f"📊 トークン: {usage.total_tokens:,} (入力: {usage.input_tokens:,}, 出力: {usage.output_tokens:,})",
            f"💵 コスト (USD): ${usage.total_cost_usd:.6f}",
        ]

        if show_jpy:
            jpy_cost = usage.total_cost_usd * self.usd_to_jpy
            lines.append(f"💴 コスト (JPY): ¥{jpy_cost:.2f}")

        if usage.purpose:
            lines.append(f"📝 用途: {usage.purpose}")

        lines.append("=" * 60)

        return "\n".join(lines)

    def print_cost_summary(self, summary: CostSummary, show_jpy: bool = True) -> str:
        """
        コストサマリーを整形して表示

        Args:
            summary: CostSummary
            show_jpy: JPY換算も表示するか

        Returns:
            整形されたサマリー文字列
        """
        lines = [
            "=" * 60,
            "📊 OpenAI API コストサマリー",
            "=" * 60,
            f"📅 期間: {summary.period_start} ～ {summary.period_end}",
            f"🔢 総リクエスト数: {summary.total_requests:,}",
            f"📊 総トークン数: {summary.total_tokens:,}",
            f"💵 総コスト (USD): ${summary.total_cost_usd:.4f}",
        ]

        if show_jpy:
            lines.append(f"💴 総コスト (JPY): ¥{summary.total_cost_jpy:.2f}")

        lines.append("")
        lines.append("📈 モデル別内訳:")
        lines.append("-" * 60)

        for model, stats in summary.by_model.items():
            lines.append(f"  🤖 {model}:")
            lines.append(f"     リクエスト: {stats['requests']:,}")
            lines.append(f"     トークン: {stats['tokens']:,}")
            lines.append(
                f"     コスト: ${stats['cost_usd']:.4f}",
            )
            if show_jpy:
                lines.append(f"           ¥{stats['cost_jpy']:.2f}")
            lines.append("")

        lines.append("=" * 60)

        return "\n".join(lines)

    def get_budget_status(
        self,
        monthly_budget_usd: float,
        hours: int = 24 * 30,  # デフォルト30日
    ) -> dict:
        """
        予算状況取得

        Args:
            monthly_budget_usd: 月間予算（USD）
            hours: 集計期間（時間）

        Returns:
            予算状況
        """
        summary = self.get_summary(hours=hours)

        used_percentage = (summary.total_cost_usd / monthly_budget_usd) * 100
        remaining_usd = monthly_budget_usd - summary.total_cost_usd

        return {
            "budget_usd": monthly_budget_usd,
            "used_usd": summary.total_cost_usd,
            "used_jpy": summary.total_cost_jpy,
            "remaining_usd": remaining_usd,
            "remaining_jpy": remaining_usd * self.usd_to_jpy,
            "used_percentage": used_percentage,
            "is_over_budget": used_percentage > 100,
            "warning_level": self._get_warning_level(used_percentage),
        }

    def _get_warning_level(self, used_percentage: float) -> str:
        """警告レベル取得"""
        if used_percentage >= 100:
            return "🚨 CRITICAL"
        elif used_percentage >= 90:
            return "⚠️ WARNING"
        elif used_percentage >= 75:
            return "⚡ CAUTION"
        else:
            return "✅ OK"

    def list_projects(self) -> list[dict[str, any]]:
        """
        プロジェクト一覧を取得

        Returns:
            プロジェクト情報のリスト
        """
        with sqlite3.connect(str(self.db_path)) as conn:
            conn.row_factory = sqlite3.Row

            query = """
                SELECT
                    project_id,
                    COUNT(*) as total_requests,
                    SUM(total_tokens) as total_tokens,
                    SUM(total_cost_usd) as total_cost_usd,
                    MIN(timestamp) as first_request,
                    MAX(timestamp) as last_request
                FROM usage
                GROUP BY project_id
                ORDER BY project_id
            """

            projects = []
            for row in conn.execute(query):
                projects.append(
                    {
                        "project_id": row["project_id"],
                        "total_requests": row["total_requests"],
                        "total_tokens": row["total_tokens"],
                        "total_cost_usd": row["total_cost_usd"],
                        "total_cost_jpy": row["total_cost_usd"] * self.usd_to_jpy,
                        "first_request": row["first_request"],
                        "last_request": row["last_request"],
                    }
                )

            return projects


# グローバルインスタンス
_tracker: OpenAICostTracker | None = None


def get_cost_tracker(project_root: Path | None = None) -> OpenAICostTracker:
    """コストトラッカーのシングルトン取得"""
    global _tracker
    desired_root = Path(project_root or Path.cwd()).resolve()
    if _tracker is None or Path(_tracker.project_root).resolve() != desired_root:
        _tracker = OpenAICostTracker(desired_root)
    return _tracker
