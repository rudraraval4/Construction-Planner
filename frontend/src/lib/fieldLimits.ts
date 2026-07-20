/**
 * Numeric bounds for project fields. These MIRROR the backend validation in
 * `backend/app/schemas/project.py` — keep the two in sync. Used to show limits
 * in the UI and flag out-of-range values before the user hits save.
 */
export interface Limit {
  min: number;
  max: number;
}

export const LIMITS = {
  // Basics
  plot_length_ft: { min: 1, max: 10_000 },
  plot_width_ft: { min: 1, max: 10_000 },
  plot_area_sqft: { min: 1, max: 10_000_000 },
  floors: { min: 1, max: 50 },
  bua_per_floor_sqft: { min: 1, max: 10_000_000 },
  total_bua_sqft: { min: 1, max: 10_000_000 },
  // Structure
  wall_thickness_external_mm: { min: 75, max: 600 },
  wall_thickness_internal_mm: { min: 75, max: 300 },
  slab_thickness_mm: { min: 100, max: 300 },
  floor_height_mm: { min: 2400, max: 5000 },
  // Advanced overrides
  custom_cement_bags_per_cum: { min: 0, max: 20 },
  custom_blocks_per_cum: { min: 0, max: 2000 },
  custom_mortar_fraction: { min: 0, max: 1 },
  // Custom-tier rates
  custom_finishing_rate_per_sqft: { min: 0, max: 100_000 },
  custom_electrical_lumpsum: { min: 0, max: 1_000_000_000 },
  custom_plumbing_lumpsum: { min: 0, max: 1_000_000_000 },
} as const satisfies Record<string, Limit>;

/** Human-readable range, e.g. "75–600 mm" — for field hints. */
export function rangeHint(limit: Limit, unit?: string): string {
  const u = unit ? ` ${unit}` : "";
  return `${limit.min.toLocaleString()}–${limit.max.toLocaleString()}${u}`;
}
