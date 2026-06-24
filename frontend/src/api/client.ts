import axios, { AxiosError, type InternalAxiosRequestConfig } from "axios";
import { toast } from "@/stores/toastStore";
import { env } from "@/lib/env";

export const api = axios.create({
  baseURL: env.apiUrl,
  withCredentials: true, // send/receive httpOnly auth cookies
});

function getCookie(name: string): string | null {
  const match = document.cookie.match(new RegExp("(^|; )" + name + "=([^;]*)"));
  return match ? decodeURIComponent(match[2]) : null;
}

const MUTATING_METHODS = new Set(["post", "put", "patch", "delete"]);

// Attach the CSRF token (double-submit) on state-changing requests.
api.interceptors.request.use((config) => {
  const method = (config.method ?? "get").toLowerCase();
  if (MUTATING_METHODS.has(method)) {
    const csrf = getCookie("csrf_token");
    if (csrf) config.headers["X-CSRF-Token"] = csrf;
  }
  return config;
});

function redirectToLogin() {
  if (!window.location.pathname.startsWith("/login")) {
    window.location.href = "/login";
  }
}

function isAuthEndpoint(url: string): boolean {
  return (
    url.includes("/auth/login") ||
    url.includes("/auth/register") ||
    url.includes("/auth/refresh") ||
    url.includes("/auth/logout")
  );
}

// Single in-flight refresh shared across concurrent 401s.
let refreshing: Promise<unknown> | null = null;

api.interceptors.response.use(
  (res) => res,
  async (error: AxiosError) => {
    const original = error.config as
      | (InternalAxiosRequestConfig & { _retry?: boolean })
      | undefined;
    const status = error.response?.status;
    const url = original?.url ?? "";

    if (status === 401 && original && !original._retry && !isAuthEndpoint(url)) {
      original._retry = true;
      try {
        refreshing ??= api.post("/auth/refresh").finally(() => {
          refreshing = null;
        });
        await refreshing;
        return api(original); // replay the original request with fresh cookies
      } catch {
        redirectToLogin();
        return Promise.reject(error);
      }
    }

    if (status === 401 && !isAuthEndpoint(url)) {
      redirectToLogin();
    } else if (status === undefined) {
      toast.error("Network error — please check your connection.");
    } else if (status >= 500) {
      toast.error("Server error — please try again in a moment.");
    }
    return Promise.reject(error);
  },
);
