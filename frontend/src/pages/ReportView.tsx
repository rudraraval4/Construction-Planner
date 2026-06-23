import { useEffect, useMemo, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { calculateReport, downloadReportPdf, getReport, type Report } from "@/api/reports";
import { getProject } from "@/api/projects";
import type { Project } from "@/types";
import RateCustomizer from "@/components/RateCustomizer";
import ScenarioCompare from "@/components/ScenarioCompare";
import { Donut } from "@/components/charts/Donut";
import { CategoryBars } from "@/components/charts/CategoryBars";
import ScheduleView from "@/components/ScheduleView";
import ComplianceView from "@/components/ComplianceView";
import { getCompliance, getSchedule, type Compliance, type Schedule } from "@/api/planning";
import { getApiErrorMessage } from "@/lib/errors";
import type { BOQItem } from "@/api/reports";

function fmtINR(n: number): string {
  if (n >= 10_000_000) return `₹${(n / 10_000_000).toFixed(2)} Cr`;
  if (n >= 100_000) return `₹${(n / 100_000).toFixed(2)} L`;
  return `₹${n.toLocaleString("en-IN", { maximumFractionDigits: 0 })}`;
}
function fmtFull(n: number): string {
  return `₹${n.toLocaleString("en-IN", { maximumFractionDigits: 0 })}`;
}
function fmtNum(n: number, decimals = 2): string {
  return n.toLocaleString("en-IN", { maximumFractionDigits: decimals });
}

export default function ReportView() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const projectId = Number(id);

  const [project, setProject] = useState<Project | null>(null);
  const [report, setReport] = useState<Report | null>(null);
  const [loading, setLoading] = useState(true);
  const [calculating, setCalculating] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [tab, setTab] = useState<
    "summary" | "boq" | "materials" | "schedule" | "compliance" | "compare"
  >("summary");
  const [showRates, setShowRates] = useState(false);
  const [downloadingPdf, setDownloadingPdf] = useState(false);
  const [schedule, setSchedule] = useState<Schedule | null>(null);
  const [compliance, setCompliance] = useState<Compliance | null>(null);

  async function loadAll() {
    setLoading(true);
    setError(null);
    try {
      const [p, r, sch, cmp] = await Promise.all([
        getProject(projectId),
        getReport(projectId).catch(() => null),
        getSchedule(projectId),
        getCompliance(projectId),
      ]);
      setProject(p);
      setReport(r);
      setSchedule(sch);
      setCompliance(cmp);
    } catch {
      setError("Failed to load project");
    } finally {
      setLoading(false);
    }
  }

  // Report is stale if project was updated after report was generated
  const isStale = useMemo(() => {
    if (!project || !report) return false;
    return (
      new Date(project.updated_at).getTime() >
      new Date(report.cost_summary.generated_at).getTime() + 1000
    );
  }, [project, report]);

  useEffect(() => {
    loadAll();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [projectId]);

  async function handleCalculate() {
    setCalculating(true);
    setError(null);
    try {
      const r = await calculateReport(projectId);
      setReport(r);
      // Schedule & compliance are auto-generated server-side on calculate
      const [sch, cmp] = await Promise.all([getSchedule(projectId), getCompliance(projectId)]);
      setSchedule(sch);
      setCompliance(cmp);
    } catch (err: unknown) {
      setError(getApiErrorMessage(err, "Calculation failed"));
    } finally {
      setCalculating(false);
    }
  }

  const grouped = useMemo(() => {
    if (!report) return {};
    return report.boq.reduce<Record<string, typeof report.boq>>((acc, item) => {
      (acc[item.category] ||= []).push(item);
      return acc;
    }, {});
  }, [report]);

  const categoryTotals = useMemo(() => {
    return Object.entries(grouped)
      .map(([cat, items]) => ({
        label: cat,
        value: items.reduce((s, it) => s + it.amount, 0),
      }))
      .sort((a, b) => b.value - a.value);
  }, [grouped]);

  if (loading) {
    return <div className="flex h-screen items-center justify-center text-slate-500">Loading…</div>;
  }

  return (
    <div className="min-h-screen bg-slate-50">
      <header className="border-b border-slate-200 bg-white print:hidden">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-6 py-4">
          <button
            onClick={() => navigate("/")}
            className="text-sm text-slate-600 hover:text-slate-900"
          >
            ← Back to projects
          </button>
          <h1 className="text-sm font-medium text-slate-700">{project?.name} — Report</h1>
          <div className="flex flex-wrap gap-2">
            <button
              onClick={() => navigate(`/projects/${projectId}`)}
              className="rounded-md border border-slate-300 px-3 py-1.5 text-sm hover:bg-slate-100"
            >
              Edit project
            </button>
            <button
              onClick={() => setShowRates(true)}
              className="rounded-md border border-slate-300 px-3 py-1.5 text-sm hover:bg-slate-100"
            >
              Customize
            </button>
            {report && project && (
              <button
                onClick={async () => {
                  setDownloadingPdf(true);
                  try {
                    await downloadReportPdf(projectId, project.name);
                  } catch (e: unknown) {
                    setError(getApiErrorMessage(e, "Failed to download PDF"));
                  } finally {
                    setDownloadingPdf(false);
                  }
                }}
                disabled={downloadingPdf}
                className="rounded-md border border-brand-600 bg-white px-3 py-1.5 text-sm font-medium text-brand-700 hover:bg-brand-50 disabled:opacity-50"
              >
                {downloadingPdf ? "Preparing…" : "↓ Download PDF"}
              </button>
            )}
            <button
              onClick={handleCalculate}
              disabled={calculating}
              className="rounded-md bg-brand-600 px-3 py-1.5 text-sm font-medium text-white hover:bg-brand-700 disabled:opacity-50"
            >
              {calculating ? "Calculating…" : report ? "Recalculate" : "Generate Report"}
            </button>
          </div>
        </div>
      </header>

      <main className="mx-auto max-w-6xl px-6 py-8">
        {error && (
          <div className="mb-4 rounded-md bg-red-50 px-3 py-2 text-sm text-red-700">{error}</div>
        )}

        {!report ? (
          <div className="rounded-lg border border-dashed border-slate-300 bg-white p-16 text-center">
            <h2 className="text-lg font-semibold text-slate-900">No report generated yet</h2>
            <p className="mt-2 text-sm text-slate-500">
              Click <strong>Generate Report</strong> to compute BOQ, materials, and full cost
              estimate from your project specs.
            </p>
            <p className="mt-1 text-sm text-slate-500">
              You can also <strong>Customize</strong> first to enter your actual rates and add items
              not covered by the engine.
            </p>
          </div>
        ) : (
          <>
            {/* Print-only header */}
            <div className="hidden print:block print:mb-6">
              <h1 className="text-2xl font-bold text-slate-900">{project?.name}</h1>
              <p className="text-sm text-slate-600">
                Preliminary Cost Report — generated{" "}
                {new Date(report.cost_summary.generated_at).toLocaleString("en-IN")}
              </p>
              {project?.client_name && (
                <p className="text-sm text-slate-600">Client: {project.client_name}</p>
              )}
              {project?.city && (
                <p className="text-sm text-slate-600">
                  Location:{" "}
                  {[project.city, project.state, project.pincode].filter(Boolean).join(", ")}
                </p>
              )}
              <p className="text-sm text-slate-600">
                Built-up area: {project?.total_bua_sqft} sqft | Floors: {project?.floors}
              </p>
            </div>

            {isStale && (
              <div className="mb-6 flex items-center justify-between rounded-md border border-amber-300 bg-amber-50 px-4 py-3 print:hidden">
                <div>
                  <p className="text-sm font-semibold text-amber-900">⚠ Report is out of date</p>
                  <p className="text-xs text-amber-800">
                    Project was edited at {new Date(project!.updated_at).toLocaleString("en-IN")} —
                    last calculation was at{" "}
                    {new Date(report.cost_summary.generated_at).toLocaleString("en-IN")}.
                  </p>
                </div>
                <button
                  onClick={handleCalculate}
                  disabled={calculating}
                  className="rounded-md bg-amber-600 px-4 py-2 text-sm font-medium text-white hover:bg-amber-700 disabled:opacity-50"
                >
                  {calculating ? "Recalculating…" : "Recalculate now"}
                </button>
              </div>
            )}

            <SummaryCards report={report} project={project} />

            {report.defaults_applied.length > 0 && (
              <div className="mb-6 rounded-md border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-900 print:hidden">
                <p className="font-medium">Defaults applied for missing inputs:</p>
                <ul className="mt-1 list-inside list-disc text-xs">
                  {report.defaults_applied.slice(0, 6).map((d, i) => (
                    <li key={i}>{d}</li>
                  ))}
                  {report.defaults_applied.length > 6 && (
                    <li>and {report.defaults_applied.length - 6} more…</li>
                  )}
                </ul>
              </div>
            )}

            <div className="mb-4 flex flex-wrap gap-2 border-b border-slate-200 print:hidden">
              {(["summary", "boq", "materials", "schedule", "compliance", "compare"] as const).map(
                (t) => {
                  const badge =
                    t === "compliance" && compliance
                      ? `${compliance.checked_items}/${compliance.total_items}`
                      : t === "schedule" && schedule
                        ? `${schedule.total_months}mo`
                        : null;
                  return (
                    <button
                      key={t}
                      onClick={() => setTab(t)}
                      className={`flex items-center gap-1.5 px-4 py-2 text-sm font-medium capitalize transition ${
                        tab === t
                          ? "border-b-2 border-brand-600 text-brand-700"
                          : "text-slate-600 hover:text-slate-900"
                      }`}
                    >
                      {t === "boq" ? "BOQ" : t}
                      {badge && (
                        <span className="rounded-full bg-slate-100 px-1.5 text-xs text-slate-600">
                          {badge}
                        </span>
                      )}
                    </button>
                  );
                },
              )}
            </div>

            {/* Screen: tabbed. Print: everything visible */}
            <div
              className={
                tab === "summary" ? "" : "hidden print:block print:mb-8 print:break-inside-avoid"
              }
            >
              <SectionHeading className="print:block hidden">Cost Summary</SectionHeading>
              <CostBreakdown report={report} categoryTotals={categoryTotals} />
            </div>

            <div
              className={tab === "boq" ? "" : "hidden print:block print:mt-8 print:break-before"}
            >
              <SectionHeading className="print:block hidden">Bill of Quantities</SectionHeading>
              <p className="mb-3 text-xs text-slate-500 print:hidden">
                Need an item not listed here? Click <strong>Customize</strong> (top right) →{" "}
                <strong>Custom items</strong> tab to add it.
              </p>
              <BOQTable grouped={grouped} />
            </div>

            <div
              className={
                tab === "materials" ? "" : "hidden print:block print:mt-8 print:break-inside-avoid"
              }
            >
              <SectionHeading className="print:block hidden">Material Requirements</SectionHeading>
              <MaterialsTable report={report} />
            </div>

            {schedule && (
              <div
                className={
                  tab === "schedule" ? "" : "hidden print:block print:mt-8 print:break-before"
                }
              >
                <SectionHeading className="print:block hidden">Schedule</SectionHeading>
                <ScheduleView schedule={schedule} />
              </div>
            )}

            {compliance && (
              <div
                className={
                  tab === "compliance" ? "" : "hidden print:block print:mt-8 print:break-before"
                }
              >
                <SectionHeading className="print:block hidden">Compliance Checklist</SectionHeading>
                <ComplianceView
                  compliance={compliance}
                  projectId={projectId}
                  onChange={setCompliance}
                />
              </div>
            )}

            {tab === "compare" && project && report && (
              <ScenarioCompare projectId={projectId} project={project} baseReport={report} />
            )}

            <div className="mt-8 rounded-md bg-slate-100 px-4 py-3 text-xs text-slate-600">
              <strong>Disclaimer:</strong> This is a preliminary estimate based on thumb-rule
              quantities and reference rates ({report.cost_summary.rate_source}). Final values
              require site verification, detailed structural design, and quotations from local
              contractors.
            </div>
          </>
        )}
      </main>

      <RateCustomizer
        projectId={projectId}
        open={showRates}
        onClose={() => setShowRates(false)}
        onSaved={async () => {
          await handleCalculate();
        }}
      />
    </div>
  );
}

function SectionHeading({
  children,
  className,
}: {
  children: React.ReactNode;
  className?: string;
}) {
  return (
    <h2 className={`mt-6 mb-3 text-lg font-semibold text-slate-900 ${className ?? ""}`}>
      {children}
    </h2>
  );
}

function SummaryCards({ report, project }: { report: Report; project: Project | null }) {
  const cs = report.cost_summary;
  return (
    <div className="mb-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
      <Card
        label="Total Cost"
        value={fmtINR(cs.total_cost)}
        accent="brand"
        subtitle={fmtFull(cs.total_cost)}
      />
      <Card
        label="Per sq ft"
        value={`₹${fmtNum(cs.cost_per_sqft, 0)}`}
        subtitle={`${project?.total_bua_sqft ?? 0} sqft BUA`}
      />
      <Card
        label="BOQ Items"
        value={String(report.boq.length)}
        subtitle={`${report.materials.length} materials`}
      />
      <Card
        label="Rate Source"
        value={cs.rate_source}
        subtitle={`Updated ${new Date(cs.generated_at).toLocaleString("en-IN")}`}
      />
    </div>
  );
}

function Card({
  label,
  value,
  subtitle,
  accent,
}: {
  label: string;
  value: string;
  subtitle?: string;
  accent?: "brand";
}) {
  return (
    <div
      className={`rounded-lg border bg-white p-5 shadow-sm print:break-inside-avoid ${accent === "brand" ? "border-brand-200" : "border-slate-200"}`}
    >
      <p className="text-xs font-medium uppercase tracking-wide text-slate-500">{label}</p>
      <p
        className={`mt-1 text-2xl font-semibold ${accent === "brand" ? "text-brand-700" : "text-slate-900"}`}
      >
        {value}
      </p>
      {subtitle && <p className="mt-1 text-xs text-slate-500">{subtitle}</p>}
    </div>
  );
}

function CostBreakdown({
  report,
  categoryTotals,
}: {
  report: Report;
  categoryTotals: { label: string; value: number }[];
}) {
  const cs = report.cost_summary;
  const rows = [
    { label: "Direct Cost (sum of BOQ)", amount: cs.subtotal, kind: "subtotal" as const },
    { label: `Contractor Overhead & Profit (${cs.overhead_percent}%)`, amount: cs.overhead_amount },
    { label: `Contingency (${cs.contingency_percent}%)`, amount: cs.contingency_amount },
    { label: `GST (${cs.gst_percent}%)`, amount: cs.gst_amount },
    { label: "Total Project Cost", amount: cs.total_cost, kind: "total" as const },
  ];

  const stackSlices = [
    { label: "Direct Cost", value: cs.subtotal, color: "#d97706" },
    { label: "Overhead", value: cs.overhead_amount, color: "#059669" },
    { label: "Contingency", value: cs.contingency_amount, color: "#0284c7" },
    { label: "GST", value: cs.gst_amount, color: "#7c3aed" },
  ];

  return (
    <div className="space-y-6">
      <div className="grid gap-6 lg:grid-cols-2">
        <div className="rounded-lg border border-slate-200 bg-white p-6 print:break-inside-avoid">
          <h3 className="mb-4 text-sm font-semibold uppercase tracking-wide text-slate-500">
            Cost Stack
          </h3>
          <div className="space-y-2">
            {rows.map((r, i) => (
              <div
                key={i}
                className={`flex items-baseline justify-between rounded-md px-3 py-2 ${
                  r.kind === "total"
                    ? "bg-brand-50 text-brand-900"
                    : r.kind === "subtotal"
                      ? "bg-slate-50 font-medium text-slate-900"
                      : "text-slate-700"
                }`}
              >
                <span className="text-sm">{r.label}</span>
                <span
                  className={`text-sm tabular-nums ${r.kind === "total" ? "text-lg font-bold" : "font-medium"}`}
                >
                  {fmtFull(r.amount)}
                </span>
              </div>
            ))}
          </div>
        </div>

        <div className="rounded-lg border border-slate-200 bg-white p-6 print:break-inside-avoid">
          <h3 className="mb-4 text-sm font-semibold uppercase tracking-wide text-slate-500">
            Total Cost Composition
          </h3>
          <Donut slices={stackSlices} />
        </div>
      </div>

      <div className="grid gap-6 lg:grid-cols-2">
        <div className="rounded-lg border border-slate-200 bg-white p-6 print:break-inside-avoid">
          <h3 className="mb-4 text-sm font-semibold uppercase tracking-wide text-slate-500">
            Direct Cost Composition (estimated)
          </h3>
          <div className="space-y-3">
            <CompositionBar
              label="Materials"
              amount={cs.material_cost}
              total={cs.subtotal}
              color="bg-amber-500"
            />
            <CompositionBar
              label="Labor"
              amount={cs.labor_cost}
              total={cs.subtotal}
              color="bg-emerald-500"
            />
            <CompositionBar
              label="Equipment & misc"
              amount={cs.equipment_cost}
              total={cs.subtotal}
              color="bg-sky-500"
            />
          </div>
        </div>

        <div className="rounded-lg border border-slate-200 bg-white p-6 print:break-inside-avoid">
          <h3 className="mb-4 text-sm font-semibold uppercase tracking-wide text-slate-500">
            BOQ by Category
          </h3>
          <CategoryBars rows={categoryTotals} />
        </div>
      </div>
    </div>
  );
}

function CompositionBar({
  label,
  amount,
  total,
  color,
}: {
  label: string;
  amount: number;
  total: number;
  color: string;
}) {
  const pct = total > 0 ? (amount / total) * 100 : 0;
  return (
    <div>
      <div className="mb-1 flex justify-between text-sm">
        <span className="text-slate-700">{label}</span>
        <span className="font-medium text-slate-900">
          {fmtFull(amount)} <span className="text-xs text-slate-500">({pct.toFixed(0)}%)</span>
        </span>
      </div>
      <div className="h-2 w-full overflow-hidden rounded-full bg-slate-100">
        <div className={`h-full ${color}`} style={{ width: `${pct}%` }} />
      </div>
    </div>
  );
}

function BOQTable({ grouped }: { grouped: Record<string, BOQItem[]> }) {
  return (
    <div className="overflow-hidden rounded-lg border border-slate-200 bg-white">
      <table className="w-full text-sm">
        <thead className="bg-slate-50 text-left text-xs uppercase tracking-wide text-slate-500">
          <tr>
            <th className="px-4 py-3 w-12">#</th>
            <th className="px-4 py-3">Description</th>
            <th className="px-4 py-3 text-right">Qty</th>
            <th className="px-4 py-3">Unit</th>
            <th className="px-4 py-3 text-right">Rate</th>
            <th className="px-4 py-3 text-right">Amount</th>
          </tr>
        </thead>
        <tbody>
          {Object.entries(grouped).map(([cat, items]) => (
            <>
              <tr key={`h-${cat}`} className="bg-slate-100">
                <td
                  colSpan={6}
                  className="px-4 py-2 text-xs font-semibold uppercase tracking-wide text-slate-600"
                >
                  {cat}
                </td>
              </tr>
              {items.map((it) => (
                <tr
                  key={`${cat}-${it.sequence}`}
                  className={`border-t border-slate-100 print:break-inside-avoid ${it.is_custom ? "bg-brand-50/40" : ""}`}
                >
                  <td className="px-4 py-2 text-slate-500">
                    {it.sequence}
                    {it.is_custom && (
                      <span className="ml-1 rounded bg-brand-100 px-1 text-[9px] font-semibold uppercase text-brand-700">
                        custom
                      </span>
                    )}
                  </td>
                  <td className="px-4 py-2">
                    <p className="text-slate-900">{it.description}</p>
                    {it.notes && <p className="mt-0.5 text-xs text-slate-500">{it.notes}</p>}
                  </td>
                  <td className="px-4 py-2 text-right tabular-nums">{fmtNum(it.quantity)}</td>
                  <td className="px-4 py-2 text-slate-500">{it.unit}</td>
                  <td className="px-4 py-2 text-right tabular-nums">{fmtNum(it.rate, 0)}</td>
                  <td className="px-4 py-2 text-right tabular-nums font-medium">
                    {fmtFull(it.amount)}
                  </td>
                </tr>
              ))}
            </>
          ))}
        </tbody>
      </table>
    </div>
  );
}

function MaterialsTable({ report }: { report: Report }) {
  return (
    <div className="overflow-hidden rounded-lg border border-slate-200 bg-white">
      <table className="w-full text-sm">
        <thead className="bg-slate-50 text-left text-xs uppercase tracking-wide text-slate-500">
          <tr>
            <th className="px-4 py-3">Material</th>
            <th className="px-4 py-3 text-right">Quantity</th>
            <th className="px-4 py-3">Unit</th>
            <th className="px-4 py-3 text-right">Rate</th>
            <th className="px-4 py-3 text-right">Estimated Cost</th>
          </tr>
        </thead>
        <tbody>
          {report.materials.map((m, i) => (
            <tr key={i} className="border-t border-slate-100 print:break-inside-avoid">
              <td className="px-4 py-3 font-medium text-slate-900">{m.material}</td>
              <td className="px-4 py-3 text-right tabular-nums">{fmtNum(m.quantity)}</td>
              <td className="px-4 py-3 text-slate-500">{m.unit}</td>
              <td className="px-4 py-3 text-right tabular-nums">₹{fmtNum(m.rate, 0)}</td>
              <td className="px-4 py-3 text-right tabular-nums font-medium">{fmtFull(m.amount)}</td>
            </tr>
          ))}
        </tbody>
      </table>
      <div className="border-t border-slate-200 bg-slate-50 px-4 py-3 text-xs text-slate-600">
        Material quantities are for procurement planning. They are derived from BOQ items and may
        differ slightly from BOQ amount totals (which include labor & mortar).
      </div>
    </div>
  );
}
