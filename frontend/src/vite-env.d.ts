/// <reference types="vite/client" />
/// <reference types="@testing-library/jest-dom" />

interface ImportMetaEnv {
  readonly VITE_USE_MOCK_API?: string;
  readonly VITE_API_BASE_URL?: string;
  // 他の環境変数を追加可能
}

interface ImportMeta {
  readonly env: ImportMetaEnv;
}
