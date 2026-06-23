import { beforeEach, describe, expect, it } from "vitest";
import { useAuthStore } from "./authStore";
import type { User } from "@/types";

const USER: User = {
  id: 1,
  email: "a@test.com",
  name: "A",
  organization: null,
  phone: null,
  is_admin: false,
  created_at: "2026-01-01T00:00:00",
};

describe("authStore", () => {
  beforeEach(() => {
    localStorage.clear();
    useAuthStore.getState().clear();
  });

  it("persists the user on setAuth", () => {
    useAuthStore.getState().setAuth(USER);
    expect(useAuthStore.getState().user).toEqual(USER);
    expect(localStorage.getItem("auth_user")).toContain("a@test.com");
  });

  it("clears the user and storage on clear", () => {
    useAuthStore.getState().setAuth(USER);
    useAuthStore.getState().clear();
    expect(useAuthStore.getState().user).toBeNull();
    expect(localStorage.getItem("auth_user")).toBeNull();
  });

  it("never stores a token (tokens live in httpOnly cookies)", () => {
    useAuthStore.getState().setAuth(USER);
    const raw = localStorage.getItem("auth_user") ?? "";
    expect(raw).not.toContain("token");
  });
});
