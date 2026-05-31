import { api } from "./client";

export interface BOQItem {
  id?: number;
  sequence: number;
  category: string;
  code: string | null;
  description: string;
  unit: string;
  quantity: number;
  rate: number;
  amount: number;
  notes: string | null;
  is_custom?: boolean;
}

export interface MaterialItem {
  material: string;
  unit: string;
  quantity: number;
  rate: number;
  amount: number;
}

export interface CostSummary {
  material_cost: number;
  labor_cost: number;
  equipment_cost: number;
  subtotal: number;
  overhead_percent: number;
  overhead_amount: number;
  contingency_percent: number;
  contingency_amount: number;
  gst_percent: number;
  gst_amount: number;
  total_cost: number;
  cost_per_sqft: number;
  rate_source: string;
  generated_at: string;
  notes: string | null;
}

export interface Report {
  project_id: number;
  cost_summary: CostSummary;
  boq: BOQItem[];
  materials: MaterialItem[];
  defaults_applied: string[];
}

export async function calculateReport(projectId: number): Promise<Report> {
  const { data } = await api.post<Report>(`/projects/${projectId}/calculate`);
  return data;
}

export async function getReport(projectId: number): Promise<Report> {
  const { data } = await api.get<Report>(`/projects/${projectId}/report`);
  return data;
}

export interface ScenarioOverrides {
  quality_tier?: string;
  flooring_type?: string;
  paint_type?: string;
  door_window_type?: string;
  electrical_tier?: string;
  plumbing_tier?: string;
  concrete_grade?: string;
  steel_grade?: string;
  wall_material?: string;
}

export interface ScenarioResult {
  cost_summary: CostSummary;
  boq_by_category: { category: string; amount: number }[];
  materials: { material: string; unit: string; quantity: number; amount: number }[];
  rate_source: string;
  overrides_applied: Record<string, string>;
}

export async function previewScenario(
  projectId: number,
  overrides: ScenarioOverrides,
): Promise<ScenarioResult> {
  const { data } = await api.post<ScenarioResult>(`/projects/${projectId}/scenario`, overrides);
  return data;
}

export async function downloadReportPdf(projectId: number, projectName: string): Promise<void> {
  const res = await api.get(`/projects/${projectId}/report/pdf`, { responseType: "blob" });
  const url = window.URL.createObjectURL(new Blob([res.data], { type: "application/pdf" }));
  const a = document.createElement("a");
  a.href = url;
  const safe = projectName.replace(/[^a-z0-9\-_]/gi, "_").slice(0, 60);
  a.download = `${safe || "estimate"}_estimate.pdf`;
  document.body.appendChild(a);
  a.click();
  a.remove();
  window.URL.revokeObjectURL(url);
}
