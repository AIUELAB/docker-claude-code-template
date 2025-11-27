import { readFile } from "node:fs/promises";
import { join } from "node:path";

// なぜ: ローカルでAPIキー未設定のときだけ、ユーザー指定のファイルから安全に補完するため
export async function ensureApiKeysFromTxtFiles(): Promise<void> {
  const baseDir = "/Users/admin/Documents/key";
  const candidates = [
    { env: "ANTHROPIC_API_KEY", file: "ANTHROPIC_API_KEY.txt" },
    { env: "OPENAI_API_KEY", file: "OPENAI_API_KEY.txt" },
  ];

  for (const { env, file } of candidates) {
    if (process.env[env]) continue;
    try {
      const p = join(baseDir, file);
      const raw = await readFile(p, "utf8");
      const value = raw.replace(/[\r\n]+/g, "").trim();
      if (value) process.env[env] = value;
    } catch {
      // 読み込み失敗は無視（CIなどではSecrets経由で設定される想定）
    }
  }
}


