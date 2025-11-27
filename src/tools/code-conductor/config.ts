import { CodeConductorConfig } from "./types";

// なぜ: 安全な初期値（dry-run・対象限定・小さな差分制限）を提供するため
export const defaultConfig: CodeConductorConfig = {
  mode: "dry-run",
  concurrency: 2,
  guards: {
    allowDirs: [
      "src/lib/**",
      "src/utils/**",
    ],
    denyPaths: [
      "app/api/**",
      "app/**/layout.tsx",
      "next.config.*",
      "package.json",
    ],
    maxChangedFiles: 1,
    maxChangedLines: 30,
    rejectIf: {
      addedMatches: [
        "^\\+.*export\\s+async\\s+function\\s+GET\\b",
        "^\\+.*any\\b",
        "^\\+.*process\\.env\\.",
      ],
      filePathMatches: [
        "app/.+/(page|layout)\\.tsx$",
      ],
      filePathEquals: [
        "package.json",
      ],
    },
  },
  targetGlobs: [
    "src/lib/**/*.{ts,tsx}",
    "src/utils/**/*.{ts,tsx}",
  ],
  logDir: "src/tools/code-conductor/logs",
};


