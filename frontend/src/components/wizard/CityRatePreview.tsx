import { useEffect, useState } from "react";
import { previewCityRates, type CityPreview } from "@/api/rates";

/** Shows which local rates a city carries (vs pan-India) as the user types it,
 *  so the pricing basis is transparent before the estimate is generated. */
export default function CityRatePreview({ city }: { city: string | null }) {
  const [preview, setPreview] = useState<CityPreview | null>(null);
  const [loading, setLoading] = useState(false);

  useEffect(() => {
    const q = (city ?? "").trim();
    if (!q) {
      setPreview(null);
      return;
    }
    let ignore = false;
    setLoading(true);
    const t = setTimeout(() => {
      previewCityRates(q)
        .then((p) => {
          if (!ignore) setPreview(p);
        })
        .catch(() => {
          if (!ignore) setPreview(null);
        })
        .finally(() => {
          if (!ignore) setLoading(false);
        });
    }, 400);
    return () => {
      ignore = true;
      clearTimeout(t);
    };
  }, [city]);

  if (!city?.trim() || (loading && !preview)) return null;
  if (!preview) return null;

  if (!preview.covered) {
    return (
      <div className="rounded-md border border-amber-200 bg-amber-50 px-3 py-2 text-xs text-amber-800">
        No local rates for “{preview.input_city}” — <strong>pan-India defaults</strong> will be
        used. Local rates available for: {preview.covered_cities.join(", ")}.
      </div>
    );
  }

  return (
    <div className="rounded-md border border-emerald-200 bg-emerald-50/60 px-3 py-2.5">
      <p className="mb-1.5 text-xs font-medium text-emerald-800">
        ✓ Using local <strong>{preview.matched_city}</strong> rates for {preview.rates.length} item
        {preview.rates.length === 1 ? "" : "s"} (others fall back to pan-India):
      </p>
      <div className="max-h-40 overflow-y-auto">
        <table className="w-full text-xs">
          <tbody>
            {preview.rates.map((r) => (
              <tr key={r.code} className="border-t border-emerald-100 first:border-t-0">
                <td className="py-1 pr-2 text-slate-700">{r.description}</td>
                <td className="py-1 text-right tabular-nums font-medium text-slate-900 whitespace-nowrap">
                  ₹{r.city_rate.toLocaleString("en-IN")}
                  <span className="font-normal text-slate-400">/{r.unit}</span>
                </td>
                <td className="py-1 pl-2 text-right tabular-nums text-slate-400 whitespace-nowrap">
                  {r.city_rate !== r.default_rate && (
                    <>pan ₹{r.default_rate.toLocaleString("en-IN")}</>
                  )}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </div>
  );
}
