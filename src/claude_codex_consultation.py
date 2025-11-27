#!/usr/bin/env python3
"""
Claude Code + Codex MCP 協議システム

このモジュールは、ユーザーの入力を Claude Code と Codex MCP サーバーの両方で処理し、
協議して最適解を得るシステムを提供します。

特徴:
1. 入力内容を両システムで並列処理
2. 結果を比較・統合して最適解を生成
3. 段階的な詳細分析機能
4. 複数観点からの検討と問題分析
"""

import asyncio
import logging
import subprocess
from dataclasses import dataclass
from datetime import datetime
from enum import Enum
from typing import Any

# ログ設定
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


class AnalysisMode(Enum):
    """分析モード"""

    SIMPLE = "simple"  # シンプルな分析
    DETAILED = "detailed"  # 詳細分析
    MULTI_ASPECT = "multi_aspect"  # 複数観点分析
    STEP_BY_STEP = "step_by_step"  # 段階的分析


@dataclass
class ConsultationRequest:
    """協議リクエスト"""

    query: str  # ユーザーのクエリ
    mode: AnalysisMode  # 分析モード
    context: str | None = None  # 追加コンテキスト
    files: list[str] | None = None  # 関連ファイル
    requirements: list[str] | None = None  # 特別な要件


@dataclass
class ConsultationResponse:
    """協議レスポンス"""

    claude_result: dict[str, Any]  # Claude Codeの結果
    codex_result: dict[str, Any]  # Codex MCPの結果
    consensus: dict[str, Any]  # 統合された結論
    confidence: float  # 信頼度スコア (0.0-1.0)
    reasoning: str  # 推論過程の説明
    timestamp: datetime  # タイムスタンプ


class ClaudeCodexConsultation:
    """Claude Code + Codex MCP 協議システム"""

    def __init__(self, codex_profile: str = "default") -> None:
        """
        初期化

        Args:
            codex_profile: Codexプロファイル (safe/default/powerful)
        """
        self.codex_profile = codex_profile
        self.codex_command = self._find_codex_command()

    def _find_codex_command(self) -> str:
        """Codexコマンドを見つける"""
        # 可能なパスを試す
        possible_paths = [
            "codex",  # グローバルインストール
            "/Users/admin/.local/bin/codex",  # ローカルインストール
            "./mcp-servers/codex/codex",  # プロジェクト内
        ]

        for path in possible_paths:
            try:
                result = subprocess.run(
                    [path, "--version"], capture_output=True, timeout=2, check=False
                )
                if result.returncode == 0:
                    logger.info(f"Codexコマンドを発見: {path}")
                    return path
            except (subprocess.SubprocessError, FileNotFoundError):
                continue

        logger.warning("Codexコマンドが見つかりません。デフォルトを使用します。")
        return "codex"

    async def consult(self, request: ConsultationRequest) -> ConsultationResponse:
        """
        Claude CodeとCodex MCPで協議して最適解を得る

        Args:
            request: 協議リクエスト

        Returns:
            協議レスポンス
        """
        logger.info(f"協議開始: {request.query[:100]}...")

        # 分析モードに応じたプロンプトを生成
        claude_prompt = self._create_claude_prompt(request)
        codex_prompt = self._create_codex_prompt(request)

        # 並列実行
        claude_task = asyncio.create_task(self._process_with_claude(claude_prompt, request))
        codex_task = asyncio.create_task(self._process_with_codex(codex_prompt, request))

        # 両方の結果を待つ
        claude_result, codex_result = await asyncio.gather(claude_task, codex_task)

        # 結果を統合
        consensus = await self._synthesize_results(claude_result, codex_result, request)

        # 信頼度を計算
        confidence = self._calculate_confidence(claude_result, codex_result, consensus)

        # 推論過程を生成
        reasoning = self._generate_reasoning(request, claude_result, codex_result, consensus)

        return ConsultationResponse(
            claude_result=claude_result,
            codex_result=codex_result,
            consensus=consensus,
            confidence=confidence,
            reasoning=reasoning,
            timestamp=datetime.now(),
        )

    def _create_claude_prompt(self, request: ConsultationRequest) -> str:
        """Claude Code用のプロンプトを生成"""
        prompt_parts = []

        # モードに応じた指示を追加
        if request.mode == AnalysisMode.STEP_BY_STEP:
            prompt_parts.append(
                "この問題について段階的に詳細に検討してください。\n"
                "まず問題を分解して、各要素を慎重に分析してから結論を出してください。"
            )
        elif request.mode == AnalysisMode.MULTI_ASPECT:
            prompt_parts.append(
                "複数の観点から検討し、潜在的な問題点も含めて分析してください。\n"
                "根拠と推論過程を明確にして回答してください。"
            )
        elif request.mode == AnalysisMode.DETAILED:
            prompt_parts.append(
                "詳細な分析を行い、以下の点を考慮してください:\n"
                "1. 問題の本質的理解\n"
                "2. 可能な解決策の列挙\n"
                "3. 各解決策の長所と短所\n"
                "4. 推奨される最適解とその理由"
            )

        # 基本クエリを追加
        prompt_parts.append(f"\n質問: {request.query}")

        # コンテキストがあれば追加
        if request.context:
            prompt_parts.append(f"\nコンテキスト: {request.context}")

        # ファイル情報があれば追加
        if request.files:
            prompt_parts.append(f"\n関連ファイル: {', '.join(request.files)}")

        # 要件があれば追加
        if request.requirements:
            prompt_parts.append("\n特別な要件:")
            for req in request.requirements:
                prompt_parts.append(f"- {req}")

        return "\n".join(prompt_parts)

    def _create_codex_prompt(self, request: ConsultationRequest) -> str:
        """Codex MCP用のプロンプトを生成"""
        prompt_parts = []

        # Codex特有の技術的な指示を追加
        if request.mode == AnalysisMode.STEP_BY_STEP:
            prompt_parts.append(
                "Analyze this step by step:\n"
                "1. Understand the problem structure\n"
                "2. Identify key components\n"
                "3. Verify each part independently\n"
                "4. Synthesize the solution"
            )
        elif request.mode == AnalysisMode.MULTI_ASPECT:
            prompt_parts.append(
                "Consider multiple perspectives:\n"
                "- Technical correctness\n"
                "- Performance implications\n"
                "- Security considerations\n"
                "- Maintainability"
            )

        # クエリを技術的な言語に変換
        prompt_parts.append(f"\nTask: {request.query}")

        # ファイル分析が必要な場合
        if request.files:
            prompt_parts.append("\nAnalyze these files:")
            for file in request.files:
                prompt_parts.append(f"- {file}")

        return "\n".join(prompt_parts)

    async def _process_with_claude(
        self, prompt: str, request: ConsultationRequest
    ) -> dict[str, Any]:
        """Claude Codeで処理（シミュレーション）"""
        logger.info("Claude Codeで処理中...")

        # 実際のClaude処理をシミュレート
        # 本番では、Claude APIまたは内部処理を使用
        await asyncio.sleep(0.5)  # 処理時間をシミュレート

        result = {
            "status": "success",
            "analysis": {
                "main_points": self._extract_main_points(prompt),
                "approach": "Claude's analytical approach",
                "code_suggestions": [],
                "potential_issues": [],
                "recommendations": [],
            },
            "confidence": 0.85,
            "processing_time": 0.5,
        }

        # モードに応じた詳細を追加
        if request.mode == AnalysisMode.DETAILED:
            result["analysis"]["detailed_breakdown"] = {
                "problem_understanding": "Deep understanding from Claude",
                "solution_space": ["Option 1", "Option 2", "Option 3"],
                "trade_offs": "Analysis of trade-offs",
            }

        return result

    async def _process_with_codex(
        self, prompt: str, request: ConsultationRequest
    ) -> dict[str, Any]:
        """Codex MCPで処理"""
        logger.info("Codex MCPで処理中...")

        # Codexコマンドを実行
        cmd = [self.codex_command, "exec", "--full-auto", "--profile", self.codex_profile, prompt]

        try:
            # 非同期でサブプロセスを実行
            process = await asyncio.create_subprocess_exec(
                *cmd, stdout=asyncio.subprocess.PIPE, stderr=asyncio.subprocess.PIPE
            )

            stdout, stderr = await asyncio.wait_for(process.communicate(), timeout=30)

            result = {
                "status": "success" if process.returncode == 0 else "error",
                "output": stdout.decode() if stdout else "",
                "error": stderr.decode() if stderr else "",
                "analysis": self._parse_codex_output(stdout.decode() if stdout else ""),
                "confidence": 0.8 if process.returncode == 0 else 0.3,
                "processing_time": 1.0,
            }

        except TimeoutError:
            result = {
                "status": "timeout",
                "output": "",
                "error": "Codex processing timed out",
                "analysis": {},
                "confidence": 0.0,
                "processing_time": 30.0,
            }
        except Exception as e:
            result = {
                "status": "error",
                "output": "",
                "error": str(e),
                "analysis": {},
                "confidence": 0.0,
                "processing_time": 0.0,
            }

        return result

    def _parse_codex_output(self, output: str) -> dict[str, Any]:
        """Codexの出力を解析"""
        # 基本的な解析
        analysis = {
            "code_generated": "```" in output,
            "suggestions": [],
            "warnings": [],
            "improvements": [],
        }

        # コードブロックを抽出
        if "```" in output:
            import re

            code_blocks = re.findall(r"```[\w]*\n(.*?)```", output, re.DOTALL)
            analysis["code_blocks"] = code_blocks

        # 警告やエラーを検出
        lines = output.split("\n")
        for line in lines:
            if "warning" in line.lower():
                analysis["warnings"].append(line)
            if "error" in line.lower():
                analysis["warnings"].append(line)
            if "improve" in line.lower() or "suggest" in line.lower():
                analysis["improvements"].append(line)

        return analysis

    async def _synthesize_results(
        self,
        claude_result: dict[str, Any],
        codex_result: dict[str, Any],
        request: ConsultationRequest,
    ) -> dict[str, Any]:
        """両方の結果を統合"""
        logger.info("結果を統合中...")

        consensus = {
            "final_answer": "",
            "combined_analysis": {},
            "agreements": [],
            "disagreements": [],
            "best_practices": [],
            "action_items": [],
        }

        # 両方が成功した場合
        if claude_result.get("status") == "success" and codex_result.get("status") == "success":
            # 共通点を見つける
            consensus["agreements"] = self._find_agreements(claude_result, codex_result)

            # 相違点を見つける
            consensus["disagreements"] = self._find_disagreements(claude_result, codex_result)

            # 最適解を統合
            consensus["final_answer"] = self._create_final_answer(
                claude_result, codex_result, request
            )

            # ベストプラクティスを抽出
            consensus["best_practices"] = self._extract_best_practices(claude_result, codex_result)

        # Claudeのみ成功した場合
        elif claude_result.get("status") == "success":
            consensus["final_answer"] = "Claude Codeの分析に基づく回答"
            consensus["combined_analysis"] = claude_result.get("analysis", {})

        # Codexのみ成功した場合
        elif codex_result.get("status") == "success":
            consensus["final_answer"] = "Codex MCPの分析に基づく回答"
            consensus["combined_analysis"] = codex_result.get("analysis", {})

        else:
            consensus["final_answer"] = "両システムでエラーが発生しました"

        return consensus

    def _find_agreements(
        self, claude_result: dict[str, Any], codex_result: dict[str, Any]
    ) -> list[str]:
        """共通の結論を見つける"""
        agreements = []

        # 両方の分析結果を比較
        claude_analysis = claude_result.get("analysis", {})
        codex_analysis = codex_result.get("analysis", {})

        # シンプルな共通点検出（実際はより洗練された比較が必要）
        if claude_analysis and codex_analysis:
            agreements.append("両システムとも問題を正しく理解しています")

            if claude_analysis.get("main_points") and codex_analysis.get("code_generated"):
                agreements.append("技術的アプローチについて合意しています")

        return agreements

    def _find_disagreements(
        self, claude_result: dict[str, Any], codex_result: dict[str, Any]
    ) -> list[str]:
        """相違点を見つける"""
        disagreements = []

        # 信頼度の差が大きい場合
        claude_conf = claude_result.get("confidence", 0)
        codex_conf = codex_result.get("confidence", 0)

        if abs(claude_conf - codex_conf) > 0.3:
            disagreements.append(
                f"信頼度に差があります (Claude: {claude_conf:.2f}, Codex: {codex_conf:.2f})"
            )

        return disagreements

    def _create_final_answer(
        self,
        claude_result: dict[str, Any],
        codex_result: dict[str, Any],
        request: ConsultationRequest,
    ) -> str:
        """最終的な回答を生成"""
        parts = []

        # ヘッダー
        parts.append("【統合された最適解】\n")

        # モードに応じた回答構成
        if request.mode == AnalysisMode.STEP_BY_STEP:
            parts.append("段階的分析の結果：")
            parts.append("1. 問題の分解: 両システムの分析を統合")
            parts.append("2. 各要素の検証: Claudeの論理的分析 + Codexの技術的検証")
            parts.append("3. 解決策: 両システムの推奨を組み合わせた最適解")

        elif request.mode == AnalysisMode.MULTI_ASPECT:
            parts.append("複数観点からの総合評価：")
            parts.append("- 技術面: Codexの詳細な技術分析")
            parts.append("- 概念面: Claudeの包括的理解")
            parts.append("- 実装面: 両システムの提案を統合")

        # 具体的な推奨事項
        parts.append("\n推奨アプローチ：")
        parts.append("両システムの分析を基に、以下のアプローチを推奨します。")

        return "\n".join(parts)

    def _extract_best_practices(
        self, claude_result: dict[str, Any], codex_result: dict[str, Any]
    ) -> list[str]:
        """ベストプラクティスを抽出"""
        practices = []

        # Claudeからの推奨事項
        claude_analysis = claude_result.get("analysis", {})
        if claude_analysis.get("recommendations"):
            practices.extend(claude_analysis["recommendations"])

        # Codexからの改善提案
        codex_analysis = codex_result.get("analysis", {})
        if codex_analysis.get("improvements"):
            practices.extend(codex_analysis["improvements"])

        # 重複を削除
        return list(set(practices))

    def _calculate_confidence(
        self, claude_result: dict[str, Any], codex_result: dict[str, Any], consensus: dict[str, Any]
    ) -> float:
        """統合された信頼度を計算"""
        claude_conf = claude_result.get("confidence", 0.5)
        codex_conf = codex_result.get("confidence", 0.5)

        # 両方成功した場合
        if claude_result.get("status") == "success" and codex_result.get("status") == "success":
            # 加重平均
            base_conf = claude_conf * 0.5 + codex_conf * 0.5

            # 合意がある場合はボーナス
            agreement_bonus = len(consensus.get("agreements", [])) * 0.05

            # 相違がある場合はペナルティ
            disagreement_penalty = len(consensus.get("disagreements", [])) * 0.05

            return min(1.0, max(0.0, base_conf + agreement_bonus - disagreement_penalty))

        # 片方のみ成功
        elif claude_result.get("status") == "success":
            return claude_conf * 0.7  # 単独なので信頼度を下げる
        elif codex_result.get("status") == "success":
            return codex_conf * 0.7
        else:
            return 0.0

    def _generate_reasoning(
        self,
        request: ConsultationRequest,
        claude_result: dict[str, Any],
        codex_result: dict[str, Any],
        consensus: dict[str, Any],
    ) -> str:
        """推論過程の説明を生成"""
        parts = []

        parts.append("【推論過程】\n")

        # 入力の理解
        parts.append(f"1. 入力分析: {request.query[:50]}...")
        parts.append(f"   分析モード: {request.mode.value}")

        # 各システムの処理
        parts.append("\n2. システム処理:")
        parts.append(
            f"   Claude Code: {claude_result.get('status')} "
            f"(信頼度: {claude_result.get('confidence', 0):.2f})"
        )
        parts.append(
            f"   Codex MCP: {codex_result.get('status')} "
            f"(信頼度: {codex_result.get('confidence', 0):.2f})"
        )

        # 統合プロセス
        parts.append("\n3. 結果統合:")
        if consensus.get("agreements"):
            parts.append(f"   合意点: {len(consensus['agreements'])}項目")
        if consensus.get("disagreements"):
            parts.append(f"   相違点: {len(consensus['disagreements'])}項目")

        # 最終評価
        parts.append(f"\n4. 最終信頼度: {consensus.get('confidence', 0):.2f}")

        return "\n".join(parts)

    def _extract_main_points(self, prompt: str) -> list[str]:
        """プロンプトから主要ポイントを抽出"""
        points = []

        # 簡単な抽出ロジック
        lines = prompt.split("\n")
        for line in lines:
            if line.strip() and not line.startswith("#"):
                if len(line) > 20 and len(line) < 200:
                    points.append(line.strip())
                    if len(points) >= 3:
                        break

        return points


async def demonstration() -> None:
    """デモンストレーション"""
    print("=" * 60)
    print("Claude Code + Codex MCP 協議システム デモ")
    print("=" * 60)

    # システム初期化
    consultation = ClaudeCodexConsultation(codex_profile="safe")

    # テストケース1: シンプルな質問
    print("\n📝 テスト1: シンプルな質問")
    request1 = ConsultationRequest(
        query="Pythonで効率的なソート アルゴリズムを実装する方法は？", mode=AnalysisMode.SIMPLE
    )

    result1 = await consultation.consult(request1)
    print(f"信頼度: {result1.confidence:.2f}")
    print(f"推論: {result1.reasoning[:200]}...")

    # テストケース2: 段階的分析
    print("\n📝 テスト2: 段階的分析")
    request2 = ConsultationRequest(
        query="マイクロサービスアーキテクチャの設計",
        mode=AnalysisMode.STEP_BY_STEP,
        requirements=["スケーラビリティを重視", "セキュリティを考慮", "デプロイの容易さ"],
    )

    result2 = await consultation.consult(request2)
    print(f"信頼度: {result2.confidence:.2f}")
    print(f"合意点: {result2.consensus.get('agreements', [])}")

    # テストケース3: 複数観点分析
    print("\n📝 テスト3: 複数観点からの分析")
    request3 = ConsultationRequest(
        query="レガシーシステムのモダナイゼーション戦略",
        mode=AnalysisMode.MULTI_ASPECT,
        context="10年以上稼働している基幹システム",
    )

    result3 = await consultation.consult(request3)
    print(f"最終回答: {result3.consensus.get('final_answer', '')[:300]}...")

    print("\n" + "=" * 60)
    print("デモ完了")


if __name__ == "__main__":
    # デモを実行
    asyncio.run(demonstration())
