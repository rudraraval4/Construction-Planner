import type { Schedule, ScheduleActivity } from "@/api/planning";

const PHASE_COLORS: Record<string, string> = {
  "Pre-construction": "#94a3b8",
  Substructure: "#b45309",
  Superstructure: "#d97706",
  Walls: "#ea580c",
  "MEP first fix": "#0891b2",
  Finishing: "#059669",
  "MEP second fix": "#0284c7",
  Handover: "#7c3aed",
};

const ROW_H = 28;

export default function ScheduleView({ schedule }: { schedule: Schedule }) {
  const total = schedule.total_days;
  const today0 = new Date();
  const dayDate = (d: number) => {
    const dt = new Date(today0);
    dt.setDate(dt.getDate() + d);
    return dt.toLocaleDateString("en-IN", { day: "2-digit", month: "short" });
  };

  // Pick a tick interval so we render ~8–12 labels regardless of project length
  const tickStep = (() => {
    const targets = [7, 14, 21, 30, 60, 90, 120, 180];
    for (const t of targets) if (total / t <= 12) return t;
    return Math.ceil(total / 10);
  })();
  const ticks: number[] = [];
  for (let d = 0; d <= total; d += tickStep) ticks.push(d);
  if (ticks[ticks.length - 1] !== total) ticks.push(total);

  return (
    <div className="space-y-6">
      <div className="grid gap-4 sm:grid-cols-3 print:break-inside-avoid">
        <Card
          label="Total Duration"
          value={`${schedule.total_days} days`}
          sub={`~${schedule.total_months} months`}
        />
        <Card
          label="Activities"
          value={String(schedule.activity_count)}
          sub={`across ${schedule.phases.length} phases`}
        />
        <Card label="Earliest Start" value={dayDate(0)} sub={`Finish: ${dayDate(total)}`} />
      </div>

      <div className="rounded-lg border border-slate-200 bg-white p-6 print:break-inside-avoid">
        <div className="mb-3 flex flex-wrap gap-x-4 gap-y-2 text-xs">
          {schedule.phases.map((p) => (
            <span key={p} className="flex items-center gap-1.5">
              <span
                className="h-3 w-3 rounded-sm"
                style={{ background: PHASE_COLORS[p] ?? "#64748b" }}
              />
              <span className="text-slate-700">{p}</span>
            </span>
          ))}
        </div>

        <div className="overflow-x-auto">
          <div className="min-w-[900px]" style={{ position: "relative" }}>
            <div className="mb-1 flex pb-5 text-xs text-slate-500">
              <div className="w-72 shrink-0 pr-2">Activity</div>
              <div className="relative h-5 flex-1 border-b border-slate-200">
                {ticks.map((d, i) => {
                  const isLast = i === ticks.length - 1;
                  const isFirst = i === 0;
                  return (
                    <div
                      key={d}
                      className="absolute top-0 h-full"
                      style={{
                        left: `${(d / total) * 100}%`,
                        transform: isLast
                          ? "translateX(-100%)"
                          : isFirst
                            ? "none"
                            : "translateX(-50%)",
                      }}
                    >
                      <span className="block h-2 w-px bg-slate-300" />
                      <span className="mt-0.5 block whitespace-nowrap text-[10px] tabular-nums text-slate-500">
                        D{d}
                      </span>
                      <span className="block whitespace-nowrap text-[9px] text-slate-400">
                        {dayDate(d)}
                      </span>
                    </div>
                  );
                })}
              </div>
            </div>

            <div>
              {schedule.activities.map((a) => (
                <ActivityRow key={a.id} a={a} total={total} ticks={ticks} dayDate={dayDate} />
              ))}
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

function ActivityRow({
  a,
  total,
  ticks,
  dayDate,
}: {
  a: ScheduleActivity;
  total: number;
  ticks: number[];
  dayDate: (d: number) => string;
}) {
  const left = (a.start_day / total) * 100;
  const width = Math.max((a.duration_days / total) * 100, 0.5);
  const color = PHASE_COLORS[a.phase] ?? "#64748b";
  return (
    <div
      className="flex items-center border-b border-slate-50 last:border-0"
      style={{ height: ROW_H }}
    >
      <div className="w-72 shrink-0 truncate pr-3 text-sm text-slate-800" title={a.name}>
        <span className="text-xs text-slate-400">{a.sequence + 1}.</span> {a.name}
      </div>
      <div className="relative h-full flex-1">
        {ticks.map((d) => (
          <span
            key={`tick-${d}`}
            className="pointer-events-none absolute top-0 bottom-0 w-px bg-slate-100"
            style={{ left: `${(d / total) * 100}%` }}
          />
        ))}
        <div
          className="absolute top-1/2 h-4 -translate-y-1/2 rounded-sm shadow-sm transition-opacity hover:opacity-80"
          title={`${a.name}\n${dayDate(a.start_day)} → ${dayDate(a.end_day)}\n${a.duration_days} days${a.parallel_hint ? "\n" + a.parallel_hint : ""}`}
          style={{ left: `${left}%`, width: `${width}%`, background: color }}
        >
          <span
            className="absolute left-full ml-2 whitespace-nowrap text-[10px] leading-4 text-slate-500"
            style={{ display: width < 6 ? "inline" : "none" }}
          >
            {a.duration_days}d
          </span>
        </div>
      </div>
    </div>
  );
}

function Card({ label, value, sub }: { label: string; value: string; sub?: string }) {
  return (
    <div className="rounded-lg border border-slate-200 bg-white p-4">
      <p className="text-xs font-medium uppercase tracking-wide text-slate-500">{label}</p>
      <p className="mt-1 text-xl font-semibold text-slate-900">{value}</p>
      {sub && <p className="mt-0.5 text-xs text-slate-500">{sub}</p>}
    </div>
  );
}
