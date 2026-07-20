import type { BasicsData } from "./BasicsStep";
import type { FinishesData } from "./FinishesStep";
import type { MEPData } from "./MEPStep";
import type { StructureData } from "./StructureStep";

interface Props {
  basics: BasicsData;
  structure: StructureData;
  finishes: FinishesData;
  mep: MEPData;
}

function Row({ label, value }: { label: string; value: React.ReactNode }) {
  return (
    <div className="flex justify-between border-b border-slate-100 py-1.5 text-sm last:border-0">
      <span className="text-slate-500">{label}</span>
      <span className="font-medium text-slate-900">{value ?? "—"}</span>
    </div>
  );
}

function fmt(v: string | number | null | undefined, suffix = "") {
  if (v == null || v === "") return "—";
  return suffix ? `${v} ${suffix}` : String(v);
}

export default function ReviewStep({ basics, structure, finishes, mep }: Props) {
  return (
    <div className="space-y-6">
      <section>
        <h3 className="mb-2 text-sm font-semibold uppercase tracking-wide text-slate-500">
          Basics
        </h3>
        <div className="rounded-md border border-slate-200 bg-white px-4">
          <Row label="Project Name" value={basics.name} />
          <Row label="Client" value={fmt(basics.client_name)} />
          <Row label="Project Type" value={fmt(basics.project_type)} />
          <Row
            label="Location"
            value={[basics.city, basics.state, basics.pincode].filter(Boolean).join(", ") || "—"}
          />
          <Row
            label="Plot"
            value={
              basics.plot_length_ft && basics.plot_width_ft
                ? `${basics.plot_length_ft} × ${basics.plot_width_ft} ft (${basics.plot_area_sqft} sqft)`
                : "—"
            }
          />
          <Row label="Floors" value={fmt(basics.floors)} />
          <Row label="Total BUA" value={fmt(basics.total_bua_sqft, "sqft")} />
        </div>
      </section>

      <section>
        <h3 className="mb-2 text-sm font-semibold uppercase tracking-wide text-slate-500">
          Structure
        </h3>
        <div className="rounded-md border border-slate-200 bg-white px-4">
          <Row label="Type" value={fmt(structure.structure_type)} />
          <Row label="Concrete" value={fmt(structure.concrete_grade)} />
          <Row label="Steel" value={fmt(structure.steel_grade)} />
          <Row label="Wall" value={fmt(structure.wall_material)} />
          <Row
            label="Ext / Int wall"
            value={`${fmt(structure.wall_thickness_external_mm, "mm")} / ${fmt(structure.wall_thickness_internal_mm, "mm")}`}
          />
          <Row label="Slab" value={fmt(structure.slab_thickness_mm, "mm")} />
          <Row label="Floor height" value={fmt(structure.floor_height_mm, "mm")} />
        </div>
      </section>

      <section>
        <h3 className="mb-2 text-sm font-semibold uppercase tracking-wide text-slate-500">
          Finishes
        </h3>
        <div className="rounded-md border border-slate-200 bg-white px-4">
          <Row label="Quality tier" value={fmt(finishes.quality_tier)} />
          {finishes.quality_tier === "custom" ? (
            <Row
              label="Finishing allowance"
              value={
                finishes.custom_finishing_rate_per_sqft != null
                  ? `₹${finishes.custom_finishing_rate_per_sqft.toLocaleString("en-IN")} / sqft`
                  : "—"
              }
            />
          ) : (
            <>
              <Row label="Flooring" value={fmt(finishes.flooring_type)} />
              <Row label="Doors/Windows" value={fmt(finishes.door_window_type)} />
              <Row label="Paint" value={fmt(finishes.paint_type)} />
            </>
          )}
        </div>
      </section>

      <section>
        <h3 className="mb-2 text-sm font-semibold uppercase tracking-wide text-slate-500">MEP</h3>
        <div className="rounded-md border border-slate-200 bg-white px-4">
          <Row
            label="Electrical"
            value={
              mep.electrical_tier === "custom"
                ? `Custom — ₹${(mep.custom_electrical_lumpsum ?? 0).toLocaleString("en-IN")} lump sum`
                : fmt(mep.electrical_tier)
            }
          />
          <Row
            label="Plumbing"
            value={
              mep.plumbing_tier === "custom"
                ? `Custom — ₹${(mep.custom_plumbing_lumpsum ?? 0).toLocaleString("en-IN")} lump sum`
                : fmt(mep.plumbing_tier)
            }
          />
        </div>
      </section>

      <div className="rounded-md bg-emerald-50 px-4 py-3 text-sm text-emerald-800">
        Click <strong>Save & Finish</strong> to store all details. Next sprint will add BOQ & cost
        calculation from this data.
      </div>
    </div>
  );
}
