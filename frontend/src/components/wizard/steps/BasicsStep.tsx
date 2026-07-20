import { Field, NumberInput, RadioGroup, Select, TextInput } from "@/components/forms/Field";
import CityRatePreview from "@/components/wizard/CityRatePreview";
import { LIMITS, rangeHint } from "@/lib/fieldLimits";
import type { Project } from "@/types";

export interface BasicsData {
  name: string;
  client_name: string | null;
  city: string | null;
  state: string | null;
  pincode: string | null;
  project_type: "residential" | "commercial" | "mixed" | null;
  plot_length_ft: number | null;
  plot_width_ft: number | null;
  plot_area_sqft: number | null;
  floors: number | null;
  bua_per_floor_sqft: number | null;
  total_bua_sqft: number | null;
}

export function basicsFromProject(p: Project): BasicsData {
  return {
    name: p.name,
    client_name: p.client_name,
    city: p.city,
    state: p.state,
    pincode: p.pincode,
    project_type: p.project_type,
    plot_length_ft: p.plot_length_ft,
    plot_width_ft: p.plot_width_ft,
    plot_area_sqft: p.plot_area_sqft,
    floors: p.floors,
    bua_per_floor_sqft: p.bua_per_floor_sqft,
    total_bua_sqft: p.total_bua_sqft,
  };
}

const INDIAN_STATES = [
  "Andhra Pradesh",
  "Arunachal Pradesh",
  "Assam",
  "Bihar",
  "Chhattisgarh",
  "Delhi",
  "Goa",
  "Gujarat",
  "Haryana",
  "Himachal Pradesh",
  "Jharkhand",
  "Karnataka",
  "Kerala",
  "Madhya Pradesh",
  "Maharashtra",
  "Manipur",
  "Meghalaya",
  "Mizoram",
  "Nagaland",
  "Odisha",
  "Punjab",
  "Rajasthan",
  "Sikkim",
  "Tamil Nadu",
  "Telangana",
  "Tripura",
  "Uttar Pradesh",
  "Uttarakhand",
  "West Bengal",
];

interface Props {
  data: BasicsData;
  onChange: (patch: Partial<BasicsData>) => void;
}

export default function BasicsStep({ data, onChange }: Props) {
  const onPlotChange = (length: number | null, width: number | null) => {
    const area = length != null && width != null ? Math.round(length * width) : data.plot_area_sqft;
    onChange({ plot_length_ft: length, plot_width_ft: width, plot_area_sqft: area });
  };

  const onBuaPerFloorChange = (bpf: number | null) => {
    const total =
      bpf != null && data.floors != null ? Math.round(bpf * data.floors) : data.total_bua_sqft;
    onChange({ bua_per_floor_sqft: bpf, total_bua_sqft: total });
  };

  const onFloorsChange = (f: number | null) => {
    const total =
      data.bua_per_floor_sqft != null && f != null
        ? Math.round(data.bua_per_floor_sqft * f)
        : data.total_bua_sqft;
    onChange({ floors: f, total_bua_sqft: total });
  };

  return (
    <div className="space-y-5">
      <div className="grid gap-4 sm:grid-cols-2">
        <Field label="Project Name">
          <TextInput
            required
            value={data.name}
            onChange={(e) => onChange({ name: e.target.value })}
            placeholder="e.g., Sunrise Villa"
          />
        </Field>
        <Field label="Client Name" optional>
          <TextInput
            value={data.client_name ?? ""}
            onChange={(e) => onChange({ client_name: e.target.value || null })}
          />
        </Field>
      </div>

      <Field label="Project Type" optional>
        <RadioGroup
          value={data.project_type}
          onChange={(v) => onChange({ project_type: v })}
          options={[
            { value: "residential", label: "Residential" },
            { value: "commercial", label: "Commercial" },
            { value: "mixed", label: "Mixed-use" },
          ]}
          columns={3}
        />
      </Field>

      <div className="grid gap-4 sm:grid-cols-3">
        <Field label="City" optional hint="Used for rate lookup">
          <TextInput
            value={data.city ?? ""}
            onChange={(e) => onChange({ city: e.target.value || null })}
            placeholder="Bangalore"
          />
        </Field>
        <Field label="State" optional>
          <Select
            value={data.state}
            onChange={(v) => onChange({ state: v })}
            options={INDIAN_STATES.map((s) => ({ value: s, label: s }))}
          />
        </Field>
        <Field label="PIN Code" optional>
          <TextInput
            value={data.pincode ?? ""}
            maxLength={6}
            onChange={(e) => onChange({ pincode: e.target.value || null })}
          />
        </Field>
      </div>

      <CityRatePreview city={data.city} />

      <div className="rounded-md border border-slate-200 bg-slate-50 p-4">
        <p className="mb-3 text-sm font-medium text-slate-700">Plot Dimensions</p>
        <div className="grid gap-4 sm:grid-cols-3">
          <Field label="Length" optional hint={rangeHint(LIMITS.plot_length_ft, "ft")}>
            <NumberInput
              value={data.plot_length_ft}
              suffix="ft"
              {...LIMITS.plot_length_ft}
              onChange={(v) => onPlotChange(v, data.plot_width_ft)}
            />
          </Field>
          <Field label="Width" optional hint={rangeHint(LIMITS.plot_width_ft, "ft")}>
            <NumberInput
              value={data.plot_width_ft}
              suffix="ft"
              {...LIMITS.plot_width_ft}
              onChange={(v) => onPlotChange(data.plot_length_ft, v)}
            />
          </Field>
          <Field label="Plot Area" optional hint="Auto-calculated (length × width)">
            <NumberInput
              value={data.plot_area_sqft}
              suffix="sqft"
              {...LIMITS.plot_area_sqft}
              onChange={(v) => onChange({ plot_area_sqft: v })}
            />
          </Field>
        </div>
      </div>

      <div className="rounded-md border border-slate-200 bg-slate-50 p-4">
        <p className="mb-3 text-sm font-medium text-slate-700">Floors & Built-up Area</p>
        <div className="grid gap-4 sm:grid-cols-3">
          <Field label="Total Floors" optional hint="Ground + upper floors (1–50)">
            <NumberInput value={data.floors} onChange={onFloorsChange} {...LIMITS.floors} />
          </Field>
          <Field label="BUA per Floor" optional>
            <NumberInput
              value={data.bua_per_floor_sqft}
              suffix="sqft"
              {...LIMITS.bua_per_floor_sqft}
              onChange={onBuaPerFloorChange}
            />
          </Field>
          <Field label="Total BUA" optional hint="Auto-calculated">
            <NumberInput
              value={data.total_bua_sqft}
              suffix="sqft"
              {...LIMITS.total_bua_sqft}
              onChange={(v) => onChange({ total_bua_sqft: v })}
            />
          </Field>
        </div>
      </div>
    </div>
  );
}
