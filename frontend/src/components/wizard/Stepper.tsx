interface StepperProps {
  steps: { label: string }[];
  current: number;
  onJump?: (index: number) => void;
  /** When true, every step is clickable (e.g. editing an existing project),
   *  not just completed/active ones. */
  allowAll?: boolean;
}

export function Stepper({ steps, current, onJump, allowAll = false }: StepperProps) {
  return (
    <ol className="flex w-full items-center">
      {steps.map((step, i) => {
        const isDone = i < current;
        const isActive = i === current;
        const clickable = !!onJump && (allowAll || isDone || isActive);
        return (
          <li
            key={step.label}
            className={`flex flex-1 items-center ${i < steps.length - 1 ? "after:mx-2 after:h-px after:flex-1 after:bg-slate-200 after:content-['']" : ""}`}
          >
            <button
              type="button"
              disabled={!clickable}
              onClick={() => clickable && onJump?.(i)}
              className={`flex items-center gap-2 disabled:cursor-default ${
                clickable && !isActive ? "hover:opacity-80" : ""
              }`}
            >
              <span
                className={`flex h-7 w-7 items-center justify-center rounded-full text-xs font-semibold transition ${
                  isActive
                    ? "bg-brand-600 text-white"
                    : isDone
                      ? "bg-brand-100 text-brand-700"
                      : "bg-slate-100 text-slate-400"
                }`}
              >
                {isDone ? "✓" : i + 1}
              </span>
              <span
                className={`hidden text-sm font-medium sm:inline ${
                  isActive ? "text-slate-900" : isDone ? "text-slate-600" : "text-slate-400"
                }`}
              >
                {step.label}
              </span>
            </button>
          </li>
        );
      })}
    </ol>
  );
}
