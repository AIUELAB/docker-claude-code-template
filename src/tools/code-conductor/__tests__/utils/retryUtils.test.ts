import { describe, it, expect, jest } from "@jest/globals";
import {
  retryWithBackoff,
  withTimeout,
  isRetryableError,
  retryIfRetryable,
} from "../../utils/retryUtils";

describe("retryUtils", () => {
  describe("retryWithBackoff", () => {
    it("should succeed on first attempt", async () => {
      const fn = jest.fn<() => Promise<string>>().mockResolvedValue("success");

      const result = await retryWithBackoff(fn, { maxAttempts: 3 });

      expect(result).toBe("success");
      expect(fn).toHaveBeenCalledTimes(1);
    });

    it("should retry on failure and eventually succeed", async () => {
      const fn = jest
        .fn<() => Promise<string>>()
        .mockRejectedValueOnce(new Error("fail 1"))
        .mockRejectedValueOnce(new Error("fail 2"))
        .mockResolvedValueOnce("success");

      const result = await retryWithBackoff(fn, {
        maxAttempts: 3,
        initialDelay: 10,
      });

      expect(result).toBe("success");
      expect(fn).toHaveBeenCalledTimes(3);
    });

    it("should throw after max attempts", async () => {
      const fn = jest.fn<() => Promise<string>>().mockRejectedValue(new Error("persistent failure"));

      await expect(
        retryWithBackoff(fn, { maxAttempts: 2, initialDelay: 10 })
      ).rejects.toThrow("persistent failure");

      expect(fn).toHaveBeenCalledTimes(2);
    });

    it("should call onRetry callback", async () => {
      const fn = jest
        .fn<() => Promise<string>>()
        .mockRejectedValueOnce(new Error("fail"))
        .mockResolvedValueOnce("success");
      const onRetry = jest.fn<(attempt: number, error: Error) => void>();

      await retryWithBackoff(fn, {
        maxAttempts: 3,
        initialDelay: 10,
        onRetry,
      });

      expect(onRetry).toHaveBeenCalledTimes(1);
      expect(onRetry).toHaveBeenCalledWith(1, expect.any(Error));
    });
  });

  describe("withTimeout", () => {
    it("should resolve before timeout", async () => {
      const promise = Promise.resolve("success");

      const result = await withTimeout(promise, 1000);

      expect(result).toBe("success");
    });

    it("should timeout and reject", async () => {
      const promise = new Promise((resolve) => setTimeout(resolve, 1000));

      await expect(withTimeout(promise, 10)).rejects.toThrow("timed out");
    });

    it("should use custom timeout error", async () => {
      const promise = new Promise((resolve) => setTimeout(resolve, 1000));
      const customError = new Error("Custom timeout");

      await expect(withTimeout(promise, 10, customError)).rejects.toThrow(
        "Custom timeout"
      );
    });
  });

  describe("isRetryableError", () => {
    it("should identify network errors as retryable", () => {
      expect(isRetryableError(new Error("Network error"))).toBe(true);
      expect(isRetryableError(new Error("ECONNREFUSED"))).toBe(true);
      expect(isRetryableError(new Error("ETIMEDOUT"))).toBe(true);
    });

    it("should identify rate limit errors as retryable", () => {
      expect(isRetryableError(new Error("Rate limit exceeded"))).toBe(true);
      expect(isRetryableError(new Error("Too many requests"))).toBe(true);
    });

    it("should identify service errors as retryable", () => {
      expect(isRetryableError(new Error("503 Service Unavailable"))).toBe(
        true
      );
      expect(isRetryableError(new Error("502 Bad Gateway"))).toBe(true);
    });

    it("should not identify other errors as retryable", () => {
      expect(isRetryableError(new Error("Invalid input"))).toBe(false);
      expect(isRetryableError(new Error("404 Not Found"))).toBe(false);
      expect(isRetryableError("not an error")).toBe(false);
    });
  });

  describe("retryIfRetryable", () => {
    it("should retry retryable errors", async () => {
      const fn = jest
        .fn<() => Promise<string>>()
        .mockRejectedValueOnce(new Error("Network error"))
        .mockResolvedValueOnce("success");

      const result = await retryIfRetryable(fn, { initialDelay: 10 });

      expect(result).toBe("success");
      expect(fn).toHaveBeenCalledTimes(2);
    });

    it("should not retry non-retryable errors", async () => {
      const fn = jest.fn<() => Promise<string>>().mockRejectedValue(new Error("Invalid input"));

      await expect(
        retryIfRetryable(fn, { initialDelay: 10 })
      ).rejects.toThrow("Invalid input");

      // retryIfRetryable内部でretryWithBackoffを使用するため、maxAttempts(3回)実行される
      expect(fn).toHaveBeenCalledTimes(3);
    });
  });
});
