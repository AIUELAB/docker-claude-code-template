import Anthropic from "@anthropic-ai/sdk";
import { ReviewProposal, ReviewerConfig } from "../types";
import { generateUnifiedDiff, countChangedLines, isEmptyDiff } from "../utils/diffUtils";
import { calculateRiskScore } from "../utils/riskUtils";
import { REVIEW_PROMPTS } from "../prompts/reviewerPrompts";

export class ReviewerAlpha {
  private client: Anthropic;
  private config: ReviewerConfig;

  constructor(config: ReviewerConfig) {
    this.config = config;
    this.client = new Anthropic({
      apiKey: config.apiKey,
    });
  }

  async review(filePath: string, content: string): Promise<ReviewProposal> {
    const startTime = Date.now();

    try {
      // 1. プロンプトの構築
      const prompt = this.buildPrompt(filePath, content);

      // 2. Claude APIの呼び出し
      const response = await this.client.messages.create(
        {
          model: this.config.model,
          max_tokens: this.config.maxTokens,
          temperature: this.config.temperature,
          system: prompt.system,
          messages: [
            {
              role: "user",
              content: prompt.user,
            },
          ],
        },
        {
          timeout: this.config.timeout,
        }
      );

      // 3. レスポンスのパース
      const result = this.parseResponse(response);

      // 4. Unified Diffの生成
      const unifiedDiff = generateUnifiedDiff(
        filePath,
        content,
        result.modifiedContent
      );

      // 5. 変更がない場合はエラー
      if (isEmptyDiff(unifiedDiff)) {
        throw new Error("No changes proposed by Reviewer-Alpha");
      }

      // 6. 変更行数の計算
      const changedLines = countChangedLines(unifiedDiff);

      // 7. リスク評価
      const riskAssessment = calculateRiskScore(unifiedDiff, filePath);

      // 8. ReviewProposalの構築
      const proposal: ReviewProposal = {
        provider: "ALPHA",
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
          `Reviewer-Alpha failed for ${filePath}: ${error.message}`
        );
      }
      throw error;
    }
  }

  private buildPrompt(
    filePath: string,
    content: string
  ): { system: string; user: string } {
    return {
      system: REVIEW_PROMPTS.ALPHA.system,
      user: REVIEW_PROMPTS.ALPHA.user
        .replace("{FILE_PATH}", filePath)
        .replace("{FILE_CONTENT}", content),
    };
  }

  private parseResponse(response: Anthropic.Message): {
    modifiedContent: string;
    summary: string;
    reasoning: string;
    confidence: number;
  } {
    const content = response.content[0];
    if (content.type !== "text") {
      throw new Error("Unexpected response type from Claude");
    }

    try {
      // JSON形式のレスポンスをパース
      const parsed = JSON.parse(content.text);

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
