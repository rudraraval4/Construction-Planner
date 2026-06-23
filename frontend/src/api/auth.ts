import { api } from "./client";
import { useAuthStore } from "@/stores/authStore";
import type { User } from "@/types";

// Tokens are set as httpOnly cookies by the server; these calls return the user.
export async function register(payload: {
  email: string;
  password: string;
  name: string;
  organization?: string;
  phone?: string;
}): Promise<User> {
  const { data } = await api.post<User>("/auth/register", payload);
  return data;
}

export async function login(email: string, password: string): Promise<User> {
  const { data } = await api.post<User>("/auth/login", { email, password });
  return data;
}

export async function me(): Promise<User> {
  const { data } = await api.get<User>("/auth/me");
  return data;
}

export async function logout(): Promise<void> {
  try {
    await api.post("/auth/logout");
  } finally {
    useAuthStore.getState().clear();
  }
}
