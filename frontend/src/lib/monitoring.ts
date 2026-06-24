import * as Sentry from "@sentry/react";
import { env } from "@/lib/env";

/**
 * Initialise Sentry when VITE_SENTRY_DSN is set; otherwise no-op.
 * Keeps error tracking out of local dev unless explicitly configured.
 */
export function initMonitoring(): void {
  if (!env.sentryDsn) return;
  Sentry.init({
    dsn: env.sentryDsn,
    environment: import.meta.env.MODE,
    tracesSampleRate: 0.1,
  });
}
