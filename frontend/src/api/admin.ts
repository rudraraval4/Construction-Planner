import { api } from "./client";

export interface Rate {
  id: number;
  scope: string;
  scope_key: string;
  bucket: string;
  code: string;
  value: number;
  unit: string | null;
  description: string | null;
  updated_at: string;
}

export async function listRates(params?: {
  scope?: string;
  scope_key?: string;
  bucket?: string;
}): Promise<Rate[]> {
  const { data } = await api.get<Rate[]>("/admin/rates", { params });
  return data;
}

export async function updateRate(
  id: number,
  patch: { value?: number; unit?: string | null; description?: string | null },
): Promise<Rate> {
  const { data } = await api.patch<Rate>(`/admin/rates/${id}`, patch);
  return data;
}
