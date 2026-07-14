import { Field, NumberInput, RadioGroup } from "@/components/forms/Field";
import { LIMITS } from "@/lib/fieldLimits";
import type { ProjectSpecs } from "@/types";

export type MEPData = Pick<
  ProjectSpecs,
  "electrical_tier" | "plumbing_tier" | "custom_electrical_lumpsum" | "custom_plumbing_lumpsum"
>;

export const MEP_DEFAULTS: MEPData = {
  electrical_tier: "standard",
  plumbing_tier: "standard",
  custom_electrical_lumpsum: null,
  custom_plumbing_lumpsum: null,
};

interface Props {
  data: MEPData;
  onChange: (patch: Partial<MEPData>) => void;
}

const tierOptions = (rates: Record<string, string>) => [
  { value: "basic", label: "Basic", description: rates.basic },
  { value: "standard", label: "Standard", description: rates.standard },
  { value: "premium", label: "Premium", description: rates.premium },
  { value: "luxury", label: "Luxury", description: rates.luxury },
  { value: "custom", label: "Custom", description: "Enter a total lump sum" },
];

export default function MEPStep({ data, onChange }: Props) {
  const elecCustom = data.electrical_tier === "custom";
  const plumbCustom = data.plumbing_tier === "custom";

  return (
    <div className="space-y-5">
      <Field label="Electrical Tier" hint="Wiring, switches, fixtures, panels">
        <RadioGroup
          value={data.electrical_tier}
          onChange={(v) => onChange({ electrical_tier: v })}
          columns={3}
          options={tierOptions({
            basic: "Generic switches, basic wiring (₹120/sqft)",
            standard: "Branded modular (Anchor/Havells) (₹180/sqft)",
            premium: "Premium modular + smart features (₹280/sqft)",
            luxury: "Full smart home + premium fixtures (₹400+/sqft)",
          })}
        />
      </Field>
      {elecCustom && (
        <div className="rounded-md border border-amber-200 bg-amber-50/60 p-4">
          <Field
            label="Electrical — total lump sum"
            hint="One absolute figure for all electrical work on the project (quantity = 1 in the BOQ)."
          >
            <NumberInput
              value={data.custom_electrical_lumpsum}
              suffix="₹"
              placeholder="e.g., 300000"
              {...LIMITS.custom_electrical_lumpsum}
              onChange={(v) => onChange({ custom_electrical_lumpsum: v })}
            />
          </Field>
        </div>
      )}

      <Field label="Plumbing Tier" hint="Pipes, sanitaryware, fittings">
        <RadioGroup
          value={data.plumbing_tier}
          onChange={(v) => onChange({ plumbing_tier: v })}
          columns={3}
          options={tierOptions({
            basic: "PVC pipes, basic sanitaryware (₹80/sqft)",
            standard: "CPVC + Cera/Hindware (₹130/sqft)",
            premium: "Branded CPVC + Jaquar/Kohler (₹220/sqft)",
            luxury: "Premium imported fittings (₹350+/sqft)",
          })}
        />
      </Field>
      {plumbCustom && (
        <div className="rounded-md border border-amber-200 bg-amber-50/60 p-4">
          <Field
            label="Plumbing — total lump sum"
            hint="One absolute figure for all plumbing work on the project (quantity = 1 in the BOQ)."
          >
            <NumberInput
              value={data.custom_plumbing_lumpsum}
              suffix="₹"
              placeholder="e.g., 200000"
              {...LIMITS.custom_plumbing_lumpsum}
              onChange={(v) => onChange({ custom_plumbing_lumpsum: v })}
            />
          </Field>
        </div>
      )}

      <p className="rounded-md bg-amber-50 px-4 py-3 text-xs text-amber-800">
        Preset MEP tiers are costed as a lump sum per sq ft of built-up area. Choose{" "}
        <strong>Custom</strong> to enter your own total figure instead. Detailed itemized MEP
        estimation will arrive in a future release.
      </p>
    </div>
  );
}
