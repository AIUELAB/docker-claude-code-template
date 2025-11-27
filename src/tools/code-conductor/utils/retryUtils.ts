/**
 * Exponential backoffを使用したリトライ機能
 */
export async function retryWithBackoff<T>(
  fn: () => Promise<T>,
  options: {
    maxAttempts?: number;
    initialDelay?: number;
    maxDelay?: number;
    backoffFactor?: number;
    onRetry?: (attempt: number, error: Error) => void;
  } = {}
): Promise<T> {
  const {
    maxAttempts = 3,
    initialDelay = 1000,
    maxDelay = 10000,
    backoffFactor = 2,
    onRetry,
  } = options;

  let lastError: Error | null = null;

  for (let attempt = 1; attempt <= maxAttempts; attempt++) {
    try {
      return await fn();
    } catch (error) {
      lastError = error instanceof Error ? error : new Error(String(error));

      // 最後の試行の場合はエラーをスロー
      if (attempt === maxAttempts) {
        throw lastError;
      }

      // リトライ前のコールバック
      if (onRetry) {
        onRetry(attempt, lastError);
      }

      // Exponential backoffによる遅延
      const delay = Math.min(
        initialDelay * Math.pow(backoffFactor, attempt - 1),
        maxDelay
      );

      await sleep(delay);
    }
  }

  // この行には到達しないはずだが、TypeScriptのために必要
  throw lastError!;
}

/**
 * 指定時間待機
 */
function sleep(ms: number): Promise<void> {
  return new Promise((resolve) => setTimeout(resolve, ms));
}

/**
 * タイムアウト付きでPromiseを実行
 */
export async function withTimeout<T>(
  promise: Promise<T>,
  timeoutMs: number,
  timeoutError?: Error
): Promise<T> {
  return Promise.race([
    promise,
    new Promise<T>((_, reject) =>
      setTimeout(
        () =>
          reject(
            timeoutError || new Error(`Operation timed out after ${timeoutMs}ms`)
          ),
        timeoutMs
      )
    ),
  ]);
}

/**
 * リトライ可能なエラーかどうかを判定
 */
export function isRetryableError(error: unknown): boolean {
  if (!(error instanceof Error)) {
    return false;
  }

  const message = error.message.toLowerCase();

  // ネットワークエラー
  if (
    message.includes("network") ||
    message.includes("econnrefused") ||
    message.includes("enotfound") ||
    message.includes("etimedout")
  ) {
    return true;
  }

  // レート制限
  if (message.includes("rate limit") || message.includes("too many requests")) {
    return true;
  }

  // 一時的なサービスエラー
  if (
    message.includes("503") ||
    message.includes("service unavailable") ||
    message.includes("502") ||
    message.includes("bad gateway")
  ) {
    return true;
  }

  return false;
}

/**
 * リトライ可能なエラーの場合のみリトライ
 */
export async function retryIfRetryable<T>(
  fn: () => Promise<T>,
  options: Parameters<typeof retryWithBackoff>[1] = {}
): Promise<T> {
  return retryWithBackoff(fn, {
    ...options,
    maxAttempts: 3,
  }).catch((error) => {
    if (isRetryableError(error)) {
      // リトライ可能だったがすべて失敗
      throw new Error(`Failed after retries: ${error.message}`);
    }
    // リトライ不可能なエラーはそのままスロー
    throw error;
  });
}
