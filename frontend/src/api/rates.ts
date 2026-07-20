import { api } from "./client";

export interface RateEntry {
  code: string;
  bucket: string;
  description: string;
  unit: string;
  default_rate: number;
  effective_rate: number;
  is_overridden: boolean;
  source: string;
}

export async function listRates(projectId: number): Promise<RateEntry[]> {
  const { data } = await api.get<RateEntry[]>(`/projects/${projectId}/rates`);
  return data;
}

export interface CityRatePreview {
  code: string;
  bucket: string;
  description: string;
  unit: string;
  city_rate: number;
  default_rate: number;
}

export interface CityPreview {
  input_city: string;
  matched_city: string | null;
  covered: boolean;
  rates: CityRatePreview[];
  covered_cities: string[];
}

export async function previewCityRates(city: string): Promise<CityPreview> {
  const { data } = await api.get<CityPreview>("/rates/city-preview", { params: { city } });
  return data;
}

export async function getOverrides(projectId: number): Promise<Record<string, number>> {
  const { data } = await api.get<{ overrides: Record<string, number> }>(
    `/projects/${projectId}/rate-overrides`,
  );
  return data.overrides;
}

export async function saveOverrides(
  projectId: number,
  overrides: Record<string, number>,
): Promise<Record<string, number>> {
  const { data } = await api.put<{ overrides: Record<string, number> }>(
    `/projects/${projectId}/rate-overrides`,
    { overrides },
  );
  return data.overrides;
}
