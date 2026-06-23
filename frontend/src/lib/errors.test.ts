import { describe, expect, it } from "vitest";
import { AxiosError } from "axios";
import { getApiErrorMessage } from "./errors";

function axiosErrorWith(data: unknown): AxiosError {
  const err = new AxiosError("Request failed");
  err.response = { data, status: 400, statusText: "", headers: {}, config: {} as never };
  return err;
}

describe("getApiErrorMessage", () => {
  it("extracts a string FastAPI detail", () => {
    expect(getApiErrorMessage(axiosErrorWith({ detail: "Project not found" }))).toBe(
      "Project not found",
    );
  });

  it("extracts the first message from a validation-error array", () => {
    const err = axiosErrorWith({ detail: [{ msg: "value is not a valid email address" }] });
    expect(getApiErrorMessage(err)).toBe("value is not a valid email address");
  });

  it("falls back to the provided message for a non-axios error", () => {
    expect(getApiErrorMessage(new Error("boom"), "fallback")).toBe("boom");
  });

  it("uses the fallback for an unknown value", () => {
    expect(getApiErrorMessage(null, "fallback")).toBe("fallback");
  });
});
