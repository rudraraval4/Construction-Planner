interface DonutSlice {
  label: string;
  value: number;
  color: string;
}

export function Donut({ slices, size = 180 }: { slices: DonutSlice[]; size?: number }) {
  const total = slices.reduce((s, x) => s + x.value, 0) || 1;
  const radius = size / 2;
  const inner = radius * 0.6;
  let acc = 0;

  const arcs = slices.map((s, i) => {
    const startAngle = (acc / total) * 2 * Math.PI;
    acc += s.value;
    const endAngle = (acc / total) * 2 * Math.PI;
    return { ...s, startAngle, endAngle, key: i };
  });

  function arcPath(start: number, end: number, rOuter: number, rInner: number) {
    const x0 = radius + rOuter * Math.sin(start);
    const y0 = radius - rOuter * Math.cos(start);
    const x1 = radius + rOuter * Math.sin(end);
    const y1 = radius - rOuter * Math.cos(end);
    const x2 = radius + rInner * Math.sin(end);
    const y2 = radius - rInner * Math.cos(end);
    const x3 = radius + rInner * Math.sin(start);
    const y3 = radius - rInner * Math.cos(start);
    const largeArc = end - start > Math.PI ? 1 : 0;
    return `M${x0} ${y0} A${rOuter} ${rOuter} 0 ${largeArc} 1 ${x1} ${y1} L${x2} ${y2} A${rInner} ${rInner} 0 ${largeArc} 0 ${x3} ${y3} Z`;
  }

  return (
    <div className="flex items-center gap-6">
      <svg width={size} height={size} viewBox={`0 0 ${size} ${size}`}>
        {arcs.map((a) => (
          <path key={a.key} d={arcPath(a.startAngle, a.endAngle, radius, inner)} fill={a.color} />
        ))}
      </svg>
      <ul className="space-y-1.5 text-sm">
        {slices.map((s) => {
          const pct = ((s.value / total) * 100).toFixed(1);
          return (
            <li key={s.label} className="flex items-center gap-2">
              <span className="h-3 w-3 rounded-sm" style={{ background: s.color }} />
              <span className="font-medium text-slate-900">{s.label}</span>
              <span className="text-slate-500">{pct}%</span>
            </li>
          );
        })}
      </ul>
    </div>
  );
}
