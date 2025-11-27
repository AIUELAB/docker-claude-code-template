import { readFile } from "node:fs/promises";
import { ProviderProposal } from "./types";

// なぜ: ネットワーク未設定でも動作するよう、デフォルトは“無変更”提案を返す
async function proposeNoopDiff(filePath: string): Promise<string> {
  // 最小のunified diff（変更なし）。実運用ではLLMの差分を返す
  const content = await readFile(filePath, "utf8");
  const header = [
    `--- a/${filePath}`,
    `+++ b/${filePath}`,
    "@@ -1,1 +1,1 @@",
  ].join("\n");
  // 擬似的に同一行を置換（実質変更なし）。Guardで0行と判定されるよう工夫も可能だが、ここでは簡易化
  const firstLine = content.split(/\r?\n/)[0] ?? "";
  return `${header}\n-${firstLine}\n+${firstLine}`;
}

export async function reviewerAlpha(filePath: string): Promise<ProviderProposal> {
  // ここで実際はAnthropic Claude（Claude Code）を呼び出し、Unified Diffを生成
  // 本雛形では無変更の擬似Diffを返す
  const unifiedDiff = await proposeNoopDiff(filePath);
  return { provider: "ALPHA", filePath, unifiedDiff };
}

export async function reviewerBeta(filePath: string): Promise<ProviderProposal> {
  // ここで実際はOpenAI等のコードモデルを呼び出し、Unified Diffを生成
  const unifiedDiff = await proposeNoopDiff(filePath);
  return { provider: "BETA", filePath, unifiedDiff };
}


