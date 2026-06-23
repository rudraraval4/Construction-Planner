import axios from "axios";

/**
 * Extract a human-readable message from an unknown error thrown by an API call.
 * Handles FastAPI's `{ detail: ... }` envelope (string or validation array),
 * falling back to the provided message.
 */
export function getApiErrorMessage(err: unknown, fallback = "Something went wrong"): string {
  if (axios.isAxiosError(err)) {
    const detail = err.response?.data?.detail;
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail) && detail.length > 0) {
      const first = detail[0];
      if (first && typeof first.msg === "string") return first.msg;
    }
    if (err.message) return err.message;
  }
  if (err instanceof Error && err.message) return err.message;
  return fallback;
}
