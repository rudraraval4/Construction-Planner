import { useState } from "react";
import { Field, NumberInput, SelectWithOther } from "@/components/forms/Field";
import { LIMITS, rangeHint } from "@/lib/fieldLimits";
import AdvancedParamsModal from "@/components/AdvancedParamsModal";
import type { ProjectSpecs } from "@/types";

export type StructureData = Pick<
  ProjectSpecs,
  | "structure_type"
  | "concrete_grade"
  | "steel_grade"
  | "wall_material"
  | "wall_thickness_external_mm"
  | "wall_thickness_internal_mm"
  | "slab_thickness_mm"
  | "floor_height_mm"
  | "custom_cement_bags_per_cum"
  | "custom_blocks_per_cum"
  | "custom_mortar_fraction"
>;

export const STRUCTURE_DEFAULTS: StructureData = {
  structure_type: "rcc_frame",
  concrete_grade: "M20",
  steel_grade: "Fe500",
  wall_material: "red_brick",
  wall_thickness_external_mm: 230,
  wall_thickness_internal_mm: 115,
  slab_thickness_mm: 125,
  floor_height_mm: 3000,
  custom_cement_bags_per_cum: null,
  custom_blocks_per_cum: null,
  custom_mortar_fraction: null,
};

const KNOWN_CONCRETE = ["M20", "M25", "M30"];
const KNOWN_WALL = ["red_brick", "aac", "fly_ash"];

interface Props {
  data: StructureData;
  onChange: (patch: Partial<StructureData>) => void;
}

export default function StructureStep({ data, onChange }: Props) {
  const concreteCustomValue =
    !!data.concrete_grade && !KNOWN_CONCRETE.includes(data.concrete_grade);
  const wallCustomValue = !!data.wall_material && !KNOWN_WALL.includes(data.wall_material);
  const [concreteOther, setConcreteOther] = useState(concreteCustomValue);
  const [wallOther, setWallOther] = useState(wallCustomValue);
  const showConcreteAdvanced = concreteOther || concreteCustomValue;
  const showWallAdvanced = wallOther || wallCustomValue;
  const [modalOpen, setModalOpen] = useState(false);

  function openAdvanced() {
    setModalOpen(true);
  }

  const concreteBarValue =
    data.custom_cement_bags_per_cum != null ? `${data.custom_cement_bags_per_cum} bags/cum` : null;
  const wallBarValue =
    data.custom_blocks_per_cum != null || data.custom_mortar_fraction != null
      ? [
          data.custom_blocks_per_cum != null && `${data.custom_blocks_per_cum} blocks/cum`,
          data.custom_mortar_fraction != null && `mortar ${data.custom_mortar_fraction}`,
        ]
          .filter(Boolean)
          .join(" · ")
      : null;

  function AdvancedBar({ value, what }: { value: string | null; what: string }) {
    return (
      <div className="mt-2 flex items-center justify-between rounded-md border border-amber-200 bg-amber-50/60 px-4 py-2">
        <div className="text-sm text-amber-900">
          <strong>Advanced parameters</strong>{" "}
          <span className="text-xs text-amber-800">
            {value ?? `Not set — engine uses defaults for ${what}`}
          </span>
        </div>
        <button
          type="button"
          onClick={openAdvanced}
          className="rounded-md border border-amber-300 bg-white px-3 py-1 text-xs font-medium text-amber-900 hover:bg-amber-50"
        >
          {value ? "Edit" : "Set parameters"}
        </button>
      </div>
    );
  }

  return (
    <div className="space-y-5">
      <Field
        label="Structure Type"
        optional
        hint="RCC frame is most common for Indian urban construction"
      >
        <SelectWithOther
          value={data.structure_type}
          onChange={(v) => onChange({ structure_type: v })}
          options={[
            { value: "rcc_frame", label: "RCC Frame (columns + beams)" },
            { value: "load_bearing", label: "Load Bearing (brick/block walls)" },
            { value: "steel", label: "Steel Frame (industrial / large spans)" },
            { value: "composite", label: "Composite (RCC + steel)" },
          ]}
          otherPlaceholder="e.g., Prefab modular, ICF, Bamboo…"
          warning="Custom structure type — engine still computes RCC-based quantities. Use Customize on the report to adjust line items."
        />
      </Field>

      <div className="grid gap-4 sm:grid-cols-2">
        <div>
          <Field label="Concrete Grade" optional>
            <SelectWithOther
              value={data.concrete_grade}
              onChange={(v) => onChange({ concrete_grade: v })}
              onOtherToggle={setConcreteOther}
              options={[
                { value: "M20", label: "M20" },
                { value: "M25", label: "M25" },
                { value: "M30", label: "M30" },
              ]}
              otherPlaceholder="e.g., M35, M40, SCC…"
              warning="Custom grade — click Set parameters below to set cement/sand specifics."
            />
          </Field>
          {showConcreteAdvanced && <AdvancedBar value={concreteBarValue} what="cement mix" />}
        </div>

        <Field label="Steel Grade" optional>
          <SelectWithOther
            value={data.steel_grade}
            onChange={(v) => onChange({ steel_grade: v })}
            options={[
              { value: "Fe500", label: "Fe500" },
              { value: "Fe550", label: "Fe550" },
            ]}
            otherPlaceholder="e.g., Fe415, Fe600, TMT-X…"
          />
        </Field>
      </div>

      <div>
        <Field label="Wall Material" optional>
          <SelectWithOther
            value={data.wall_material}
            onChange={(v) => onChange({ wall_material: v })}
            onOtherToggle={setWallOther}
            options={[
              { value: "red_brick", label: "Red Brick (230×115×75 mm)" },
              { value: "aac", label: "AAC Blocks (lightweight)" },
              { value: "fly_ash", label: "Fly Ash Bricks (eco-friendly)" },
            ]}
            otherPlaceholder="e.g., CLC blocks, Hollow concrete blocks, Stone…"
            warning="Custom wall material — click Set parameters below to set block/mortar specifics."
          />
        </Field>
        {showWallAdvanced && <AdvancedBar value={wallBarValue} what="block density" />}
      </div>

      <AdvancedParamsModal
        open={modalOpen}
        onClose={() => setModalOpen(false)}
        onSave={(v) => onChange(v)}
        initialValues={{
          custom_cement_bags_per_cum: data.custom_cement_bags_per_cum,
          custom_blocks_per_cum: data.custom_blocks_per_cum,
          custom_mortar_fraction: data.custom_mortar_fraction,
        }}
        showConcrete={showConcreteAdvanced}
        showWall={showWallAdvanced}
        concreteLabel={data.concrete_grade ?? undefined}
        wallLabel={data.wall_material ?? undefined}
      />

      <div className="rounded-md border border-slate-200 bg-slate-50 p-4">
        <p className="mb-3 text-sm font-medium text-slate-700">Dimensions (defaults are typical)</p>
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
          <Field
            label="Ext. Wall"
            optional
            hint={rangeHint(LIMITS.wall_thickness_external_mm, "mm")}
          >
            <NumberInput
              value={data.wall_thickness_external_mm}
              suffix="mm"
              {...LIMITS.wall_thickness_external_mm}
              onChange={(v) => onChange({ wall_thickness_external_mm: v })}
            />
          </Field>
          <Field
            label="Int. Wall"
            optional
            hint={rangeHint(LIMITS.wall_thickness_internal_mm, "mm")}
          >
            <NumberInput
              value={data.wall_thickness_internal_mm}
              suffix="mm"
              {...LIMITS.wall_thickness_internal_mm}
              onChange={(v) => onChange({ wall_thickness_internal_mm: v })}
            />
          </Field>
          <Field label="Slab" optional hint={rangeHint(LIMITS.slab_thickness_mm, "mm")}>
            <NumberInput
              value={data.slab_thickness_mm}
              suffix="mm"
              {...LIMITS.slab_thickness_mm}
              onChange={(v) => onChange({ slab_thickness_mm: v })}
            />
          </Field>
          <Field label="Floor Height" optional hint={rangeHint(LIMITS.floor_height_mm, "mm")}>
            <NumberInput
              value={data.floor_height_mm}
              suffix="mm"
              {...LIMITS.floor_height_mm}
              onChange={(v) => onChange({ floor_height_mm: v })}
            />
          </Field>
        </div>
      </div>
    </div>
  );
}
