import { api } from "./client";

export interface ScheduleActivity {
  id: number;
  sequence: number;
  key: string;
  name: string;
  phase: string;
  duration_days: number;
  start_day: number;
  end_day: number;
  predecessors: string;
  parallel_hint: string | null;
}

export interface Schedule {
  project_id: number;
  total_days: number;
  total_months: number;
  activity_count: number;
  phases: string[];
  activities: ScheduleActivity[];
}

export interface ComplianceItem {
  id: number;
  sequence: number;
  code: string;
  title: string;
  description: string;
  phase: string;
  authority: string;
  priority: "high" | "medium" | "low" | string;
  checked: boolean;
}

export interface Compliance {
  project_id: number;
  total_items: number;
  checked_items: number;
  items: ComplianceItem[];
}

export async function getSchedule(projectId: number): Promise<Schedule | null> {
  try {
    const { data } = await api.get<Schedule>(`/projects/${projectId}/schedule`);
    return data;
  } catch {
    return null;
  }
}

export async function getCompliance(projectId: number): Promise<Compliance | null> {
  try {
    const { data } = await api.get<Compliance>(`/projects/${projectId}/compliance`);
    return data;
  } catch {
    return null;
  }
}

export async function toggleCompliance(
  projectId: number,
  itemId: number,
  checked: boolean,
): Promise<ComplianceItem> {
  const { data } = await api.patch<ComplianceItem>(
    `/projects/${projectId}/compliance/${itemId}`,
    { checked },
  );
  return data;
}
