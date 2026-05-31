import { api } from "./client";
import type { Project, ProjectCreate } from "@/types";

export async function listProjects(): Promise<Project[]> {
  const { data } = await api.get<Project[]>("/projects");
  return data;
}

export async function getProject(id: number): Promise<Project> {
  const { data } = await api.get<Project>(`/projects/${id}`);
  return data;
}

export async function createProject(payload: ProjectCreate): Promise<Project> {
  const { data } = await api.post<Project>("/projects", payload);
  return data;
}

export async function updateProject(id: number, payload: Partial<ProjectCreate>): Promise<Project> {
  const { data } = await api.put<Project>(`/projects/${id}`, payload);
  return data;
}

export async function deleteProject(id: number): Promise<void> {
  await api.delete(`/projects/${id}`);
}

export interface ProjectStats {
  total_projects: number;
  calculated_count: number;
  draft_count: number;
  total_bua_sqft: number;
  total_cost: number;
  avg_cost_per_sqft: number;
}

export async function getProjectStats(): Promise<ProjectStats> {
  const { data } = await api.get<ProjectStats>("/projects/stats");
  return data;
}
