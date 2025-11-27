import OpenAI from "openai";
import { ReviewProposal, ReviewerConfig } from "../types";
import { generateUnifiedDiff, countChangedLines, isEmptyDiff } from "../utils/diffUtils";
import { calculateRiskScore } from "../utils/riskUtils";
import { REVIEW_PROMPTS } from "../prompts/reviewerPrompts";

export class ReviewerBeta {
  private client: OpenAI;
  private config: ReviewerConfig;

  constructor(config: ReviewerConfig) {
    this.config = config;
    this.client = new OpenAI({
      apiKey: config.apiKey,
      timeout: config.timeout,
    });
  }

  async review(filePath: string, content: string): Promise<ReviewProposal> {
    const startTime = Date.now();

    try {
      // 1. OpenAI APIの呼び出し
      const response = await this.client.chat.completions.create({
        model: this.config.model,
        max_tokens: this.config.maxTokens,
        temperature: this.config.temperature,
        response_format: { type: "json_object" },
        messages: [
          {
            role: "system",
            content: REVIEW_PROMPTS.BETA.system,
          },
          {
            role: "user",
            content: REVIEW_PROMPTS.BETA.user
              .replace("{FILE_PATH}", filePath)
              .replace("{FILE_CONTENT}", content),
          },
        ],
      });

      // 2. レスポンスのパース
      const result = this.parseResponse(response);

      // 3. Unified Diffの生成
      const unifiedDiff = generateUnifiedDiff(
        filePath,
        content,
        result.modifiedContent
      );

      // 4. 変更がない場合はエラー
      if (isEmptyDiff(unifiedDiff)) {
        throw new Error("No changes proposed by Reviewer-Beta");
      }

      // 5. 変更行数の計算
      const changedLines = countChangedLines(unifiedDiff);

      // 6. リスク評価
      const riskAssessment = calculateRiskScore(unifiedDiff, filePath);

      // 7. ReviewProposalの構築
      const proposal: ReviewProposal = {
        provider: "BETA",
        providerModel: this.config.model,
        filePath,
        unifiedDiff,
        summary: result.summary,
        reasoning: result.reasoning,
        changedLines,
        confidence: result.confidence,
        riskAssessment,
        generatedAt: new Date().toISOString(),
        executionTime: Date.now() - startTime,
      };

      return proposal;
    } catch (error) {
      if (error instanceof Error) {
        throw new Error(
          `Reviewer-Beta failed for ${filePath}: ${error.message}`
        );
      }
      throw error;
    }
  }

  private parseResponse(response: OpenAI.Chat.Completions.ChatCompletion): {
    modifiedContent: string;
    summary: string;
    reasoning: string;
    confidence: number;
  } {
    const message = response.choices[0]?.message;
    if (!message || !message.content) {
      throw new Error("No content in OpenAI response");
    }

    try {
      // JSON形式のレスポンスをパース
      const parsed = JSON.parse(message.content);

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
