import { describe, expect, it, vi, beforeEach } from "vitest";
import { render, screen, waitFor } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import Login from "./Login";

const navigate = vi.fn();
const loginFn = vi.fn();

vi.mock("react-router-dom", async () => {
  const actual = await vi.importActual<typeof import("react-router-dom")>("react-router-dom");
  return { ...actual, useNavigate: () => navigate };
});

vi.mock("@/api/auth", () => ({
  login: (email: string, password: string) => loginFn(email, password),
}));

function renderLogin() {
  return render(
    <MemoryRouter>
      <Login />
    </MemoryRouter>,
  );
}

describe("Login", () => {
  beforeEach(() => {
    navigate.mockReset();
    loginFn.mockReset();
  });

  it("submits credentials and navigates home on success", async () => {
    loginFn.mockResolvedValue({ id: 1, email: "a@test.com", name: "A" });
    const { container } = renderLogin();

    await userEvent.type(screen.getByRole("textbox"), "a@test.com");
    await userEvent.type(container.querySelector('input[type="password"]')!, "password123");
    await userEvent.click(screen.getByRole("button", { name: /sign in/i }));

    await waitFor(() => expect(loginFn).toHaveBeenCalledWith("a@test.com", "password123"));
    expect(navigate).toHaveBeenCalledWith("/");
  });

  it("validates the email client-side before calling the API", async () => {
    const { container } = renderLogin();
    await userEvent.type(screen.getByRole("textbox"), "not-an-email");
    await userEvent.type(container.querySelector('input[type="password"]')!, "secret");
    await userEvent.click(screen.getByRole("button", { name: /sign in/i }));

    expect(await screen.findByText("Enter a valid email")).toBeInTheDocument();
    expect(loginFn).not.toHaveBeenCalled();
  });

  it("shows an error message when login fails", async () => {
    const { AxiosError } = await import("axios");
    const err = new AxiosError("fail");
    err.response = {
      data: { detail: "Invalid email or password" },
      status: 401,
      statusText: "",
      headers: {},
      config: {} as never,
    };
    loginFn.mockRejectedValue(err);
    const { container } = renderLogin();

    await userEvent.type(screen.getByRole("textbox"), "a@test.com");
    await userEvent.type(container.querySelector('input[type="password"]')!, "wrong");
    await userEvent.click(screen.getByRole("button", { name: /sign in/i }));

    expect(await screen.findByText("Invalid email or password")).toBeInTheDocument();
    expect(navigate).not.toHaveBeenCalled();
  });
});
