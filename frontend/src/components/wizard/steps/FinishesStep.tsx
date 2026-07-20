import { Field, NumberInput, RadioGroup, SelectWithOther } from "@/components/forms/Field";
import { LIMITS } from "@/lib/fieldLimits";
import type { ProjectSpecs } from "@/types";

export type FinishesData = Pick<
  ProjectSpecs,
  | "quality_tier"
  | "flooring_type"
  | "door_window_type"
  | "paint_type"
  | "custom_finishing_rate_per_sqft"
>;

export const FINISHES_DEFAULTS: FinishesData = {
  quality_tier: "standard",
  flooring_type: "vitrified",
  door_window_type: "wood_upvc",
  paint_type: "emulsion",
  custom_finishing_rate_per_sqft: null,
};

interface Props {
  data: FinishesData;
  onChange: (patch: Partial<FinishesData>) => void;
}

export default function FinishesStep({ data, onChange }: Props) {
  const isCustom = data.quality_tier === "custom";

  return (
    <div className="space-y-5">
      <Field label="Overall Quality Tier" hint="Drives rates for flooring, fittings, fixtures">
        <RadioGroup<string>
          value={data.quality_tier}
          onChange={(v) => onChange({ quality_tier: v })}
          columns={3}
          options={[
            { value: "basic", label: "Basic", description: "₹1,500–2,000 / sqft" },
            { value: "standard", label: "Standard", description: "₹2,000–2,800 / sqft" },
            { value: "premium", label: "Premium", description: "₹2,800–4,000 / sqft" },
            { value: "luxury", label: "Luxury", description: "₹4,000+ / sqft" },
            { value: "custom", label: "Custom", description: "Set your own ₹/sqft allowance" },
          ]}
        />
      </Field>

      {isCustom ? (
        <div className="rounded-md border border-amber-200 bg-amber-50/60 p-4">
          <Field
            label="Finishing allowance"
            hint="Applied to total built-up area. Replaces the itemized flooring, painting and doors/windows lines in the BOQ."
          >
            <NumberInput
              value={data.custom_finishing_rate_per_sqft}
              suffix="₹/sqft"
              placeholder="e.g., 900"
              {...LIMITS.custom_finishing_rate_per_sqft}
              onChange={(v) => onChange({ custom_finishing_rate_per_sqft: v })}
            />
          </Field>
          <p className="mt-2 text-xs text-amber-800">
            With a custom tier the engine costs all finishing work as a single lump-sum allowance,
            so the individual flooring / paint / joinery selections below don&apos;t apply.
          </p>
        </div>
      ) : (
        <div className="grid gap-4 sm:grid-cols-2">
          <Field label="Flooring" optional>
            <SelectWithOther
              value={data.flooring_type}
              onChange={(v) => onChange({ flooring_type: v })}
              options={[
                { value: "ceramic", label: "Ceramic Tiles" },
                { value: "vitrified", label: "Vitrified Tiles" },
                { value: "granite", label: "Granite" },
                { value: "marble_indian", label: "Indian Marble" },
                { value: "marble_italian", label: "Italian Marble" },
                { value: "wood", label: "Wooden Flooring" },
              ]}
              otherPlaceholder="e.g., Imported Spanish tile, Kota stone…"
            />
          </Field>

          <Field label="Doors & Windows" optional>
            <SelectWithOther
              value={data.door_window_type}
              onChange={(v) => onChange({ door_window_type: v })}
              options={[
                { value: "flush_aluminium", label: "Flush doors + Aluminium windows" },
                { value: "wood_upvc", label: "Wood doors + UPVC windows" },
                { value: "teak_upvc", label: "Teak doors + UPVC windows" },
                { value: "teak_aluminium", label: "Teak doors + Aluminium windows" },
              ]}
              otherPlaceholder="e.g., Sal wood + steel windows…"
            />
          </Field>

          <Field label="Paint" optional>
            <SelectWithOther
              value={data.paint_type}
              onChange={(v) => onChange({ paint_type: v })}
              options={[
                { value: "distemper", label: "Distemper (Basic)" },
                { value: "emulsion", label: "Emulsion" },
                { value: "premium_emulsion", label: "Premium Emulsion (Royale etc.)" },
                { value: "textured", label: "Textured Finish" },
              ]}
              otherPlaceholder="e.g., Lime wash, Venetian plaster…"
            />
          </Field>
        </div>
      )}
    </div>
  );
}
