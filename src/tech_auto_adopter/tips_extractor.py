#!/usr/bin/env python3
"""
Tips Extractor for Tech Auto-Adopter

技術記事から実践的なTipsを自動抽出
- パターンマッチングによる基本抽出
- AI支援による高度な抽出
- カテゴリ別Tips分類
"""

import logging
import os
import re
from dataclasses import dataclass
from typing import Any

from anthropic import AsyncAnthropic

logger = logging.getLogger(__name__)


@dataclass
class Tip:
    """抽出されたTip"""

    content: str
    category: str  # setting, prompt, shortcut, workflow, command, config
    tip_type: str  # quick_win, optimization, troubleshooting, best_practice
    practicality_score: float  # 0-100
    reproducibility_score: float  # 0-100
    source_url: str
    source_title: str
    extracted_by: str  # pattern, ai, hybrid


# カテゴリ別抽出パターン
TIP_PATTERNS = {
    # Claude/AI関連
    "claude_ai": {
        "prompts": [
            r"プロンプト[：:]\s*[「『](.+?)[」』]",
            r"prompt[：:]\s*[\"'](.+?)[\"']",
            r"以下のプロンプト[をで].+?[：:]\s*(.+)",
        ],
        "settings": [
            r"設定[：:]\s*(.+)",
            r"temperature[：:=]\s*([\d.]+)",
            r"max_tokens[：:=]\s*(\d+)",
        ],
        "workflows": [
            r"手順[：:]\s*(\d+\..*?)(?=\n\n|\Z)",
            r"ワークフロー[：:]\s*(.+?)(?=\n\n|\Z)",
        ],
    },
    # Cursor/エディタ関連
    "cursor": {
        "shortcuts": [
            r"ショートカット[：:]\s*(.+)",
            r"キーバインド[：:]\s*(.+)",
            r"Cmd\+[A-Z]|Ctrl\+[A-Z]",
        ],
        "settings": [
            r"settings\.json[にで]\s*(.+)",
            r'"(.+?)"\s*:\s*(.+)',
        ],
        "commands": [
            r"コマンド[：:]\s*(.+)",
            r"`(.+?)`",
        ],
    },
    # Swift/iOS関連
    "swift": {
        "code_snippets": [
            r"```swift\n(.+?)\n```",
            r"以下のコード[をで].+?[：:]\s*(.+)",
        ],
        "settings": [
            r"Build Settings[：:]\s*(.+)",
            r"Info\.plist[にで]\s*(.+)",
        ],
        "workflows": [
            r"Xcode[でを使って]\s*(.+)",
        ],
    },
    # Python関連
    "python": {
        "code_snippets": [
            r"```python\n(.+?)\n```",
            r"pip install\s+(.+)",
        ],
        "settings": [
            r"requirements\.txt[にで]\s*(.+)",
            r"pyproject\.toml[にで]\s*(.+)",
        ],
        "commands": [
            r"python\s+-m\s+(.+)",
            r"pytest\s+(.+)",
        ],
    },
}


class TipsExtractor:
    """Tips抽出エンジン"""

    def __init__(self):
        """初期化"""
        api_key = os.getenv("ANTHROPIC_API_KEY")
        if not api_key:
            logger.warning("ANTHROPIC_API_KEY not set. AI extraction will be disabled.")
            self.client = None
        else:
            self.client = AsyncAnthropic(api_key=api_key)

    def _extract_by_pattern(self, content: str, category: str) -> list[Tip]:
        """
        パターンマッチングによるTips抽出

        Args:
            content: 記事本文
            category: カテゴリ

        Returns:
            抽出されたTipsリスト
        """
        tips = []
        patterns = TIP_PATTERNS.get(category, {})

        for tip_category, pattern_list in patterns.items():
            for pattern in pattern_list:
                matches = re.finditer(pattern, content, re.MULTILINE | re.DOTALL)
                for match in matches:
                    tip_content = match.group(1) if match.groups() else match.group(0)

                    # 短すぎる、長すぎるTipsは除外
                    if len(tip_content) < 10 or len(tip_content) > 500:
                        continue

                    tips.append(
                        Tip(
                            content=tip_content.strip(),
                            category=tip_category,
                            tip_type=self._infer_tip_type(tip_content),
                            practicality_score=self._estimate_practicality(tip_content),
                            reproducibility_score=self._estimate_reproducibility(
                                tip_content
                            ),
                            source_url="",
                            source_title="",
                            extracted_by="pattern",
                        )
                    )

        return tips

    def _infer_tip_type(self, content: str) -> str:
        """
        Tipのタイプを推定

        Args:
            content: Tip内容

        Returns:
            タイプ (quick_win, optimization, troubleshooting, best_practice)
        """
        content_lower = content.lower()

        if any(
            word in content_lower
            for word in ["簡単", "すぐに", "一瞬", "秒で", "quick", "easy"]
        ):
            return "quick_win"
        elif any(
            word in content_lower for word in ["最適化", "高速化", "効率", "optimize"]
        ):
            return "optimization"
        elif any(
            word in content_lower
            for word in ["エラー", "解決", "修正", "troubleshoot", "fix"]
        ):
            return "troubleshooting"
        else:
            return "best_practice"

    def _estimate_practicality(self, content: str) -> float:
        """
        実用性スコアを推定

        Args:
            content: Tip内容

        Returns:
            実用性スコア (0-100)
        """
        score = 50.0  # ベーススコア

        # コードブロックがある: +20
        if "```" in content or "`" in content:
            score += 20

        # 具体的な数値がある: +10
        if re.search(r"\d+", content):
            score += 10

        # 手順が明確: +15
        if re.search(r"\d+\.", content):
            score += 15

        # URLがある: +5
        if re.search(r"https?://", content):
            score += 5

        return min(score, 100.0)

    def _estimate_reproducibility(self, content: str) -> float:
        """
        再現性スコアを推定

        Args:
            content: Tip内容

        Returns:
            再現性スコア (0-100)
        """
        score = 50.0  # ベーススコア

        # コマンドがある: +25
        if re.search(r"`[^`]+`", content):
            score += 25

        # ステップバイステップ: +20
        if re.search(r"[1-9]\.|①|②|③", content):
            score += 20

        # 設定ファイル名がある: +10
        if re.search(r"\.(json|yaml|toml|conf|ini)", content):
            score += 10

        return min(score, 100.0)

    async def _extract_by_ai(
        self, content: str, title: str, category: str
    ) -> list[Tip]:
        """
        AI支援によるTips抽出

        Args:
            content: 記事本文
            title: 記事タイトル
            category: カテゴリ

        Returns:
            抽出されたTipsリスト
        """
        if not self.client:
            logger.warning("AI extraction disabled (no API key)")
            return []

        # プロンプト構築
        prompt = f"""
以下の技術記事から、実践的なTipsを抽出してください。

【記事情報】
タイトル: {title}
カテゴリ: {category}
本文:
{content[:2000]}  # 最初の2000文字のみ

【抽出条件】
- すぐに使える具体的なTipsのみ
- 設定、プロンプト、ショートカット、ワークフロー、コマンドなど
- 各Tipは50-200文字程度
- 最大10件まで

【出力形式】
JSON配列で以下の形式:
[
  {{
    "content": "Tipの内容",
    "category": "setting|prompt|shortcut|workflow|command|config",
    "tip_type": "quick_win|optimization|troubleshooting|best_practice",
    "practicality_score": 85,
    "reproducibility_score": 90
  }}
]
"""

        try:
            response = await self.client.messages.create(
                model="claude-sonnet-4-20250514",
                max_tokens=2048,
                messages=[{"role": "user", "content": prompt}],
            )

            # レスポンスからJSON部分を抽出
            import json

            content_text = response.content[0].text

            # JSONブロックの抽出
            json_match = re.search(r"\[[\s\S]*\]", content_text)
            if json_match:
                tips_data = json.loads(json_match.group())

                tips = []
                for tip_data in tips_data:
                    tips.append(
                        Tip(
                            content=tip_data.get("content", ""),
                            category=tip_data.get("category", "config"),
                            tip_type=tip_data.get("tip_type", "best_practice"),
                            practicality_score=float(
                                tip_data.get("practicality_score", 50)
                            ),
                            reproducibility_score=float(
                                tip_data.get("reproducibility_score", 50)
                            ),
                            source_url="",
                            source_title=title,
                            extracted_by="ai",
                        )
                    )

                return tips
            else:
                logger.warning(f"Failed to parse AI extraction result for {title}")
                return []

        except Exception as e:
            logger.error(f"AI extraction failed: {e}")
            return []

    async def extract_tips(
        self, content: str, title: str, url: str, category: str, use_ai: bool = True
    ) -> list[Tip]:
        """
        記事からTipsを抽出（パターン + AI）

        Args:
            content: 記事本文
            title: 記事タイトル
            url: 記事URL
            category: カテゴリ
            use_ai: AI抽出を使用するか

        Returns:
            抽出されたTipsリスト
        """
        all_tips = []

        # パターンマッチング抽出
        pattern_tips = self._extract_by_pattern(content, category)
        for tip in pattern_tips:
            tip.source_url = url
            tip.source_title = title
        all_tips.extend(pattern_tips)

        # AI抽出
        if use_ai and self.client:
            ai_tips = await self._extract_by_ai(content, title, category)
            for tip in ai_tips:
                tip.source_url = url
            all_tips.extend(ai_tips)

        # 重複除去（内容が80%以上一致するものを除外）
        unique_tips = self._deduplicate_tips(all_tips)

        logger.info(
            f"Extracted {len(unique_tips)} tips from {title} "
            f"(pattern: {len(pattern_tips)}, ai: {len(ai_tips) if use_ai else 0})"
        )

        return unique_tips

    def _deduplicate_tips(self, tips: list[Tip]) -> list[Tip]:
        """
        重複Tipsを除去

        Args:
            tips: Tipsリスト

        Returns:
            重複除去後のTipsリスト
        """
        if not tips:
            return []

        unique = [tips[0]]

        for tip in tips[1:]:
            is_duplicate = False

            for existing in unique:
                # 内容の類似度チェック（簡易実装）
                similarity = self._calculate_similarity(tip.content, existing.content)
                if similarity > 0.8:
                    is_duplicate = True
                    break

            if not is_duplicate:
                unique.append(tip)

        return unique

    def _calculate_similarity(self, text1: str, text2: str) -> float:
        """
        テキストの類似度を計算（簡易版）

        Args:
            text1: テキスト1
            text2: テキスト2

        Returns:
            類似度 (0-1)
        """
        # 正規化
        t1 = text1.lower().strip()
        t2 = text2.lower().strip()

        # 完全一致
        if t1 == t2:
            return 1.0

        # 部分一致
        shorter = min(len(t1), len(t2))
        longer = max(len(t1), len(t2))

        if shorter == 0:
            return 0.0

        # 共通部分の長さ
        common_length = sum(1 for i in range(shorter) if t1[i] == t2[i])

        return common_length / longer
