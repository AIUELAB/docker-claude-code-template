import { GoogleGenerativeAI } from "@google/generative-ai";
import { ReviewProposal, ReviewerConfig } from "../types";
import { generateUnifiedDiff, countChangedLines, isEmptyDiff } from "../utils/diffUtils";
import { calculateRiskScore } from "../utils/riskUtils";
import { REVIEW_PROMPTS } from "../prompts/reviewerPrompts";

export class ReviewerGamma {
  private genAI: GoogleGenerativeAI;
  private config: ReviewerConfig;

  constructor(config: ReviewerConfig) {
    this.config = config;
    this.genAI = new GoogleGenerativeAI(config.apiKey);
  }

  async review(filePath: string, content: string): Promise<ReviewProposal> {
    const startTime = Date.now();

    try {
      // 1. プロンプトの構築
      const prompt = this.buildPrompt(filePath, content);

      // 2. Gemini APIの呼び出し
      const model = this.genAI.getGenerativeModel({
        model: this.config.model,
        generationConfig: {
          temperature: this.config.temperature,
          maxOutputTokens: this.config.maxTokens,
        },
      });

      const result = await model.generateContent(prompt);
      const response = await result.response;

      // 3. レスポンスのパース
      const parsed = this.parseResponse(response.text());

      // 4. Unified Diffの生成
      const unifiedDiff = generateUnifiedDiff(
        filePath,
        content,
        parsed.modifiedContent
      );

      // 5. 変更がない場合はエラー
      if (isEmptyDiff(unifiedDiff)) {
        throw new Error("No changes proposed by Reviewer-Gamma");
      }

      // 6. 変更行数の計算
      const changedLines = countChangedLines(unifiedDiff);

      // 7. リスク評価
      const riskAssessment = calculateRiskScore(unifiedDiff, filePath);

      // 8. ReviewProposalの構築
      const proposal: ReviewProposal = {
        provider: "GAMMA",
        providerModel: this.config.model,
        filePath,
        unifiedDiff,
        summary: parsed.summary,
        reasoning: parsed.reasoning,
        changedLines,
        confidence: parsed.confidence,
        riskAssessment,
        generatedAt: new Date().toISOString(),
        executionTime: Date.now() - startTime,
      };

      return proposal;
    } catch (error) {
      if (error instanceof Error) {
        throw new Error(
          `Reviewer-Gamma failed for ${filePath}: ${error.message}`
        );
      }
      throw error;
    }
  }

  private buildPrompt(filePath: string, content: string): string {
    // Geminiはsystemプロンプトとuserプロンプトを統合
    return `${REVIEW_PROMPTS.GAMMA.system}

${REVIEW_PROMPTS.GAMMA.user
  .replace("{FILE_PATH}", filePath)
  .replace("{FILE_CONTENT}", content)}`;
  }

  private parseResponse(responseText: string): {
    modifiedContent: string;
    summary: string;
    reasoning: string;
    confidence: number;
  } {
    try {
      // JSON形式のレスポンスをパース
      // マークダウンコードブロックを除去（```json ... ``` や ``` ... ```）
      let jsonText = responseText.trim();
      if (jsonText.startsWith("```")) {
        // 最初の改行までを削除（```json など）
        jsonText = jsonText.substring(jsonText.indexOf("\n") + 1);
        // 最後の```を削除
        if (jsonText.endsWith("```")) {
          jsonText = jsonText.substring(0, jsonText.lastIndexOf("```"));
        }
        jsonText = jsonText.trim();
      }

      const parsed = JSON.parse(jsonText);

      // 必須フィールドの検証
      if (!parsed.modified_content) {
        throw new Error("Missing 'modified_content' in response");
      }
      if (!parsed.summary) {
        throw new Error("Missing 'summary' in response");
      }
      if (!parsed.reasoning) {
        throw new Error("Missing 'reasoning' in response");
      }
      if (typeof parsed.confidence !== "number") {
        throw new Error("Missing or invalid 'confidence' in response");
      }

      return {
        modifiedContent: parsed.modified_content,
        summary: parsed.summary,
        reasoning: parsed.reasoning,
        confidence: Math.max(0, Math.min(1, parsed.confidence)),
      };
    } catch (error) {
      if (error instanceof SyntaxError) {
        throw new Error(`Failed to parse JSON response: ${error.message}`);
      }
      throw error;
    }
  }
}
