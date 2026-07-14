export interface User {
  id: number;
  email: string;
  name: string;
  organization: string | null;
  phone: string | null;
  is_admin: boolean;
  created_at: string;
}

export interface Project {
  id: number;
  name: string;
  client_name: string | null;
  city: string | null;
  state: string | null;
  pincode: string | null;
  project_type: "residential" | "commercial" | "mixed" | null;
  plot_length_ft: number | null;
  plot_width_ft: number | null;
  plot_area_sqft: number | null;
  floors: number | null;
  bua_per_floor_sqft: number | null;
  total_bua_sqft: number | null;
  status: string;
  created_at: string;
  updated_at: string;
  specs: ProjectSpecs | null;
}

export interface ProjectSpecs {
  structure_type: string | null;
  concrete_grade: string | null;
  steel_grade: string | null;
  wall_material: string | null;
  wall_thickness_external_mm: number | null;
  wall_thickness_internal_mm: number | null;
  slab_thickness_mm: number | null;
  floor_height_mm: number | null;
  quality_tier: string | null;
  flooring_type: string | null;
  door_window_type: string | null;
  paint_type: string | null;
  electrical_tier: string | null;
  plumbing_tier: string | null;
  custom_cement_bags_per_cum: number | null;
  custom_blocks_per_cum: number | null;
  custom_mortar_fraction: number | null;
  // Used only when the matching tier is "custom".
  custom_finishing_rate_per_sqft: number | null;
  custom_electrical_lumpsum: number | null;
  custom_plumbing_lumpsum: number | null;
}

export type ProjectCreate = Partial<
  Omit<Project, "id" | "status" | "created_at" | "updated_at" | "specs">
> & {
  name: string;
  specs?: Partial<ProjectSpecs>;
};
