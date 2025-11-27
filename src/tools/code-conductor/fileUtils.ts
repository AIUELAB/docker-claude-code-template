import { readdir } from "node:fs/promises";
import { join, relative } from "node:path";

function globToRegex(glob: string): RegExp {
  const escaped = glob
    .replace(/[.+^${}()|\[\]\\]/g, "\\$&")
    .replace(/\*\*\//g, "(?:.*/)?")
    .replace(/\*\*/g, ".*")
    .replace(/\*/g, "[^/]*");
  return new RegExp(`^${escaped}$`);
}

async function walk(dir: string, acc: string[] = [], root = dir): Promise<string[]> {
  const entries = await readdir(dir, { withFileTypes: true });
  for (const e of entries) {
    const p = join(dir, e.name);
    if (e.isDirectory()) {
      await walk(p, acc, root);
    } else if (e.isFile()) {
      acc.push(relative(process.cwd(), p));
    }
  }
  return acc;
}

export async function listMatchingFiles(globs: string[]): Promise<string[]> {
  const cwd = process.cwd();
  // なぜ: 無関係な巨大ディレクトリを避けるため、まずは src/ のみ走査
  let projectFiles: string[] = [];
  try {
    projectFiles = await walk(join(cwd, "src"));
  } catch {
    // src が無い場合はCWD全体（小規模前提）
    projectFiles = await walk(cwd);
  }
  const regexes = globs.map(globToRegex);
  return projectFiles.filter((p) => regexes.some((r) => r.test(p)));
}


