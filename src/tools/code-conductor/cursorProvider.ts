import { readFile } from "node:fs/promises";
import { ProviderProposal } from "./types";

// なぜ: ネットワーク未設定でも動作するよう、デフォルトは"無変更"提案を返す
async function proposeNoopDiff(filePath: string): Promise<string> {
  // 最小のunified diff（変更なし）。実運用ではCursor AIの差分を返す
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

/**
 * Reviewer-Cursor: Cursor AI統合レビュアー
 *
 * なぜ: .cursorrulesに完全準拠した第三のレビューワとして提供。
 * 将来の実装切替ポイント: 以下のproposeNoopDiff呼び出しを実際のCursor API呼び出しに置換可能。
 *
 * 実装切替例:
 * ```typescript
 * // import { callCursorAPI } from "./cursorClient"; // 仮想
 * // const unifiedDiff = await callCursorAPI(filePath, reviewerCursorPrompt);
 * ```
 */
export async function reviewerCursor(filePath: string): Promise<ProviderProposal> {
  // 🔧 実装切替ポイント: ここで実際のCursor AI APIを呼び出す
  // 現状はスタブ挙動（無変更Diff）
  const unifiedDiff = await proposeNoopDiff(filePath);
  return {
    provider: "CURSOR",
    filePath,
    unifiedDiff,
    changedLines: 0, // なぜ: スタブ実装では変更なし
  };
}
