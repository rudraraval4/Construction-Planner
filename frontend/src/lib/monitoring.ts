import * as Sentry from "@sentry/react";

/**
 * Initialise Sentry when VITE_SENTRY_DSN is set; otherwise no-op.
 * Keeps error tracking out of local dev unless explicitly configured.
 */
export function initMonitoring(): void {
  const dsn = import.meta.env.VITE_SENTRY_DSN;
  if (!dsn) return;
  Sentry.init({
    dsn,
    environment: import.meta.env.MODE,
    tracesSampleRate: 0.1,
  });
}
