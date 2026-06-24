/**
 * Validate and expose environment configuration. Logs a warning in production
 * builds if the API URL is missing so misconfiguration is visible.
 */
const apiUrl = import.meta.env.VITE_API_URL ?? "http://localhost:8000";

if (import.meta.env.PROD && !import.meta.env.VITE_API_URL) {
  console.warn("VITE_API_URL is not set; falling back to http://localhost:8000");
}

export const env = {
  apiUrl,
  sentryDsn: import.meta.env.VITE_SENTRY_DSN ?? "",
};
