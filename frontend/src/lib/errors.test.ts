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

  it("names the offending field from the validation `loc`", () => {
    const err = axiosErrorWith({
      detail: [
        {
          loc: ["body", "specs", "wall_thickness_external_mm"],
          msg: "Input should be less than or equal to 600",
        },
      ],
    });
    expect(getApiErrorMessage(err)).toBe(
      "External wall thickness (mm): Input should be less than or equal to 600",
    );
  });

  it("humanizes unknown field names as a fallback", () => {
    const err = axiosErrorWith({
      detail: [{ loc: ["body", "some_new_field"], msg: "bad value" }],
    });
    expect(getApiErrorMessage(err)).toBe("Some new field: bad value");
  });

  it("joins multiple validation errors", () => {
    const err = axiosErrorWith({
      detail: [
        { loc: ["body", "plot_length_ft"], msg: "too big" },
        { loc: ["body", "floors"], msg: "too many" },
      ],
    });
    expect(getApiErrorMessage(err)).toBe("Plot length (ft): too big; Total floors: too many");
  });

  it("falls back to the provided message for a non-axios error", () => {
    expect(getApiErrorMessage(new Error("boom"), "fallback")).toBe("boom");
  });

  it("uses the fallback for an unknown value", () => {
    expect(getApiErrorMessage(null, "fallback")).toBe("fallback");
  });
});
