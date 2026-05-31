import { Field, RadioGroup } from "@/components/forms/Field";
import type { ProjectSpecs } from "@/types";

export type MEPData = Pick<ProjectSpecs, "electrical_tier" | "plumbing_tier">;

export const MEP_DEFAULTS: MEPData = {
  electrical_tier: "standard",
  plumbing_tier: "standard",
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
];

export default function MEPStep({ data, onChange }: Props) {
  return (
    <div className="space-y-5">
      <Field label="Electrical Tier" hint="Wiring, switches, fixtures, panels">
        <RadioGroup
          value={data.electrical_tier as any}
          onChange={(v) => onChange({ electrical_tier: v })}
          options={tierOptions({
            basic: "Generic switches, basic wiring (₹120/sqft)",
            standard: "Branded modular (Anchor/Havells) (₹180/sqft)",
            premium: "Premium modular + smart features (₹280/sqft)",
            luxury: "Full smart home + premium fixtures (₹400+/sqft)",
          }) as any}
        />
      </Field>

      <Field label="Plumbing Tier" hint="Pipes, sanitaryware, fittings">
        <RadioGroup
          value={data.plumbing_tier as any}
          onChange={(v) => onChange({ plumbing_tier: v })}
          options={tierOptions({
            basic: "PVC pipes, basic sanitaryware (₹80/sqft)",
            standard: "CPVC + Cera/Hindware (₹130/sqft)",
            premium: "Branded CPVC + Jaquar/Kohler (₹220/sqft)",
            luxury: "Premium imported fittings (₹350+/sqft)",
          }) as any}
        />
      </Field>

      <p className="rounded-md bg-amber-50 px-4 py-3 text-xs text-amber-800">
        MEP costs are computed as a lump-sum per sq ft based on tier. Detailed itemized
        MEP estimation will arrive in a future release.
      </p>
    </div>
  );
}
