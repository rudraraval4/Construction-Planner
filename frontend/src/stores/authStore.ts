import { create } from "zustand";
import type { User } from "@/types";

// Tokens live in httpOnly cookies (not readable by JS). We persist only the
// user profile for fast initial render; the session is validated against the
// server via /auth/me on protected routes.
const USER_KEY = "auth_user";

function loadUser(): User | null {
  try {
    const raw = localStorage.getItem(USER_KEY);
    return raw ? (JSON.parse(raw) as User) : null;
  } catch {
    return null;
  }
}

interface AuthState {
  user: User | null;
  setAuth: (user: User) => void;
  setUser: (user: User) => void;
  clear: () => void;
}

export const useAuthStore = create<AuthState>((set) => ({
  user: loadUser(),
  setAuth: (user) => {
    localStorage.setItem(USER_KEY, JSON.stringify(user));
    set({ user });
  },
  setUser: (user) => {
    localStorage.setItem(USER_KEY, JSON.stringify(user));
    set({ user });
  },
  clear: () => {
    localStorage.removeItem(USER_KEY);
    set({ user: null });
  },
}));
