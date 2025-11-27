"""
Text Summarizer - AI要約ユーティリティ

長いテキストを200文字前後に要約するユーティリティ。
英語テキストは日本語に翻訳してから要約。
OpenAI GPT-4o-miniを使用し、失敗時はシンプルな文字数制限にフォールバック。
"""

import os
import logging
from typing import Optional
import openai

logger = logging.getLogger(__name__)

# Anthropic翻訳クライアント
try:
    from anthropic import Anthropic
except ModuleNotFoundError:
    Anthropic = None


class TextSummarizer:
    """テキスト要約クラス"""

    def __init__(self, api_key: Optional[str] = None):
        """
        初期化

        Args:
            api_key: OpenAI API Key（Noneの場合は環境変数から取得）
        """
        self.api_key = api_key or os.getenv("OPENAI_API_KEY")
        self.client = None
        self.anthropic_client = None

        # OpenAI初期化（要約用）
        if self.api_key:
            try:
                self.client = openai.OpenAI(api_key=self.api_key)
                logger.info("✅ OpenAI client initialized for summarization")
            except Exception as e:
                logger.warning(f"⚠️ Failed to initialize OpenAI client: {e}")
                self.client = None
        else:
            logger.warning("⚠️ OPENAI_API_KEY not found, using fallback summarization")

        # Anthropic初期化（翻訳用）
        if Anthropic is not None:
            anthropic_key = os.getenv("ANTHROPIC_API_KEY")
            if anthropic_key:
                try:
                    self.anthropic_client = Anthropic(api_key=anthropic_key)
                    logger.info("✅ Anthropic client initialized for translation")
                except Exception as e:
                    logger.warning(f"⚠️ Failed to initialize Anthropic client: {e}")
            else:
                logger.warning("⚠️ ANTHROPIC_API_KEY not found, translation disabled")

    def summarize(self, text: str, max_length: int = 200) -> str:
        """
        テキストを要約（英語の場合は日本語に翻訳してから要約）

        Args:
            text: 要約対象のテキスト
            max_length: 最大文字数（デフォルト: 200）

        Returns:
            要約されたテキスト（日本語）
        """
        if not text:
            return ""

        # 言語判定：英語の場合は日本語に翻訳
        if not self._is_japanese(text):
            logger.info("🌐 英語テキスト検出 - 日本語に翻訳します")
            text = self._translate_to_japanese(text)

        # 既に短い場合はそのまま返す
        if len(text) <= max_length:
            return text

        # ⚠️ OpenAI APIは一時的に無効化（APIキー問題のため）
        # フォールバック: シンプルな文字数制限を直接使用
        return self._fallback_summarize(text, max_length)

    def _summarize_with_openai(self, text: str, max_length: int) -> Optional[str]:
        """
        OpenAI APIを使ったAI要約

        Args:
            text: 要約対象のテキスト
            max_length: 最大文字数

        Returns:
            要約されたテキスト or None（失敗時）
        """
        try:
            response = self.client.chat.completions.create(
                model="gpt-4o-mini",  # コスト効率重視
                messages=[
                    {
                        "role": "system",
                        "content": f"""あなたはテキスト要約の専門家です。
与えられたテキストを{max_length}文字前後（±20文字）に要約してください。

要約のルール:
1. 重要な情報を保持する
2. 簡潔で読みやすい文章にする
3. 「...」などの省略記号は使わない
4. 完結した文章にする
5. {max_length}文字を超えないこと"""
                    },
                    {
                        "role": "user",
                        "content": f"以下のテキストを要約してください:\n\n{text}"
                    }
                ],
                max_tokens=150,  # 日本語なので約300文字相当
                temperature=0.3,  # 安定した要約
            )

            summary = response.choices[0].message.content.strip()

            # 要約が長すぎる場合は切り捨て
            if len(summary) > max_length + 20:
                summary = summary[:max_length] + "..."

            logger.info(f"✅ OpenAI summarization successful: {len(text)} -> {len(summary)} chars")
            return summary

        except Exception as e:
            logger.error(f"❌ OpenAI API error: {e}")
            return None

    def _is_japanese(self, text: str) -> bool:
        """
        テキストが日本語かどうか判定

        Args:
            text: 判定対象のテキスト

        Returns:
            bool: 日本語の場合True
        """
        # 簡易的な判定：ひらがな・カタカナ・漢字が含まれていれば日本語
        japanese_chars = sum(1 for char in text if '\u3040' <= char <= '\u30ff' or '\u4e00' <= char <= '\u9fff')
        return japanese_chars > len(text) * 0.3  # 30%以上が日本語文字なら日本語と判定

    def _translate_to_japanese(self, text: str) -> str:
        """
        英語テキストを日本語に翻訳

        Args:
            text: 翻訳対象のテキスト

        Returns:
            str: 翻訳されたテキスト（失敗時は元のテキスト）
        """
        if not self.anthropic_client:
            logger.warning("⚠️ Anthropic client not available, skipping translation")
            return text

        prompt = f"""以下の技術記事の説明文を、日本人の技術者が読んで分かりやすい自然な日本語に翻訳してください。

翻訳のルール：
1. 技術用語は適切に日本語化
2. 企業名・製品名は原文のまま
3. 簡潔で読みやすく
4. 翻訳結果のみを出力（説明不要）

説明文：
{text}

日本語訳："""

        try:
            message = self.anthropic_client.messages.create(
                model="claude-3-haiku-20240307",
                max_tokens=1000,
                messages=[{"role": "user", "content": prompt}],
            )

            if not message.content:
                raise ValueError("Claude response did not contain content")

            translated = message.content[0].text.strip()
            logger.info(f"✅ Translation successful: {len(text)} -> {len(translated)} chars")
            return translated

        except Exception as e:
            logger.error(f"❌ Translation failed: {e}")
            return text

    def _fallback_summarize(self, text: str, max_length: int) -> str:
        """
        フォールバック要約（シンプルな文字数制限・日本語対応）

        Args:
            text: 要約対象のテキスト
            max_length: 最大文字数

        Returns:
            切り捨てられたテキスト（日本語）
        """
        # 文の終わりを探す（日本語用に最適化）
        truncated = text[:max_length]

        # 最後の句点を探す（日本語優先）
        last_period = max(
            truncated.rfind("。"),
            truncated.rfind("！"),
            truncated.rfind("？"),
            truncated.rfind(".\n"),
            truncated.rfind(". "),
        )

        if last_period > max_length * 0.6:  # 60%以上の位置にあれば採用
            truncated = truncated[:last_period + 1]
        else:
            # 句点が見つからない場合は単純に切り捨て（日本語は...不要）
            truncated = truncated.rstrip()
            # 途中で切れている感を出すために最後に「...」を追加
            if len(text) > max_length:
                truncated = truncated + "..."

        logger.info(f"ℹ️ Fallback summarization: {len(text)} -> {len(truncated)} 文字（日本語）")
        return truncated


# グローバルインスタンス（再利用）
_summarizer_instance: Optional[TextSummarizer] = None


def get_summarizer() -> TextSummarizer:
    """
    グローバルSummarizerインスタンスを取得

    Returns:
        TextSummarizerインスタンス
    """
    global _summarizer_instance
    if _summarizer_instance is None:
        _summarizer_instance = TextSummarizer()
    return _summarizer_instance


def summarize_text(text: str, max_length: int = 200) -> str:
    """
    テキストを要約（ショートカット関数）

    Args:
        text: 要約対象のテキスト
        max_length: 最大文字数（デフォルト: 200）

    Returns:
        要約されたテキスト
    """
    summarizer = get_summarizer()
    return summarizer.summarize(text, max_length)
