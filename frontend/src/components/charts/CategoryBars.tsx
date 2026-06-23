interface Row {
  label: string;
  value: number;
}

const PALETTE = [
  "#d97706",
  "#059669",
  "#0284c7",
  "#7c3aed",
  "#db2777",
  "#65a30d",
  "#0891b2",
  "#c2410c",
  "#9333ea",
  "#4d7c0f",
];

export function CategoryBars({ rows }: { rows: Row[] }) {
  const max = Math.max(...rows.map((r) => r.value), 1);
  const fmt = (n: number) =>
    n >= 100_000
      ? `₹${(n / 100_000).toFixed(2)} L`
      : `₹${n.toLocaleString("en-IN", { maximumFractionDigits: 0 })}`;

  return (
    <ul className="space-y-2">
      {rows.map((r, i) => {
        const pct = (r.value / max) * 100;
        return (
          <li key={r.label}>
            <div className="mb-1 flex items-center justify-between text-sm">
              <span className="text-slate-700">{r.label}</span>
              <span className="font-medium tabular-nums text-slate-900">{fmt(r.value)}</span>
            </div>
            <div className="h-2.5 w-full overflow-hidden rounded-full bg-slate-100">
              <div
                className="h-full rounded-full"
                style={{ width: `${pct}%`, background: PALETTE[i % PALETTE.length] }}
              />
            </div>
          </li>
        );
      })}
    </ul>
  );
}
