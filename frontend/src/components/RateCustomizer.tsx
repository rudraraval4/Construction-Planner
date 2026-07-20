import { useEffect, useMemo, useState } from "react";
import { getOverrides, listRates, type RateEntry, saveOverrides } from "@/api/rates";
import {
  addCustomItem,
  deleteCustomItem,
  listCustomItems,
  updateCustomItem,
  type CustomBOQInput,
} from "@/api/customBoq";
import type { BOQItem } from "@/api/reports";
import { getApiErrorMessage } from "@/lib/errors";

const BUCKET_DEFAULT_UNIT: Record<string, string> = {
  materials: "bag",
  labor: "day",
  composite_per_sqft: "sqft",
  fixed: "nos",
};
const UNITS = ["cum", "sqm", "sqft", "rmt", "nos", "kg", "tonne", "ltr", "bag", "day", "lump sum"];

interface Props {
  projectId: number;
  open: boolean;
  onClose: () => void;
  onSaved: () => void;
}

type BucketKey = "materials" | "labor" | "composite_per_sqft" | "fixed";

const BUCKET_LABELS: Record<BucketKey, string> = {
  materials: "Materials",
  labor: "Labor",
  composite_per_sqft: "Composite (₹/sqft)",
  fixed: "Fixed items",
};

const emptyDraft = (bucket: BucketKey): CustomBOQInput => ({
  category: BUCKET_LABELS[bucket],
  description: "",
  unit: BUCKET_DEFAULT_UNIT[bucket] ?? "nos",
  quantity: 1,
  rate: 0,
  notes: null,
});

export default function RateCustomizer({ projectId, open, onClose, onSaved }: Props) {
  const [rates, setRates] = useState<RateEntry[]>([]);
  const [drafts, setDrafts] = useState<Record<string, string>>({});
  const [loading, setLoading] = useState(true);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [search, setSearch] = useState("");
  const [activeBucket, setActiveBucket] = useState<BucketKey>("materials");
  const [customItems, setCustomItems] = useState<BOQItem[]>([]);
  const [customMutated, setCustomMutated] = useState(false);
  const [addOpen, setAddOpen] = useState(false);
  const [addDraft, setAddDraft] = useState<CustomBOQInput>(emptyDraft("materials"));
  const [addBusy, setAddBusy] = useState(false);
  const [editingId, setEditingId] = useState<number | null>(null);
  const [editDraft, setEditDraft] = useState<CustomBOQInput | null>(null);

  useEffect(() => {
    if (!open) return;
    setLoading(true);
    Promise.all([listRates(projectId), getOverrides(projectId), listCustomItems(projectId)])
      .then(([r, ov, ci]) => {
        setRates(r);
        const initial: Record<string, string> = {};
        Object.entries(ov).forEach(([k, v]) => {
          initial[k] = String(v);
        });
        setDrafts(initial);
        setCustomItems(ci);
      })
      .catch(() => setError("Failed to load rates"))
      .finally(() => setLoading(false));
  }, [open, projectId]);

  const buckets = useMemo(() => {
    const map: Record<string, RateEntry[]> = {};
    for (const r of rates) {
      const q = search.trim().toLowerCase();
      if (q && !r.description.toLowerCase().includes(q) && !r.code.toLowerCase().includes(q))
        continue;
      (map[r.bucket] ||= []).push(r);
    }
    return map;
  }, [rates, search]);

  const customForBucket = useMemo(() => {
    const label = BUCKET_LABELS[activeBucket];
    const q = search.trim().toLowerCase();
    return customItems.filter(
      (it) => it.category === label && (!q || it.description.toLowerCase().includes(q)),
    );
  }, [customItems, activeBucket, search]);

  const overrideCount = Object.values(drafts).filter((v) => v !== "" && Number(v) > 0).length;

  async function refreshCustom() {
    setCustomItems(await listCustomItems(projectId));
  }

  async function handleSave() {
    setSaving(true);
    setError(null);
    try {
      const payload: Record<string, number> = {};
      Object.entries(drafts).forEach(([k, v]) => {
        const n = Number(v);
        if (v !== "" && n > 0) payload[k] = n;
      });
      await saveOverrides(projectId, payload);
      onSaved();
      onClose();
    } catch (err: unknown) {
      setError(getApiErrorMessage(err, "Save failed"));
    } finally {
      setSaving(false);
    }
  }

  function handleClose() {
    if (customMutated) onSaved();
    onClose();
  }

  function clearAllOverrides() {
    setDrafts({});
  }

  async function handleAdd(e: React.FormEvent) {
    e.preventDefault();
    if (!addDraft.description.trim()) return;
    setAddBusy(true);
    setError(null);
    try {
      await addCustomItem(projectId, {
        ...addDraft,
        category: BUCKET_LABELS[activeBucket],
        notes: addDraft.notes || null,
      });
      setCustomMutated(true);
      await refreshCustom();
      setAddDraft(emptyDraft(activeBucket));
    } catch (err: unknown) {
      setError(getApiErrorMessage(err, "Add failed"));
    } finally {
      setAddBusy(false);
    }
  }

  async function handleSaveEdit() {
    if (editingId == null || !editDraft) return;
    setError(null);
    try {
      await updateCustomItem(projectId, editingId, {
        ...editDraft,
        notes: editDraft.notes || null,
      });
      setCustomMutated(true);
      await refreshCustom();
      setEditingId(null);
      setEditDraft(null);
    } catch (err: unknown) {
      setError(getApiErrorMessage(err, "Update failed"));
    }
  }

  async function handleDelete(item: BOQItem) {
    if (!item.id) return;
    if (!confirm(`Delete "${item.description}"?`)) return;
    try {
      await deleteCustomItem(projectId, item.id);
      setCustomMutated(true);
      await refreshCustom();
    } catch (err: unknown) {
      setError(getApiErrorMessage(err, "Delete failed"));
    }
  }

  if (!open) return null;

  const rateRows = buckets[activeBucket] ?? [];

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4 print:hidden"
      onClick={handleClose}
    >
      <div
        className="flex max-h-[90vh] w-full max-w-3xl flex-col rounded-xl bg-white shadow-xl"
        onClick={(e) => e.stopPropagation()}
      >
        <header className="flex items-center justify-between border-b border-slate-200 px-6 py-4">
          <div>
            <h2 className="text-lg font-semibold text-slate-900">Customize</h2>
            <p className="text-xs text-slate-500">
              Override default rates or add your own items under each category.
              Material and Labor rates feed the structural cost build-up; finishes
              &amp; MEP are edited under Composite (₹/sqft) and Fixed items.
            </p>
          </div>
          <button
            onClick={handleClose}
            className="text-2xl leading-none text-slate-400 hover:text-slate-700"
          >
            ×
          </button>
        </header>

        <div className="border-b border-slate-200 px-6 py-3">
          <div className="flex flex-wrap gap-2">
            {(Object.keys(BUCKET_LABELS) as BucketKey[]).map((b) => {
              const customCount = customItems.filter(
                (it) => it.category === BUCKET_LABELS[b],
              ).length;
              const rateCount = buckets[b]?.length ?? 0;
              const total = rateCount + customCount;
              return (
                <button
                  key={b}
                  onClick={() => {
                    setActiveBucket(b);
                    setAddOpen(false);
                    setEditingId(null);
                    setEditDraft(null);
                    setAddDraft(emptyDraft(b));
                  }}
                  className={`rounded-full px-3 py-1 text-xs font-medium transition ${
                    activeBucket === b
                      ? "bg-brand-600 text-white"
                      : "bg-slate-100 text-slate-700 hover:bg-slate-200"
                  }`}
                >
                  {BUCKET_LABELS[b]}
                  {` (${total})`}
                </button>
              );
            })}
          </div>

          <div className="mt-3 flex items-center gap-2">
            <input
              value={search}
              onChange={(e) => setSearch(e.target.value)}
              placeholder="Search rates and custom items…"
              className="flex-1 rounded-md border border-slate-300 px-3 py-2 text-sm focus:border-brand-500 focus:outline-none focus:ring-1 focus:ring-brand-500"
            />
            <button
              onClick={() => {
                setAddOpen((v) => !v);
                setAddDraft(emptyDraft(activeBucket));
              }}
              className={`whitespace-nowrap rounded-md border px-3 py-2 text-sm font-medium transition ${
                addOpen
                  ? "border-brand-600 bg-brand-50 text-brand-700"
                  : "border-slate-300 text-slate-700 hover:bg-slate-50"
              }`}
            >
              {addOpen ? "× Close" : "+ Add Item"}
            </button>
          </div>

          {addOpen && (
            <form
              onSubmit={handleAdd}
              className="mt-3 rounded-lg border border-brand-200 bg-brand-50/40 p-3"
            >
              <p className="mb-2 text-xs font-semibold text-brand-900">
                Add custom item under {BUCKET_LABELS[activeBucket]}
              </p>
              <div className="mb-1 hidden grid-cols-12 gap-2 px-1 text-[10px] font-medium uppercase tracking-wide text-slate-500 sm:grid">
                <span className="col-span-5">Description</span>
                <span className="col-span-2">Unit</span>
                <span className="col-span-2 text-right">Quantity</span>
                <span className="col-span-2 text-right">Rate (₹ per unit)</span>
                <span className="col-span-1" />
              </div>
              <div className="grid grid-cols-12 gap-2">
                <label className="col-span-12 sm:col-span-5">
                  <span className="mb-0.5 block text-[10px] font-medium uppercase tracking-wide text-slate-500 sm:hidden">
                    Description
                  </span>
                  <input
                    required
                    value={addDraft.description}
                    onChange={(e) => setAddDraft({ ...addDraft, description: e.target.value })}
                    placeholder="Description (e.g., Imported Italian marble)"
                    className="w-full rounded-md border border-slate-300 px-2 py-1.5 text-sm"
                  />
                </label>
                <label className="col-span-3 sm:col-span-2">
                  <span className="mb-0.5 block text-[10px] font-medium uppercase tracking-wide text-slate-500 sm:hidden">
                    Unit
                  </span>
                  <select
                    value={addDraft.unit}
                    onChange={(e) => setAddDraft({ ...addDraft, unit: e.target.value })}
                    className="w-full rounded-md border border-slate-300 px-2 py-1.5 text-sm"
                  >
                    {UNITS.map((u) => (
                      <option key={u}>{u}</option>
                    ))}
                  </select>
                </label>
                <label className="col-span-3 sm:col-span-2">
                  <span className="mb-0.5 block text-[10px] font-medium uppercase tracking-wide text-slate-500 sm:hidden">
                    Quantity
                  </span>
                  <input
                    required
                    type="number"
                    step="any"
                    min="0"
                    value={addDraft.quantity}
                    onChange={(e) => setAddDraft({ ...addDraft, quantity: Number(e.target.value) })}
                    placeholder="Qty"
                    className="w-full rounded-md border border-slate-300 px-2 py-1.5 text-right text-sm tabular-nums"
                  />
                </label>
                <label className="col-span-3 sm:col-span-2">
                  <span className="mb-0.5 block text-[10px] font-medium uppercase tracking-wide text-slate-500 sm:hidden">
                    Rate (₹ per unit)
                  </span>
                  <input
                    required
                    type="number"
                    step="any"
                    min="0"
                    value={addDraft.rate}
                    onChange={(e) => setAddDraft({ ...addDraft, rate: Number(e.target.value) })}
                    placeholder="Rate ₹"
                    className="w-full rounded-md border border-slate-300 px-2 py-1.5 text-right text-sm tabular-nums"
                  />
                </label>
                <button
                  type="submit"
                  disabled={addBusy || !addDraft.description.trim()}
                  className="col-span-3 self-end rounded-md bg-brand-600 px-2 py-1.5 text-sm font-medium text-white hover:bg-brand-700 disabled:opacity-50 sm:col-span-1"
                >
                  {addBusy ? "…" : "Add"}
                </button>
              </div>
              <p className="mt-2 text-xs text-slate-500">
                Amount ({addDraft.quantity || 0} {addDraft.unit} × ₹{addDraft.rate || 0}): ₹
                {((addDraft.quantity || 0) * (addDraft.rate || 0)).toLocaleString("en-IN", {
                  maximumFractionDigits: 0,
                })}
              </p>
            </form>
          )}
        </div>

        {error && (
          <div className="mx-6 mt-3 rounded-md bg-red-50 px-3 py-2 text-sm text-red-700">
            {error}
          </div>
        )}

        <div className="flex-1 overflow-y-auto px-6 py-4">
          {loading ? (
            <p className="text-sm text-slate-500">Loading…</p>
          ) : (
            <div className="space-y-6">
              {customForBucket.length > 0 && (
                <section>
                  <h3 className="mb-2 text-xs font-semibold uppercase tracking-wide text-brand-700">
                    Your custom items ({customForBucket.length})
                  </h3>
                  <div className="overflow-hidden rounded-md border border-brand-200">
                    <table className="w-full text-sm">
                      <tbody>
                        {customForBucket.map((it) =>
                          editingId === it.id && editDraft ? (
                            <tr key={it.id} className="bg-brand-50/40">
                              <td colSpan={3} className="px-3 py-3">
                                <div className="grid grid-cols-12 gap-2">
                                  <input
                                    value={editDraft.description}
                                    onChange={(e) =>
                                      setEditDraft({ ...editDraft, description: e.target.value })
                                    }
                                    className="col-span-12 rounded-md border border-slate-300 px-2 py-1 text-sm sm:col-span-5"
                                  />
                                  <select
                                    value={editDraft.unit}
                                    onChange={(e) =>
                                      setEditDraft({ ...editDraft, unit: e.target.value })
                                    }
                                    className="col-span-3 rounded-md border border-slate-300 px-2 py-1 text-sm sm:col-span-2"
                                  >
                                    {UNITS.map((u) => (
                                      <option key={u}>{u}</option>
                                    ))}
                                  </select>
                                  <input
                                    type="number"
                                    step="any"
                                    min="0"
                                    value={editDraft.quantity}
                                    onChange={(e) =>
                                      setEditDraft({
                                        ...editDraft,
                                        quantity: Number(e.target.value),
                                      })
                                    }
                                    className="col-span-3 rounded-md border border-slate-300 px-2 py-1 text-right text-sm tabular-nums sm:col-span-2"
                                  />
                                  <input
                                    type="number"
                                    step="any"
                                    min="0"
                                    value={editDraft.rate}
                                    onChange={(e) =>
                                      setEditDraft({ ...editDraft, rate: Number(e.target.value) })
                                    }
                                    className="col-span-3 rounded-md border border-slate-300 px-2 py-1 text-right text-sm tabular-nums sm:col-span-2"
                                  />
                                  <div className="col-span-3 flex gap-1 sm:col-span-1">
                                    <button
                                      type="button"
                                      onClick={handleSaveEdit}
                                      className="flex-1 rounded-md bg-brand-600 px-2 py-1 text-xs font-medium text-white hover:bg-brand-700"
                                    >
                                      Save
                                    </button>
                                    <button
                                      type="button"
                                      onClick={() => {
                                        setEditingId(null);
                                        setEditDraft(null);
                                      }}
                                      className="flex-1 rounded-md border border-slate-300 px-2 py-1 text-xs text-slate-700 hover:bg-slate-50"
                                    >
                                      ✕
                                    </button>
                                  </div>
                                </div>
                              </td>
                            </tr>
                          ) : (
                            <tr key={it.id} className="border-t border-brand-100 first:border-t-0">
                              <td className="px-3 py-2">
                                <p className="text-slate-900">
                                  {it.description}
                                  <span className="ml-2 rounded-full bg-brand-100 px-1.5 py-0.5 text-[10px] font-medium text-brand-700">
                                    custom
                                  </span>
                                </p>
                                <p className="text-xs text-slate-500">
                                  {it.quantity.toLocaleString("en-IN")} {it.unit} × ₹
                                  {it.rate.toLocaleString("en-IN")}
                                </p>
                              </td>
                              <td className="px-3 py-2 text-right tabular-nums font-medium text-slate-900">
                                ₹{it.amount.toLocaleString("en-IN", { maximumFractionDigits: 0 })}
                              </td>
                              <td className="px-3 py-2 text-right w-28">
                                <div className="flex justify-end gap-2 text-xs">
                                  <button
                                    onClick={() => {
                                      setEditingId(it.id!);
                                      setEditDraft({
                                        category: it.category,
                                        description: it.description,
                                        unit: it.unit,
                                        quantity: it.quantity,
                                        rate: it.rate,
                                        notes: it.notes ?? "",
                                      });
                                    }}
                                    className="text-brand-700 hover:underline"
                                  >
                                    Edit
                                  </button>
                                  <button
                                    onClick={() => handleDelete(it)}
                                    className="text-red-600 hover:underline"
                                  >
                                    Delete
                                  </button>
                                </div>
                              </td>
                            </tr>
                          ),
                        )}
                      </tbody>
                    </table>
                  </div>
                </section>
              )}

              <section>
                {customForBucket.length > 0 && (
                  <h3 className="mb-2 text-xs font-semibold uppercase tracking-wide text-slate-500">
                    Default rates ({rateRows.length})
                  </h3>
                )}
                {rateRows.length === 0 ? (
                  <p className="text-sm text-slate-500">No matching rates.</p>
                ) : (
                  <table className="w-full text-sm">
                    <thead className="text-xs uppercase tracking-wide text-slate-500">
                      <tr>
                        <th className="pb-2 text-left">Item</th>
                        <th className="pb-2 text-right">Default</th>
                        <th className="pb-2 text-right w-44">Your Rate</th>
                      </tr>
                    </thead>
                    <tbody>
                      {rateRows.map((r) => {
                        const draft = drafts[r.code] ?? "";
                        const isOverridden = draft !== "" && Number(draft) > 0;
                        return (
                          <tr key={r.code} className="border-t border-slate-100">
                            <td className="py-2 pr-3">
                              <p className="text-slate-900">{r.description}</p>
                              <p className="text-xs text-slate-500">
                                {r.code} {r.source === "city" && "· city rate"}
                              </p>
                            </td>
                            <td className="py-2 text-right tabular-nums text-slate-600">
                              ₹{r.default_rate.toLocaleString("en-IN")}
                              <span className="ml-1 text-xs text-slate-400">/{r.unit}</span>
                            </td>
                            <td className="py-2 pl-3">
                              <div className="flex items-center gap-2">
                                <div className="relative flex-1">
                                  <span className="absolute left-2 top-1/2 -translate-y-1/2 text-xs text-slate-400">
                                    ₹
                                  </span>
                                  <input
                                    type="number"
                                    min={0}
                                    value={draft}
                                    onChange={(e) =>
                                      setDrafts({ ...drafts, [r.code]: e.target.value })
                                    }
                                    placeholder="—"
                                    title={`Enter your rate in ₹ per ${r.unit}`}
                                    className={`w-full rounded-md border py-1.5 pl-6 pr-12 text-right text-sm tabular-nums ${
                                      isOverridden
                                        ? "border-brand-500 bg-brand-50 text-brand-900"
                                        : "border-slate-300"
                                    }`}
                                  />
                                  <span className="absolute right-2 top-1/2 -translate-y-1/2 text-xs text-slate-400">
                                    /{r.unit}
                                  </span>
                                </div>
                                {isOverridden && (
                                  <button
                                    onClick={() => {
                                      const next = { ...drafts };
                                      delete next[r.code];
                                      setDrafts(next);
                                    }}
                                    className="text-xs text-slate-400 hover:text-red-600"
                                    title="Clear override"
                                  >
                                    ×
                                  </button>
                                )}
                              </div>
                            </td>
                          </tr>
                        );
                      })}
                    </tbody>
                  </table>
                )}
              </section>
            </div>
          )}
        </div>

        <footer className="flex items-center justify-between border-t border-slate-200 px-6 py-4">
          <div className="text-sm text-slate-600">
            <strong className="text-slate-900">{overrideCount}</strong> rate override
            {overrideCount === 1 ? "" : "s"} set
            {customItems.length > 0 && (
              <>
                {" · "}
                <strong className="text-slate-900">{customItems.length}</strong> custom item
                {customItems.length === 1 ? "" : "s"}
              </>
            )}
          </div>
          <div className="flex gap-2">
            <button
              onClick={clearAllOverrides}
              className="rounded-md border border-slate-300 px-3 py-1.5 text-sm text-slate-700 hover:bg-slate-50"
            >
              Clear all
            </button>
            <button
              onClick={handleClose}
              className="rounded-md border border-slate-300 px-3 py-1.5 text-sm text-slate-700 hover:bg-slate-50"
            >
              Cancel
            </button>
            <button
              onClick={handleSave}
              disabled={saving}
              className="rounded-md bg-brand-600 px-4 py-1.5 text-sm font-medium text-white hover:bg-brand-700 disabled:opacity-50"
            >
              {saving ? "Saving…" : "Save & Recalculate"}
            </button>
          </div>
        </footer>
      </div>
    </div>
  );
}
