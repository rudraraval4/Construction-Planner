import { useEffect, useMemo, useState } from "react";
import { previewScenario, type ScenarioOverrides, type ScenarioResult } from "@/api/reports";
import type { Report } from "@/api/reports";
import type { Project, ProjectSpecs } from "@/types";
import { getApiErrorMessage } from "@/lib/errors";

const TIERS = ["basic", "standard", "premium", "luxury"] as const;
type Tier = (typeof TIERS)[number];

const OVERRIDES: Array<{
  key: keyof ScenarioOverrides;
  label: string;
  options: { value: string; label: string }[];
}> = [
  {
    key: "quality_tier",
    label: "Quality tier",
    options: TIERS.map((t) => ({ value: t, label: t[0].toUpperCase() + t.slice(1) })),
  },
  {
    key: "flooring_type",
    label: "Flooring",
    options: [
      { value: "ceramic", label: "Ceramic" },
      { value: "vitrified", label: "Vitrified" },
      { value: "marble_indian", label: "Indian marble" },
      { value: "marble_italian", label: "Italian marble" },
    ],
  },
  {
    key: "paint_type",
    label: "Paint",
    options: [
      { value: "distemper", label: "Distemper" },
      { value: "emulsion", label: "Emulsion" },
      { value: "premium_emulsion", label: "Premium emulsion" },
    ],
  },
  {
    key: "door_window_type",
    label: "Doors / windows",
    options: [
      { value: "flush_aluminium", label: "Flush + Aluminium" },
      { value: "wood_upvc", label: "Wood + uPVC" },
      { value: "teak_upvc", label: "Teak + uPVC" },
      { value: "teak_aluminium", label: "Teak + Aluminium" },
    ],
  },
  {
    key: "electrical_tier",
    label: "Electrical",
    options: TIERS.map((t) => ({ value: t, label: t[0].toUpperCase() + t.slice(1) })),
  },
  {
    key: "plumbing_tier",
    label: "Plumbing",
    options: TIERS.map((t) => ({ value: t, label: t[0].toUpperCase() + t.slice(1) })),
  },
];

function fmtINR(n: number): string {
  if (n >= 10_000_000) return `₹${(n / 10_000_000).toFixed(2)} Cr`;
  if (n >= 100_000) return `₹${(n / 100_000).toFixed(2)} L`;
  return `₹${Math.round(n).toLocaleString("en-IN")}`;
}
function fmtFull(n: number): string {
  return `₹${Math.round(n).toLocaleString("en-IN")}`;
}

function nextTier(t: Tier | undefined): Tier {
  const i = t ? TIERS.indexOf(t) : 1;
  return i < TIERS.length - 1 ? TIERS[i + 1] : TIERS[Math.max(0, i - 1)];
}

interface Props {
  projectId: number;
  project: Project;
  baseReport: Report;
}

export default function ScenarioCompare({ projectId, project, baseReport }: Props) {
  const baseTier = (project.specs?.quality_tier as Tier | undefined) ?? "standard";
  const [overrides, setOverrides] = useState<ScenarioOverrides>({
    quality_tier: nextTier(baseTier),
  });
  const [alt, setAlt] = useState<ScenarioResult | null>(null);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState<string | null>(null);

  async function run(o: ScenarioOverrides) {
    setLoading(true);
    setError(null);
    try {
      setAlt(await previewScenario(projectId, o));
    } catch (e: unknown) {
      setError(getApiErrorMessage(e, "Failed to run scenario"));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    run(overrides);
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, []);

  function update(key: keyof ScenarioOverrides, value: string) {
    const next = { ...overrides };
    if (!value) delete next[key];
    else next[key] = value;
    setOverrides(next);
  }

  const baseTotal = baseReport.cost_summary.total_cost;
  const altTotal = alt?.cost_summary.total_cost ?? 0;
  const delta = altTotal - baseTotal;
  const deltaPct = baseTotal > 0 ? (delta / baseTotal) * 100 : 0;

  const baseByCategory = useMemo(() => {
    const m: Record<string, number> = {};
    for (const b of baseReport.boq) m[b.category] = (m[b.category] ?? 0) + b.amount;
    return m;
  }, [baseReport.boq]);

  const categoryDiffs = useMemo(() => {
    if (!alt) return [];
    const altMap: Record<string, number> = {};
    for (const r of alt.boq_by_category) altMap[r.category] = r.amount;
    const allCats = new Set([...Object.keys(baseByCategory), ...Object.keys(altMap)]);
    const rows = Array.from(allCats).map((c) => ({
      category: c,
      base: baseByCategory[c] ?? 0,
      alt: altMap[c] ?? 0,
      delta: (altMap[c] ?? 0) - (baseByCategory[c] ?? 0),
    }));
    return rows.sort((a, b) => Math.abs(b.delta) - Math.abs(a.delta));
  }, [alt, baseByCategory]);

  return (
    <div className="space-y-6">
      {/* Picker */}
      <div className="rounded-lg border border-slate-200 bg-white p-5">
        <div className="mb-3 flex items-baseline justify-between">
          <div>
            <h3 className="text-base font-semibold text-slate-900">Compare scenario</h3>
            <p className="text-xs text-slate-500">
              Tweak any spec below — the engine re-runs without changing your saved project.
            </p>
          </div>
          <button
            onClick={() => run(overrides)}
            disabled={loading}
            className="rounded-md bg-brand-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-brand-700 disabled:opacity-50"
          >
            {loading ? "Running…" : "Recalculate"}
          </button>
        </div>
        <div className="grid grid-cols-2 gap-3 sm:grid-cols-3">
          {OVERRIDES.map((o) => {
            const baseVal = project.specs?.[o.key as keyof ProjectSpecs] ?? "";
            const altVal = (overrides[o.key] as string | undefined) ?? "";
            return (
              <div key={o.key as string}>
                <label className="text-xs font-medium text-slate-600">
                  {o.label}
                  <span className="ml-1 text-slate-400">(base: {baseVal || "—"})</span>
                </label>
                <select
                  value={altVal}
                  onChange={(e) => update(o.key, e.target.value)}
                  className="mt-0.5 w-full rounded-md border border-slate-300 px-2 py-1.5 text-sm"
                >
                  <option value="">— same as base —</option>
                  {o.options.map((opt) => (
                    <option key={opt.value} value={opt.value}>
                      {opt.label}
                    </option>
                  ))}
                </select>
              </div>
            );
          })}
        </div>
      </div>

      {error && <div className="rounded-md bg-red-50 px-3 py-2 text-sm text-red-700">{error}</div>}

      {/* Side-by-side totals */}
      {alt && (
        <div className="grid gap-4 md:grid-cols-3">
          <ScenarioCard
            title="Base (saved)"
            subtitle={`Quality: ${baseTier}`}
            cost={baseTotal}
            psf={baseReport.cost_summary.cost_per_sqft}
            muted
          />
          <ScenarioCard
            title="Alternative"
            subtitle={
              Object.entries(overrides)
                .map(([k, v]) => `${k.split("_")[0]}: ${v}`)
                .join(" · ") || "no change"
            }
            cost={altTotal}
            psf={alt.cost_summary.cost_per_sqft}
            highlight
          />
          <div
            className={`rounded-lg border p-5 ${delta > 0 ? "border-red-200 bg-red-50/60" : delta < 0 ? "border-emerald-200 bg-emerald-50/60" : "border-slate-200 bg-white"}`}
          >
            <p className="text-xs font-medium uppercase tracking-wide text-slate-500">Difference</p>
            <p
              className={`mt-1 text-2xl font-semibold ${delta > 0 ? "text-red-700" : delta < 0 ? "text-emerald-700" : "text-slate-900"}`}
            >
              {delta >= 0 ? "+" : ""}
              {fmtINR(Math.abs(delta) * (delta < 0 ? -1 : 1))}
            </p>
            <p className="mt-0.5 text-xs text-slate-600">
              {deltaPct >= 0 ? "+" : ""}
              {deltaPct.toFixed(1)}% vs base
            </p>
            <p className="mt-3 text-xs text-slate-500">
              Per sqft:{" "}
              <strong>
                {fmtFull(alt.cost_summary.cost_per_sqft - baseReport.cost_summary.cost_per_sqft)}
              </strong>
            </p>
          </div>
        </div>
      )}

      {/* Category diff table */}
      {alt && categoryDiffs.length > 0 && (
        <div className="rounded-lg border border-slate-200 bg-white p-5">
          <h3 className="mb-3 text-base font-semibold text-slate-900">Where the cost moves</h3>
          <div className="overflow-hidden rounded-md border border-slate-200">
            <table className="w-full text-sm">
              <thead className="bg-slate-50 text-xs uppercase tracking-wide text-slate-500">
                <tr>
                  <th className="px-3 py-2 text-left">Category</th>
                  <th className="px-3 py-2 text-right">Base</th>
                  <th className="px-3 py-2 text-right">Alternative</th>
                  <th className="px-3 py-2 text-right">Δ</th>
                </tr>
              </thead>
              <tbody>
                {categoryDiffs.map((r) => {
                  const up = r.delta > 0;
                  const same = Math.abs(r.delta) < 1;
                  return (
                    <tr key={r.category} className="border-t border-slate-100">
                      <td className="px-3 py-2 text-slate-900">{r.category}</td>
                      <td className="px-3 py-2 text-right tabular-nums text-slate-600">
                        {fmtFull(r.base)}
                      </td>
                      <td className="px-3 py-2 text-right tabular-nums text-slate-900">
                        {fmtFull(r.alt)}
                      </td>
                      <td
                        className={`px-3 py-2 text-right tabular-nums font-medium ${same ? "text-slate-400" : up ? "text-red-700" : "text-emerald-700"}`}
                      >
                        {same ? "—" : `${up ? "+" : ""}${fmtFull(r.delta)}`}
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
          <p className="mt-3 text-xs text-slate-500">
            Excludes custom items (they're the same on both sides). Sorted by largest absolute
            change.
          </p>
        </div>
      )}
    </div>
  );
}

function ScenarioCard({
  title,
  subtitle,
  cost,
  psf,
  muted,
  highlight,
}: {
  title: string;
  subtitle: string;
  cost: number;
  psf: number;
  muted?: boolean;
  highlight?: boolean;
}) {
  return (
    <div
      className={`rounded-lg border p-5 ${
        highlight
          ? "border-brand-300 bg-brand-50/40"
          : muted
            ? "border-slate-200 bg-slate-50"
            : "border-slate-200 bg-white"
      }`}
    >
      <p className="text-xs font-medium uppercase tracking-wide text-slate-500">{title}</p>
      <p className="mt-1 text-2xl font-semibold text-slate-900">{fmtINR(cost)}</p>
      <p className="mt-0.5 text-xs text-slate-600">{fmtFull(psf)} / sqft</p>
      <p className="mt-3 truncate text-xs text-slate-500" title={subtitle}>
        {subtitle}
      </p>
    </div>
  );
}
