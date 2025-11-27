"""
OpenAI API 統合モジュール

GPT-5 Pro、Sora 2、gpt-realtime-miniなどの統合とコスト追跡
"""

import os
import uuid
from pathlib import Path
from typing import Any

try:
    from openai import AsyncOpenAI, OpenAI

    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False

from .openai_cost_tracker import APIUsage, OpenAIModel, get_cost_tracker


class OpenAIIntegration:
    """OpenAI API統合クラス（コスト追跡付き）"""

    def __init__(
        self,
        api_key: str | None = None,
        project_root: Path | None = None,
        show_cost: bool = True,
        show_jpy: bool = True,
    ) -> None:
        """
        初期化

        Args:
            api_key: OpenAI APIキー（Noneの場合は環境変数から取得）
            project_root: プロジェクトルート
            show_cost: コストを表示するか
            show_jpy: JPY換算も表示するか
        """
        if not OPENAI_AVAILABLE:
            raise ImportError("OpenAI library not installed. " "Install with: pip install openai")

        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        if not self.api_key:
            raise ValueError(
                "OpenAI API key not found. "
                "Set OPENAI_API_KEY environment variable or pass api_key parameter."
            )

        self.client = OpenAI(api_key=self.api_key)
        self.async_client = AsyncOpenAI(api_key=self.api_key)
        self.cost_tracker = get_cost_tracker(project_root)
        self.show_cost = show_cost
        self.show_jpy = show_jpy

    def _record_and_display_cost(
        self,
        model: OpenAIModel,
        input_tokens: int,
        output_tokens: int,
        purpose: str = "",
        metadata: dict | None = None,
    ) -> APIUsage:
        """
        コストを記録して表示

        Args:
            model: モデル名
            input_tokens: 入力トークン数
            output_tokens: 出力トークン数
            purpose: 用途
            metadata: メタデータ

        Returns:
            APIUsage記録
        """
        request_id = f"req_{uuid.uuid4().hex[:16]}"

        usage = self.cost_tracker.record_usage(
            model=model,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            request_id=request_id,
            purpose=purpose,
            metadata=metadata,
        )

        if self.show_cost:
            print(self.cost_tracker.print_usage_summary(usage, show_jpy=self.show_jpy))

        return usage

    def gpt5_pro(
        self,
        prompt: str,
        system_prompt: str | None = None,
        temperature: float = 0.7,
        max_tokens: int | None = None,
        purpose: str = "",
    ) -> dict[str, Any]:
        """
        GPT-5 Pro呼び出し（同期版）

        Args:
            prompt: プロンプト
            system_prompt: システムプロンプト
            temperature: 温度パラメータ
            max_tokens: 最大トークン数
            purpose: 用途（コスト追跡用）

        Returns:
            {
                "content": "応答テキスト",
                "usage": APIUsage,
                "raw_response": OpenAI response object
            }
        """
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        response = self.client.chat.completions.create(
            model=OpenAIModel.GPT_5_PRO.value,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )

        # トークン数取得
        input_tokens = response.usage.prompt_tokens
        output_tokens = response.usage.completion_tokens

        # コスト記録・表示
        usage = self._record_and_display_cost(
            model=OpenAIModel.GPT_5_PRO,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            purpose=purpose or "GPT-5 Pro chat completion",
            metadata={
                "temperature": temperature,
                "max_tokens": max_tokens,
                "system_prompt_length": len(system_prompt) if system_prompt else 0,
            },
        )

        return {
            "content": response.choices[0].message.content,
            "usage": usage,
            "raw_response": response,
        }

    async def gpt5_pro_async(
        self,
        prompt: str,
        system_prompt: str | None = None,
        temperature: float = 0.7,
        max_tokens: int | None = None,
        purpose: str = "",
    ) -> dict[str, Any]:
        """
        GPT-5 Pro呼び出し（非同期版）

        Args:
            prompt: プロンプト
            system_prompt: システムプロンプト
            temperature: 温度パラメータ
            max_tokens: 最大トークン数
            purpose: 用途

        Returns:
            同期版と同じ
        """
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        response = await self.async_client.chat.completions.create(
            model=OpenAIModel.GPT_5_PRO.value,
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )

        input_tokens = response.usage.prompt_tokens
        output_tokens = response.usage.completion_tokens

        usage = self._record_and_display_cost(
            model=OpenAIModel.GPT_5_PRO,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            purpose=purpose or "GPT-5 Pro async chat completion",
            metadata={"temperature": temperature, "max_tokens": max_tokens},
        )

        return {
            "content": response.choices[0].message.content,
            "usage": usage,
            "raw_response": response,
        }

    def gpt4o(
        self,
        prompt: str,
        system_prompt: str | None = None,
        temperature: float = 0.7,
        purpose: str = "",
    ) -> dict[str, Any]:
        """GPT-4o呼び出し（コスト効率版）"""
        messages = []
        if system_prompt:
            messages.append({"role": "system", "content": system_prompt})
        messages.append({"role": "user", "content": prompt})

        response = self.client.chat.completions.create(
            model=OpenAIModel.GPT_4O.value, messages=messages, temperature=temperature
        )

        input_tokens = response.usage.prompt_tokens
        output_tokens = response.usage.completion_tokens

        usage = self._record_and_display_cost(
            model=OpenAIModel.GPT_4O,
            input_tokens=input_tokens,
            output_tokens=output_tokens,
            purpose=purpose or "GPT-4o chat completion",
        )

        return {
            "content": response.choices[0].message.content,
            "usage": usage,
            "raw_response": response,
        }

    def show_cost_summary(self, hours: int | None = 24) -> None:
        """
        コストサマリー表示

        Args:
            hours: 過去N時間（Noneの場合は全期間）
        """
        summary = self.cost_tracker.get_summary(hours=hours)
        print(self.cost_tracker.print_cost_summary(summary, show_jpy=self.show_jpy))

    def check_budget(self, monthly_budget_usd: float) -> None:
        """
        予算チェック

        Args:
            monthly_budget_usd: 月間予算（USD）
        """
        status = self.cost_tracker.get_budget_status(monthly_budget_usd)

        print("=" * 60)
        print("💰 予算状況チェック")
        print("=" * 60)
        print(f"📊 月間予算: ${status['budget_usd']:.2f} (¥{status['budget_usd'] * 150:.2f})")
        print(f"💵 使用額: ${status['used_usd']:.4f} (¥{status['used_jpy']:.2f})")
        print(f"💳 残額: ${status['remaining_usd']:.4f} (¥{status['remaining_jpy']:.2f})")
        print(f"📈 使用率: {status['used_percentage']:.2f}%")
        print(f"🚦 状態: {status['warning_level']}")

        if status["is_over_budget"]:
            print("")
            print("🚨 ⚠️ 予算超過！ API使用を制限してください ⚠️ 🚨")

        print("=" * 60)


# グローバルインスタンス
_integration: OpenAIIntegration | None = None


def get_openai_integration(
    api_key: str | None = None, project_root: Path | None = None, show_cost: bool = True
) -> OpenAIIntegration:
    """OpenAI統合のシングルトン取得"""
    global _integration
    if _integration is None:
        _integration = OpenAIIntegration(
            api_key=api_key, project_root=project_root, show_cost=show_cost
        )
    return _integration
