import { useEffect, useState } from "react";
import { useNavigate } from "react-router-dom";
import { listRates, updateRate, type Rate } from "@/api/admin";
import { useAuthStore } from "@/stores/authStore";
import { getApiErrorMessage } from "@/lib/errors";

export default function AdminRates() {
  const { user } = useAuthStore();
  const navigate = useNavigate();
  const [rates, setRates] = useState<Rate[]>([]);
  const [scope, setScope] = useState<string>("");
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);
  const [edits, setEdits] = useState<Record<number, string>>({});
  const [savingId, setSavingId] = useState<number | null>(null);

  async function load() {
    setLoading(true);
    setError(null);
    try {
      setRates(await listRates(scope ? { scope } : undefined));
    } catch (err: unknown) {
      setError(getApiErrorMessage(err, "Failed to load rates"));
    } finally {
      setLoading(false);
    }
  }

  useEffect(() => {
    load();
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [scope]);

  async function save(rate: Rate) {
    const raw = edits[rate.id];
    const value = Number(raw);
    if (raw === undefined || Number.isNaN(value) || value < 0) return;
    setSavingId(rate.id);
    setError(null);
    try {
      const updated = await updateRate(rate.id, { value });
      setRates((rs) => rs.map((r) => (r.id === rate.id ? updated : r)));
      setEdits((e) => {
        const next = { ...e };
        delete next[rate.id];
        return next;
      });
    } catch (err: unknown) {
      setError(getApiErrorMessage(err, "Failed to save"));
    } finally {
      setSavingId(null);
    }
  }

  if (!user?.is_admin) {
    return (
      <div className="flex h-screen flex-col items-center justify-center gap-3 text-slate-600">
        <p>Admin access required.</p>
        <button onClick={() => navigate("/")} className="text-sm text-brand-600 hover:underline">
          ← Back to projects
        </button>
      </div>
    );
  }

  return (
    <div className="min-h-screen bg-slate-50">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-5xl items-center justify-between px-6 py-4">
          <h1 className="text-lg font-semibold text-slate-900">Rate Management</h1>
          <button
            onClick={() => navigate("/")}
            className="text-sm text-slate-600 hover:text-slate-900"
          >
            ← Back to projects
          </button>
        </div>
      </header>

      <main className="mx-auto max-w-5xl px-6 py-8">
        <div className="mb-4 flex items-center gap-3">
          <label className="text-sm text-slate-600">Scope</label>
          <select
            value={scope}
            onChange={(e) => setScope(e.target.value)}
            className="rounded-md border border-slate-300 px-3 py-1.5 text-sm"
          >
            <option value="">All</option>
            <option value="pan">Pan-India</option>
            <option value="city">City</option>
          </select>
          <span className="text-sm text-slate-400">{rates.length} rates</span>
        </div>

        {error && (
          <div className="mb-4 rounded-md bg-red-50 px-3 py-2 text-sm text-red-700">{error}</div>
        )}

        {loading ? (
          <p className="text-slate-500">Loading…</p>
        ) : (
          <div className="overflow-hidden rounded-lg border border-slate-200 bg-white">
            <table className="w-full text-sm">
              <thead className="bg-slate-50 text-left text-xs uppercase text-slate-500">
                <tr>
                  <th className="px-4 py-2">Scope</th>
                  <th className="px-4 py-2">Code</th>
                  <th className="px-4 py-2">Bucket</th>
                  <th className="px-4 py-2">Unit</th>
                  <th className="px-4 py-2">Value (₹)</th>
                  <th className="px-4 py-2"></th>
                </tr>
              </thead>
              <tbody className="divide-y divide-slate-100">
                {rates.map((r) => {
                  const dirty = edits[r.id] !== undefined && Number(edits[r.id]) !== r.value;
                  return (
                    <tr key={r.id}>
                      <td className="px-4 py-2 text-slate-600">
                        {r.scope === "pan" ? "Pan-India" : r.scope_key}
                      </td>
                      <td className="px-4 py-2 font-mono text-xs text-slate-800">{r.code}</td>
                      <td className="px-4 py-2 text-slate-500">{r.bucket}</td>
                      <td className="px-4 py-2 text-slate-500">{r.unit ?? "—"}</td>
                      <td className="px-4 py-2">
                        <input
                          type="number"
                          value={edits[r.id] ?? String(r.value)}
                          onChange={(e) => setEdits((s) => ({ ...s, [r.id]: e.target.value }))}
                          className="w-28 rounded-md border border-slate-300 px-2 py-1 text-sm"
                        />
                      </td>
                      <td className="px-4 py-2">
                        <button
                          onClick={() => save(r)}
                          disabled={!dirty || savingId === r.id}
                          className="rounded-md bg-brand-600 px-3 py-1 text-xs font-medium text-white hover:bg-brand-700 disabled:opacity-40"
                        >
                          {savingId === r.id ? "Saving…" : "Save"}
                        </button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        )}
      </main>
    </div>
  );
}
