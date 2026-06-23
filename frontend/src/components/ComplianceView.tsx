import { useMemo, useState } from "react";
import { toggleCompliance, type Compliance, type ComplianceItem } from "@/api/planning";

const PHASE_ORDER = ["Pre-construction", "During construction", "Post-construction"];
const PRIORITY_BADGE: Record<string, string> = {
  high: "bg-red-100 text-red-800",
  medium: "bg-amber-100 text-amber-800",
  low: "bg-slate-100 text-slate-700",
};

export default function ComplianceView({
  compliance,
  projectId,
  onChange,
}: {
  compliance: Compliance;
  projectId: number;
  onChange: (updated: Compliance) => void;
}) {
  const [items, setItems] = useState<ComplianceItem[]>(compliance.items);
  const [updatingId, setUpdatingId] = useState<number | null>(null);
  const checkedCount = items.filter((i) => i.checked).length;
  const pct = items.length > 0 ? Math.round((checkedCount / items.length) * 100) : 0;

  const grouped = useMemo(() => {
    const m: Record<string, ComplianceItem[]> = {};
    for (const it of items) (m[it.phase] ||= []).push(it);
    return m;
  }, [items]);

  async function handleToggle(item: ComplianceItem) {
    setUpdatingId(item.id);
    try {
      const updated = await toggleCompliance(projectId, item.id, !item.checked);
      const next = items.map((i) => (i.id === item.id ? updated : i));
      setItems(next);
      onChange({
        ...compliance,
        items: next,
        checked_items: next.filter((i) => i.checked).length,
      });
    } finally {
      setUpdatingId(null);
    }
  }

  return (
    <div className="space-y-6">
      <div className="rounded-lg border border-slate-200 bg-white p-5 print:break-inside-avoid">
        <div className="flex items-baseline justify-between">
          <div>
            <h3 className="text-sm font-semibold uppercase tracking-wide text-slate-500">
              Approval Progress
            </h3>
            <p className="mt-1 text-2xl font-semibold text-slate-900">
              {checkedCount} of {items.length} complete
            </p>
          </div>
          <p className="text-3xl font-bold tabular-nums text-brand-600">{pct}%</p>
        </div>
        <div className="mt-3 h-3 w-full overflow-hidden rounded-full bg-slate-100">
          <div className="h-full bg-brand-600 transition-all" style={{ width: `${pct}%` }} />
        </div>
      </div>

      {PHASE_ORDER.map((phase) => {
        const group = grouped[phase];
        if (!group?.length) return null;
        return (
          <section
            key={phase}
            className="rounded-lg border border-slate-200 bg-white print:break-inside-avoid"
          >
            <header className="border-b border-slate-100 px-5 py-3">
              <h3 className="text-sm font-semibold uppercase tracking-wide text-slate-700">
                {phase}{" "}
                <span className="text-xs font-normal text-slate-400">
                  ({group.filter((g) => g.checked).length}/{group.length} done)
                </span>
              </h3>
            </header>
            <ul>
              {group.map((item) => (
                <li
                  key={item.id}
                  className="flex gap-4 border-b border-slate-50 px-5 py-4 last:border-0"
                >
                  <button
                    onClick={() => handleToggle(item)}
                    disabled={updatingId === item.id}
                    className={`mt-1 h-5 w-5 shrink-0 rounded border-2 transition ${
                      item.checked
                        ? "border-emerald-600 bg-emerald-600"
                        : "border-slate-300 bg-white hover:border-brand-500"
                    } print:hidden`}
                  >
                    {item.checked && (
                      <svg viewBox="0 0 20 20" fill="white">
                        <path d="M7.5 13.5L4 10l-1.5 1.5L7.5 16.5l10-10L16 5z" />
                      </svg>
                    )}
                  </button>
                  {/* print-only checkbox */}
                  <span className="hidden print:mt-0.5 print:inline-block print:h-4 print:w-4 print:border print:border-slate-400">
                    {item.checked ? "✓" : ""}
                  </span>

                  <div className="flex-1">
                    <div className="flex flex-wrap items-baseline gap-2">
                      <h4
                        className={`font-medium ${item.checked ? "text-slate-400 line-through" : "text-slate-900"}`}
                      >
                        {item.title}
                      </h4>
                      <span
                        className={`rounded-full px-2 py-0.5 text-[10px] font-semibold uppercase ${PRIORITY_BADGE[item.priority] ?? "bg-slate-100 text-slate-700"}`}
                      >
                        {item.priority}
                      </span>
                    </div>
                    <p className="mt-1 text-sm text-slate-600">{item.description}</p>
                    <p className="mt-1 text-xs text-slate-500">
                      <strong>Authority:</strong> {item.authority}
                    </p>
                  </div>
                </li>
              ))}
            </ul>
          </section>
        );
      })}
    </div>
  );
}
