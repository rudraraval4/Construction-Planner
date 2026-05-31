import { api } from "./client";
import type { BOQItem } from "./reports";

export interface CustomBOQInput {
  category: string;
  description: string;
  unit: string;
  quantity: number;
  rate: number;
  notes?: string | null;
}

export async function listCustomItems(projectId: number): Promise<BOQItem[]> {
  const { data } = await api.get<BOQItem[]>(`/projects/${projectId}/boq/custom`);
  return data;
}

export async function addCustomItem(projectId: number, payload: CustomBOQInput): Promise<BOQItem> {
  const { data } = await api.post<BOQItem>(`/projects/${projectId}/boq/custom`, payload);
  return data;
}

export async function updateCustomItem(
  projectId: number,
  itemId: number,
  payload: CustomBOQInput,
): Promise<BOQItem> {
  const { data } = await api.patch<BOQItem>(
    `/projects/${projectId}/boq/custom/${itemId}`,
    payload,
  );
  return data;
}

export async function deleteCustomItem(projectId: number, itemId: number): Promise<void> {
  await api.delete(`/projects/${projectId}/boq/custom/${itemId}`);
}
