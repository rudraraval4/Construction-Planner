import { useEffect, useState } from "react";
import { useNavigate, useParams } from "react-router-dom";
import { Stepper } from "@/components/wizard/Stepper";
import BasicsStep, {
  type BasicsData,
  basicsFromProject,
} from "@/components/wizard/steps/BasicsStep";
import StructureStep, {
  type StructureData,
  STRUCTURE_DEFAULTS,
} from "@/components/wizard/steps/StructureStep";
import FinishesStep, {
  type FinishesData,
  FINISHES_DEFAULTS,
} from "@/components/wizard/steps/FinishesStep";
import MEPStep, { type MEPData, MEP_DEFAULTS } from "@/components/wizard/steps/MEPStep";
import ReviewStep from "@/components/wizard/steps/ReviewStep";
import { createProject, getProject, updateProject } from "@/api/projects";
import type { Project, ProjectCreate } from "@/types";
import { getApiErrorMessage } from "@/lib/errors";

const STEPS = [
  { label: "Basics", key: "basics" },
  { label: "Structure", key: "structure" },
  { label: "Finishes", key: "finishes" },
  { label: "MEP", key: "mep" },
  { label: "Review", key: "review" },
];

const EMPTY_BASICS: BasicsData = {
  name: "",
  client_name: null,
  city: null,
  state: null,
  pincode: null,
  project_type: null,
  plot_length_ft: null,
  plot_width_ft: null,
  plot_area_sqft: null,
  floors: null,
  bua_per_floor_sqft: null,
  total_bua_sqft: null,
};

function mergeSpecs<T extends object>(defaults: T, current: Partial<T> | null | undefined): T {
  const merged = { ...defaults } as T;
  if (current) {
    for (const k of Object.keys(current) as (keyof T)[]) {
      const v = current[k];
      if (v != null) merged[k] = v as T[keyof T];
    }
  }
  return merged;
}

export default function ProjectWizard() {
  const { id } = useParams<{ id: string }>();
  const navigate = useNavigate();
  const isNew = id === "new";

  const [step, setStep] = useState(0);
  const [loading, setLoading] = useState(!isNew);
  const [saving, setSaving] = useState(false);
  const [error, setError] = useState<string | null>(null);

  const [basics, setBasics] = useState<BasicsData>(EMPTY_BASICS);
  const [structure, setStructure] = useState<StructureData>(STRUCTURE_DEFAULTS);
  const [finishes, setFinishes] = useState<FinishesData>(FINISHES_DEFAULTS);
  const [mep, setMep] = useState<MEPData>(MEP_DEFAULTS);
  const [projectId, setProjectId] = useState<number | null>(null);

  useEffect(() => {
    if (isNew || !id) return;
    setLoading(true);
    getProject(Number(id))
      .then((p: Project) => {
        setProjectId(p.id);
        setBasics(basicsFromProject(p));
        setStructure(mergeSpecs(STRUCTURE_DEFAULTS, p.specs));
        setFinishes(mergeSpecs(FINISHES_DEFAULTS, p.specs));
        setMep(mergeSpecs(MEP_DEFAULTS, p.specs));
      })
      .catch(() => setError("Could not load project"))
      .finally(() => setLoading(false));
  }, [id, isNew]);

  const canGoNext = step === 0 ? basics.name.trim().length > 0 : true;

  async function save({
    finish = false,
    goToReport = false,
  }: { finish?: boolean; goToReport?: boolean } = {}) {
    if (!basics.name.trim()) {
      setError("Project name is required");
      setStep(0);
      return;
    }
    setSaving(true);
    setError(null);
    try {
      const payload: ProjectCreate = {
        ...basics,
        specs: { ...structure, ...finishes, ...mep },
      };
      let pid = projectId;
      if (pid == null) {
        const created = await createProject(payload);
        pid = created.id;
        setProjectId(pid);
      } else {
        await updateProject(pid, payload);
      }
      if (goToReport && pid != null) navigate(`/projects/${pid}/report`);
      else if (finish) navigate("/");
    } catch (err: unknown) {
      setError(getApiErrorMessage(err, "Failed to save"));
    } finally {
      setSaving(false);
    }
  }

  async function handleNext() {
    if (step === 0 && projectId == null) {
      await save();
    }
    setStep((s) => Math.min(s + 1, STEPS.length - 1));
  }

  if (loading) {
    return <div className="flex h-screen items-center justify-center text-slate-500">Loading…</div>;
  }

  return (
    <div className="min-h-screen bg-slate-50">
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-4xl items-center justify-between px-6 py-4">
          <button
            onClick={() => navigate("/")}
            className="text-sm text-slate-600 hover:text-slate-900"
          >
            ← Back to projects
          </button>
          <span className="text-sm font-medium text-slate-700">
            {isNew ? "New Project" : basics.name || "Edit Project"}
          </span>
        </div>
      </header>

      <main className="mx-auto max-w-4xl px-6 py-8">
        <div className="mb-8">
          <Stepper
            steps={STEPS}
            current={step}
            allowAll={projectId != null}
            onJump={(i) => {
              if (i <= step || projectId != null) setStep(i);
            }}
          />
        </div>

        {error && (
          <div className="mb-4 rounded-md bg-red-50 px-3 py-2 text-sm text-red-700">{error}</div>
        )}

        <div className="rounded-xl border border-slate-200 bg-white p-6 shadow-sm">
          {step === 0 && (
            <BasicsStep data={basics} onChange={(p) => setBasics({ ...basics, ...p })} />
          )}
          {step === 1 && (
            <StructureStep
              data={structure}
              onChange={(p) => setStructure({ ...structure, ...p })}
            />
          )}
          {step === 2 && (
            <FinishesStep data={finishes} onChange={(p) => setFinishes({ ...finishes, ...p })} />
          )}
          {step === 3 && <MEPStep data={mep} onChange={(p) => setMep({ ...mep, ...p })} />}
          {step === 4 && (
            <ReviewStep basics={basics} structure={structure} finishes={finishes} mep={mep} />
          )}
        </div>

        <div className="mt-6 flex items-center justify-between">
          <button
            type="button"
            onClick={() => setStep((s) => Math.max(s - 1, 0))}
            disabled={step === 0 || saving}
            className="rounded-md border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-100 disabled:opacity-50"
          >
            ← Back
          </button>

          <div className="flex gap-2">
            {step > 0 && step < STEPS.length - 1 && (
              <button
                type="button"
                onClick={() => save()}
                disabled={saving}
                className="rounded-md border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-100 disabled:opacity-50"
              >
                {saving ? "Saving…" : "Save draft"}
              </button>
            )}

            {step < STEPS.length - 1 ? (
              <button
                type="button"
                onClick={handleNext}
                disabled={!canGoNext || saving}
                className="rounded-md bg-brand-600 px-4 py-2 text-sm font-medium text-white hover:bg-brand-700 disabled:opacity-50"
              >
                {step === 0 && projectId == null
                  ? saving
                    ? "Creating…"
                    : "Create & continue →"
                  : "Next →"}
              </button>
            ) : (
              <>
                <button
                  type="button"
                  onClick={() => save({ finish: true })}
                  disabled={saving}
                  className="rounded-md border border-slate-300 px-4 py-2 text-sm font-medium text-slate-700 hover:bg-slate-100 disabled:opacity-50"
                >
                  {saving ? "Saving…" : "Save & Close"}
                </button>
                <button
                  type="button"
                  onClick={() => save({ goToReport: true })}
                  disabled={saving}
                  className="rounded-md bg-brand-600 px-4 py-2 text-sm font-medium text-white hover:bg-brand-700 disabled:opacity-50"
                >
                  {saving ? "Saving…" : "Save & Generate Report →"}
                </button>
              </>
            )}
          </div>
        </div>
      </main>
    </div>
  );
}
