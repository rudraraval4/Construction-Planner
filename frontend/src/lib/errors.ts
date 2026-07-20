import axios from "axios";

/** Friendly names for fields that appear in backend validation errors. */
const FIELD_LABELS: Record<string, string> = {
  name: "Project name",
  email: "Email",
  password: "Password",
  pincode: "PIN code",
  plot_length_ft: "Plot length (ft)",
  plot_width_ft: "Plot width (ft)",
  plot_area_sqft: "Plot area (sqft)",
  floors: "Total floors",
  bua_per_floor_sqft: "BUA per floor (sqft)",
  total_bua_sqft: "Total BUA (sqft)",
  wall_thickness_external_mm: "External wall thickness (mm)",
  wall_thickness_internal_mm: "Internal wall thickness (mm)",
  slab_thickness_mm: "Slab thickness (mm)",
  floor_height_mm: "Floor height (mm)",
  custom_cement_bags_per_cum: "Cement bags per cum",
  custom_blocks_per_cum: "Blocks per cum",
  custom_mortar_fraction: "Mortar fraction",
};

/** Turn a validation error `loc` (e.g. ["body","specs","slab_thickness_mm"]) into a label. */
function locToLabel(loc: unknown): string | null {
  if (!Array.isArray(loc)) return null;
  // Last string segment is the field; skip envelope segments like "body".
  const field = [...loc].reverse().find((p) => typeof p === "string" && p !== "body");
  if (typeof field !== "string") return null;
  return (
    FIELD_LABELS[field] ??
    // Fallback: snake_case -> "Snake case"
    field.replace(/_/g, " ").replace(/^./, (c) => c.toUpperCase())
  );
}

interface ValidationItem {
  loc?: unknown;
  msg?: unknown;
}

/** Format FastAPI's validation array, naming the offending field(s). */
function formatValidationErrors(items: ValidationItem[]): string | null {
  const parts = items
    .map((item) => {
      if (typeof item?.msg !== "string") return null;
      const label = locToLabel(item.loc);
      return label ? `${label}: ${item.msg}` : item.msg;
    })
    .filter((s): s is string => Boolean(s));

  if (parts.length === 0) return null;
  // Cap the list so the message stays readable.
  const shown = parts.slice(0, 3).join("; ");
  return parts.length > 3 ? `${shown} (+${parts.length - 3} more)` : shown;
}

/**
 * Extract a human-readable message from an unknown error thrown by an API call.
 * Handles FastAPI's `{ detail: ... }` envelope (string or validation array),
 * falling back to the provided message.
 */
export function getApiErrorMessage(err: unknown, fallback = "Something went wrong"): string {
  if (axios.isAxiosError(err)) {
    const detail = err.response?.data?.detail;
    if (typeof detail === "string") return detail;
    if (Array.isArray(detail) && detail.length > 0) {
      const formatted = formatValidationErrors(detail as ValidationItem[]);
      if (formatted) return formatted;
    }
    if (err.message) return err.message;
  }
  if (err instanceof Error && err.message) return err.message;
  return fallback;
}
