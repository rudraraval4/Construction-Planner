import { useEffect, useMemo, useState } from "react";
import { useNavigate } from "react-router-dom";
import { useAuthStore } from "@/stores/authStore";
import { logout } from "@/api/auth";
import { deleteProject, getProjectStats, listProjects, type ProjectStats } from "@/api/projects";
import type { Project } from "@/types";

type StatusFilter = "all" | "draft" | "calculated";
type SortKey = "updated" | "created" | "name" | "bua";

function fmtINR(n: number): string {
  if (!n) return "₹0";
  if (n >= 10_000_000) return `₹${(n / 10_000_000).toFixed(2)} Cr`;
  if (n >= 100_000) return `₹${(n / 100_000).toFixed(2)} L`;
  return `₹${n.toLocaleString("en-IN", { maximumFractionDigits: 0 })}`;
}

function fmtRelative(iso: string): string {
  const then = new Date(iso).getTime();
  const now = Date.now();
  const diff = Math.max(0, now - then);
  const mins = Math.floor(diff / 60_000);
  if (mins < 1) return "just now";
  if (mins < 60) return `${mins}m ago`;
  const hours = Math.floor(mins / 60);
  if (hours < 24) return `${hours}h ago`;
  const days = Math.floor(hours / 24);
  if (days < 7) return `${days}d ago`;
  return new Date(iso).toLocaleDateString("en-IN", {
    day: "2-digit",
    month: "short",
    year: "numeric",
  });
}

export default function Dashboard() {
  const { user } = useAuthStore();
  const navigate = useNavigate();

  async function handleLogout() {
    await logout();
    navigate("/login");
  }
  const [projects, setProjects] = useState<Project[]>([]);
  const [stats, setStats] = useState<ProjectStats | null>(null);
  const [loading, setLoading] = useState(true);

  const [search, setSearch] = useState("");
  const [status, setStatus] = useState<StatusFilter>("all");
  const [sort, setSort] = useState<SortKey>("updated");

  async function refresh() {
    setLoading(true);
    try {
      const [p, s] = await Promise.all([listProjects(), getProjectStats()]);
      setProjects(p);
      setStats(s);
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    refresh();
  }, []);

  async function handleDelete(e: React.MouseEvent, id: number) {
    e.stopPropagation();
    if (!confirm("Delete this project? This cannot be undone.")) return;
    await deleteProject(id);
    refresh();
  }

  const filtered = useMemo(() => {
    const q = search.trim().toLowerCase();
    let list = projects.filter((p) => {
      if (status !== "all" && p.status !== status) return false;
      if (!q) return true;
      return (
        p.name.toLowerCase().includes(q) ||
        (p.client_name?.toLowerCase().includes(q) ?? false) ||
        (p.city?.toLowerCase().includes(q) ?? false)
      );
    });
    list = [...list].sort((a, b) => {
      switch (sort) {
        case "name":
          return a.name.localeCompare(b.name);
        case "created":
          return new Date(b.created_at).getTime() - new Date(a.created_at).getTime();
        case "bua":
          return (b.total_bua_sqft ?? 0) - (a.total_bua_sqft ?? 0);
        case "updated":
        default:
          return new Date(b.updated_at).getTime() - new Date(a.updated_at).getTime();
      }
    });
    return list;
  }, [projects, search, status, sort]);

  return (
    <div className="min-h-screen bg-slate-50">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-4">
          <h1 className="text-lg font-semibold text-slate-900">Construction Planner</h1>
          <div className="flex items-center gap-3">
            <span className="text-sm text-slate-600">{user?.name}</span>
            {user?.is_admin && (
              <button
                onClick={() => navigate("/admin/rates")}
                className="rounded-md border border-slate-300 px-3 py-1.5 text-sm hover:bg-slate-100"
              >
                Rates
              </button>
            )}
            <button
              onClick={handleLogout}
              className="rounded-md border border-slate-300 px-3 py-1.5 text-sm hover:bg-slate-100"
            >
              Sign out
            </button>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-6xl px-6 py-8">
        <div className="mb-6 flex items-center justify-between">
          <div>
            <h2 className="text-2xl font-semibold text-slate-900">Projects</h2>
            <p className="text-sm text-slate-500">
              Click a project to edit, or jump to its report.
            </p>
          </div>
          <button
            onClick={() => navigate("/projects/new")}
            className="rounded-md bg-brand-600 px-4 py-2 text-sm font-medium text-white hover:bg-brand-700"
          >
            + New Project
          </button>
        </div>

        {/* Stats strip */}
        {stats && stats.total_projects > 0 && (
          <div className="mb-6 grid grid-cols-2 gap-3 sm:grid-cols-4">
            <StatCard
              label="Projects"
              value={String(stats.total_projects)}
              sub={`${stats.draft_count} draft · ${stats.calculated_count} calculated`}
            />
            <StatCard
              label="Total Built-up"
              value={`${stats.total_bua_sqft.toLocaleString("en-IN")} sqft`}
            />
            <StatCard
              label="Pipeline Value"
              value={fmtINR(stats.total_cost)}
              sub="Across calculated projects"
              accent
            />
            <StatCard
              label="Avg Cost / sqft"
              value={stats.avg_cost_per_sqft > 0 ? fmtINR(stats.avg_cost_per_sqft) : "—"}
            />
          </div>
        )}

        {/* Toolbar */}
        {(projects.length > 0 || search) && (
          <div className="mb-4 flex flex-wrap items-center gap-2">
            <input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search by name, client, or city…"
              className="flex-1 min-w-[200px] rounded-md border border-slate-300 px-3 py-2 text-sm focus:border-brand-500 focus:outline-none focus:ring-1 focus:ring-brand-500"
            />
            <div className="flex gap-1 rounded-md border border-slate-300 bg-white p-0.5">
              {(["all", "draft", "calculated"] as StatusFilter[]).map((s) => (
                <button
                  key={s}
                  onClick={() => setStatus(s)}
                  className={`rounded px-2.5 py-1 text-xs font-medium capitalize transition ${
                    status === s ? "bg-brand-600 text-white" : "text-slate-700 hover:bg-slate-100"
                  }`}
                >
                  {s}
                </button>
              ))}
            </div>
            <select
              value={sort}
              onChange={(e) => setSort(e.target.value as SortKey)}
              className="rounded-md border border-slate-300 bg-white px-3 py-2 text-sm focus:border-brand-500 focus:outline-none focus:ring-1 focus:ring-brand-500"
            >
              <option value="updated">Last modified</option>
              <option value="created">Newest</option>
              <option value="name">Name (A–Z)</option>
              <option value="bua">Built-up (largest)</option>
            </select>
          </div>
        )}

        {loading ? (
          <p className="text-sm text-slate-500">Loading…</p>
        ) : projects.length === 0 ? (
          <div className="rounded-lg border border-dashed border-slate-300 p-12 text-center">
            <p className="text-slate-600">No projects yet.</p>
            <p className="mt-1 text-sm text-slate-500">
              Click <strong>New Project</strong> to start.
            </p>
          </div>
        ) : filtered.length === 0 ? (
          <div className="rounded-lg border border-dashed border-slate-300 p-12 text-center">
            <p className="text-slate-600">No projects match your filters.</p>
            <button
              onClick={() => {
                setSearch("");
                setStatus("all");
              }}
              className="mt-2 text-sm text-brand-700 hover:underline"
            >
              Clear filters
            </button>
          </div>
        ) : (
          <div className="grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {filtered.map((p) => (
              <ProjectCard
                key={p.id}
                project={p}
                onDelete={handleDelete}
                onClick={() => navigate(`/projects/${p.id}`)}
                onReport={() => navigate(`/projects/${p.id}/report`)}
              />
            ))}
          </div>
        )}
      </main>
    </div>
  );
}

function StatCard({
  label,
  value,
  sub,
  accent,
}: {
  label: string;
  value: string;
  sub?: string;
  accent?: boolean;
}) {
  return (
    <div
      className={`rounded-lg border p-4 ${accent ? "border-brand-200 bg-brand-50/40" : "border-slate-200 bg-white"}`}
    >
      <p className="text-xs font-medium uppercase tracking-wide text-slate-500">{label}</p>
      <p className={`mt-1 text-xl font-semibold ${accent ? "text-brand-700" : "text-slate-900"}`}>
        {value}
      </p>
      {sub && <p className="mt-0.5 text-xs text-slate-500">{sub}</p>}
    </div>
  );
}

function ProjectCard({
  project,
  onDelete,
  onClick,
  onReport,
}: {
  project: Project;
  onDelete: (e: React.MouseEvent, id: number) => void;
  onClick: () => void;
  onReport: () => void;
}) {
  const p = project;
  const isCalc = p.status === "calculated";
  return (
    <div className="group flex flex-col rounded-lg border border-slate-200 bg-white p-5 shadow-sm transition hover:border-brand-300 hover:shadow-md">
      <div className="flex items-start justify-between">
        <button onClick={onClick} className="min-w-0 flex-1 text-left">
          <h3 className="truncate font-semibold text-slate-900" title={p.name}>
            {p.name}
          </h3>
          <div className="mt-1 flex flex-wrap items-center gap-1.5">
            <span
              className={`rounded-full px-2 py-0.5 text-[10px] font-medium uppercase tracking-wide ${
                isCalc ? "bg-emerald-50 text-emerald-700" : "bg-slate-100 text-slate-600"
              }`}
            >
              {p.status}
            </span>
            {p.specs?.quality_tier && (
              <span className="rounded-full bg-brand-50 px-2 py-0.5 text-[10px] font-medium uppercase tracking-wide text-brand-700">
                {p.specs.quality_tier}
              </span>
            )}
          </div>
        </button>
        <button
          onClick={(e) => onDelete(e, p.id)}
          className="opacity-0 transition-opacity text-xs text-red-600 hover:underline group-hover:opacity-100"
        >
          Delete
        </button>
      </div>

      <button onClick={onClick} className="mt-4 flex-1 text-left">
        <dl className="space-y-1 text-sm text-slate-600">
          <Row label={p.client_name ? "Client" : "City"} value={p.client_name ?? p.city ?? "—"} />
          {p.client_name && p.city && <Row label="City" value={p.city} />}
          <Row
            label="Built-up"
            value={p.total_bua_sqft ? `${p.total_bua_sqft.toLocaleString("en-IN")} sqft` : "—"}
          />
          <Row label="Floors" value={p.floors != null ? String(p.floors) : "—"} />
        </dl>
      </button>

      <p className="mt-3 text-[11px] text-slate-400">Updated {fmtRelative(p.updated_at)}</p>

      <div className="mt-3 flex gap-2 border-t border-slate-100 pt-3">
        <button
          onClick={onClick}
          className="flex-1 rounded-md border border-slate-300 px-3 py-1.5 text-xs font-medium text-slate-700 hover:bg-slate-50"
        >
          Edit
        </button>
        <button
          onClick={onReport}
          disabled={!isCalc}
          className={`flex-1 rounded-md px-3 py-1.5 text-xs font-medium ${
            isCalc
              ? "bg-brand-600 text-white hover:bg-brand-700"
              : "border border-slate-200 bg-slate-50 text-slate-400 cursor-not-allowed"
          }`}
          title={isCalc ? "" : "Generate the report first from the wizard"}
        >
          {isCalc ? "View Report" : "Not generated"}
        </button>
      </div>
    </div>
  );
}

function Row({ label, value }: { label: string; value: string }) {
  return (
    <div className="flex justify-between gap-2">
      <dt className="text-slate-500">{label}</dt>
      <dd className="truncate font-medium text-slate-900" title={value}>
        {value}
      </dd>
    </div>
  );
}
