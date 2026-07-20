import { useEffect, useState } from "react";

interface FieldProps {
  label: string;
  hint?: string;
  optional?: boolean;
  children: React.ReactNode;
  className?: string;
}

export function Field({ label, hint, optional, children, className = "" }: FieldProps) {
  return (
    <div className={className}>
      <label className="flex items-baseline justify-between text-sm font-medium text-slate-700">
        <span>{label}</span>
        {optional && <span className="text-xs font-normal text-slate-400">Optional</span>}
      </label>
      <div className="mt-1">{children}</div>
      {hint && <p className="mt-1 text-xs text-slate-500">{hint}</p>}
    </div>
  );
}

const inputBase =
  "w-full rounded-md border border-slate-300 px-3 py-2 text-sm placeholder:text-slate-400 focus:border-brand-500 focus:outline-none focus:ring-1 focus:ring-brand-500 disabled:bg-slate-50 disabled:text-slate-500";

type InputProps = React.InputHTMLAttributes<HTMLInputElement>;
export function TextInput(props: InputProps) {
  return <input {...props} className={`${inputBase} ${props.className ?? ""}`} />;
}

interface NumberInputProps
  extends Omit<InputProps, "onChange" | "value" | "type" | "min" | "max"> {
  value: number | null | undefined;
  onChange: (v: number | null) => void;
  suffix?: string;
  min?: number;
  max?: number;
}
export function NumberInput({ value, onChange, suffix, min, max, ...rest }: NumberInputProps) {
  // Surface out-of-range values immediately instead of failing on save.
  const tooLow = value != null && min != null && value < min;
  const tooHigh = value != null && max != null && value > max;
  const outOfRange = tooLow || tooHigh;

  return (
    <div>
      <div className="relative">
        <input
          type="number"
          value={value ?? ""}
          min={min}
          max={max}
          aria-invalid={outOfRange || undefined}
          onChange={(e) => onChange(e.target.value === "" ? null : Number(e.target.value))}
          className={`${inputBase} ${suffix ? "pr-14" : ""} ${
            outOfRange ? "border-red-500 focus:border-red-500 focus:ring-red-500" : ""
          }`}
          {...rest}
        />
        {suffix && (
          <span className="pointer-events-none absolute right-3 top-1/2 -translate-y-1/2 text-xs text-slate-400">
            {suffix}
          </span>
        )}
      </div>
      {outOfRange && (
        <p className="mt-1 text-xs text-red-600">
          Must be between {min?.toLocaleString()} and {max?.toLocaleString()}
          {suffix ? ` ${suffix}` : ""}
        </p>
      )}
    </div>
  );
}

interface SelectProps<T extends string> {
  value: T | null | undefined;
  onChange: (v: T | null) => void;
  options: { value: T; label: string }[];
  placeholder?: string;
  disabled?: boolean;
}
export function Select<T extends string>({
  value,
  onChange,
  options,
  placeholder = "Select…",
  disabled,
}: SelectProps<T>) {
  return (
    <select
      value={value ?? ""}
      disabled={disabled}
      onChange={(e) => onChange(e.target.value === "" ? null : (e.target.value as T))}
      className={inputBase}
    >
      <option value="">{placeholder}</option>
      {options.map((o) => (
        <option key={o.value} value={o.value}>
          {o.label}
        </option>
      ))}
    </select>
  );
}

interface SelectWithOtherProps {
  value: string | null | undefined;
  onChange: (v: string | null) => void;
  options: { value: string; label: string }[];
  placeholder?: string;
  otherPlaceholder?: string;
  warning?: string;
  onOtherToggle?: (isOther: boolean) => void;
}
export function SelectWithOther({
  value,
  onChange,
  options,
  placeholder = "Select…",
  otherPlaceholder = "Type custom value (e.g., Imported granite)",
  warning,
  onOtherToggle,
}: SelectWithOtherProps) {
  const valueIsCustom = value != null && value !== "" && !options.some((o) => o.value === value);
  const [otherMode, setOtherModeRaw] = useState(valueIsCustom);

  const setOtherMode = (v: boolean) => {
    setOtherModeRaw(v);
    onOtherToggle?.(v);
  };

  // Keep otherMode in sync if value changes externally to a known option
  useEffect(() => {
    if (value != null && value !== "" && options.some((o) => o.value === value)) {
      if (otherMode) setOtherMode(false);
    } else if (valueIsCustom) {
      if (!otherMode) setOtherMode(true);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [value]);

  const selectValue = otherMode ? "__other" : (value ?? "");

  return (
    <div className="space-y-2">
      <select
        value={selectValue}
        onChange={(e) => {
          const v = e.target.value;
          if (v === "__other") {
            setOtherMode(true);
            onChange("");
          } else if (v === "") {
            setOtherMode(false);
            onChange(null);
          } else {
            setOtherMode(false);
            onChange(v);
          }
        }}
        className={inputBase}
      >
        <option value="">{placeholder}</option>
        {options.map((o) => (
          <option key={o.value} value={o.value}>
            {o.label}
          </option>
        ))}
        <option value="__other">Other (specify)…</option>
      </select>
      {otherMode && (
        <div>
          <input
            autoFocus
            value={value ?? ""}
            onChange={(e) => onChange(e.target.value)}
            placeholder={otherPlaceholder}
            className={inputBase}
          />
          <p className="mt-1 text-xs text-amber-700">
            {warning ??
              "Custom selection — the engine will use a fallback rate. Set the actual rate via Customize on the report screen."}
          </p>
        </div>
      )}
    </div>
  );
}

interface RadioGroupProps<T extends string> {
  value: T | null | undefined;
  onChange: (v: T) => void;
  options: { value: T; label: string; description?: string }[];
  columns?: 2 | 3 | 4;
}
export function RadioGroup<T extends string>({
  value,
  onChange,
  options,
  columns = 2,
}: RadioGroupProps<T>) {
  const cols = { 2: "grid-cols-2", 3: "grid-cols-3", 4: "grid-cols-4" }[columns];
  return (
    <div className={`grid gap-2 ${cols}`}>
      {options.map((o) => {
        const selected = value === o.value;
        return (
          <button
            type="button"
            key={o.value}
            onClick={() => onChange(o.value)}
            className={`rounded-md border px-3 py-2.5 text-left text-sm transition ${
              selected
                ? "border-brand-600 bg-brand-50 ring-1 ring-brand-600"
                : "border-slate-300 bg-white hover:bg-slate-50"
            }`}
          >
            <div className={`font-medium ${selected ? "text-brand-900" : "text-slate-900"}`}>
              {o.label}
            </div>
            {o.description && <div className="mt-0.5 text-xs text-slate-500">{o.description}</div>}
          </button>
        );
      })}
    </div>
  );
}
