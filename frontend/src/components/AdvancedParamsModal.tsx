import { useEffect, useState } from "react";
import { Field, NumberInput } from "@/components/forms/Field";
import { LIMITS } from "@/lib/fieldLimits";

export interface AdvancedParamsValues {
  custom_cement_bags_per_cum?: number | null;
  custom_blocks_per_cum?: number | null;
  custom_mortar_fraction?: number | null;
}

interface Props {
  open: boolean;
  onClose: () => void;
  onSave: (values: AdvancedParamsValues) => void;
  initialValues: AdvancedParamsValues;
  showConcrete: boolean;
  showWall: boolean;
  concreteLabel?: string;
  wallLabel?: string;
}

export default function AdvancedParamsModal({
  open,
  onClose,
  onSave,
  initialValues,
  showConcrete,
  showWall,
  concreteLabel,
  wallLabel,
}: Props) {
  const [cement, setCement] = useState<number | null>(
    initialValues.custom_cement_bags_per_cum ?? null,
  );
  const [blocks, setBlocks] = useState<number | null>(initialValues.custom_blocks_per_cum ?? null);
  const [mortar, setMortar] = useState<number | null>(initialValues.custom_mortar_fraction ?? null);

  // Re-seed local state only when the modal opens (not on every parent re-render)
  useEffect(() => {
    if (open) {
      setCement(initialValues.custom_cement_bags_per_cum ?? null);
      setBlocks(initialValues.custom_blocks_per_cum ?? null);
      setMortar(initialValues.custom_mortar_fraction ?? null);
    }
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [open]);

  if (!open) return null;

  function handleSave() {
    onSave({
      custom_cement_bags_per_cum: cement,
      custom_blocks_per_cum: blocks,
      custom_mortar_fraction: mortar,
    });
    onClose();
  }

  return (
    <div
      className="fixed inset-0 z-50 flex items-center justify-center bg-slate-900/40 p-4"
      onClick={onClose}
    >
      <div
        className="w-full max-w-lg rounded-xl bg-white shadow-xl"
        onClick={(e) => e.stopPropagation()}
      >
        <header className="flex items-start justify-between border-b border-slate-200 px-6 py-4">
          <div>
            <h2 className="text-lg font-semibold text-slate-900">Advanced parameters</h2>
            <p className="mt-0.5 text-xs text-slate-500">
              Help the engine compute material quantities accurately for your custom selection. Skip
              any field to use the sensible default.
            </p>
          </div>
          <button
            onClick={onClose}
            className="text-2xl leading-none text-slate-400 hover:text-slate-700"
          >
            ×
          </button>
        </header>

        <div className="space-y-5 px-6 py-5">
          {showConcrete && (
            <section className="rounded-md border border-amber-200 bg-amber-50/40 p-4">
              <p className="mb-2 text-sm font-semibold text-amber-900">
                Concrete:{" "}
                <span className="font-normal italic">{concreteLabel || "custom grade"}</span>
              </p>
              <Field
                label="Cement bags / cum"
                hint="M20≈8 · M25≈8.5 · M30≈9.5 · M35≈10 · M40≈11"
                optional
              >
                <NumberInput
                  value={cement}
                  onChange={setCement}
                  suffix="bags"
                  placeholder="e.g., 10"
                  {...LIMITS.custom_cement_bags_per_cum}
                />
              </Field>
            </section>
          )}

          {showWall && (
            <section className="rounded-md border border-amber-200 bg-amber-50/40 p-4">
              <p className="mb-2 text-sm font-semibold text-amber-900">
                Wall: <span className="font-normal italic">{wallLabel || "custom material"}</span>
              </p>
              <div className="grid gap-4 sm:grid-cols-2">
                <Field
                  label="Blocks / cum"
                  hint="Red brick≈500 · AAC≈90 · CLC≈110 · Hollow concrete≈140"
                  optional
                >
                  <NumberInput
                    value={blocks}
                    onChange={setBlocks}
                    suffix="nos"
                    placeholder="e.g., 140"
                    {...LIMITS.custom_blocks_per_cum}
                  />
                </Field>
                <Field label="Mortar fraction" hint="Brick≈0.25, blocks≈0.10–0.15" optional>
                  <NumberInput
                    value={mortar}
                    onChange={setMortar}
                    suffix="ratio"
                    placeholder="e.g., 0.15"
                    step="0.01"
                    {...LIMITS.custom_mortar_fraction}
                  />
                </Field>
              </div>
            </section>
          )}
        </div>

        <footer className="flex items-center justify-end gap-2 border-t border-slate-200 px-6 py-4">
          <button
            onClick={onClose}
            className="rounded-md border border-slate-300 px-3 py-1.5 text-sm text-slate-700 hover:bg-slate-50"
          >
            Cancel
          </button>
          <button
            onClick={handleSave}
            className="rounded-md bg-brand-600 px-4 py-1.5 text-sm font-medium text-white hover:bg-brand-700"
          >
            Save
          </button>
        </footer>
      </div>
    </div>
  );
}
