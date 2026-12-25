import { useId, useState } from "react";
import { RUNNING, type Step, stepLabel, stepProblem } from "../lib/agent";
import { t } from "../strings";
import { CheckIcon, ChevronIcon, DashIcon } from "./icons";

/** While the agent runs: one line that changes in place (SPEC §17.6). */
export function RunningStep({ steps }: { steps: Step[] }) {
  const now = steps.findLast((s) => s.status === RUNNING);
  return (
    <p data-testid="running-step" className="flex items-center gap-2.5 text-table text-muted">
      <span aria-hidden="true" className="spinner" />
      <span className="truncate">{now ? t.step.running(stepLabel(now)) : steps.length ? t.step.writing : t.loading}</span>
    </p>
  );
}

/** After the answer: "Đã tra cứu n bước trong t giây", which opens the list. */
export function StepsDone({ steps, seconds, checked }: { steps: Step[]; seconds?: number; checked: number }) {
  const [open, setOpen] = useState(false);
  const id = useId();
  if (steps.length === 0) return null;
  return (
    <div className="mb-3 text-table text-muted">
      <button
        type="button"
        aria-expanded={open}
        aria-controls={id}
        onClick={() => setOpen((o) => !o)}
        className="ease -ml-1 flex min-h-8 items-center gap-1 rounded-md px-1 hover:text-primary"
      >
        {t.step.summary(steps.length + (checked > 0 ? 1 : 0), seconds)}
        <ChevronIcon up={open} />
      </button>
      <ol id={id} hidden={!open} className="mt-2 space-y-2">
        {steps.map((s) => {
          const problem = stepProblem(s);
          return (
            <li key={s.index} className="flex gap-2.5">
              <span className="mt-0.5">{problem ? <DashIcon /> : <CheckIcon />}</span>
              <span>
                {stepLabel(s)}
                {problem && ` (${problem})`}
              </span>
            </li>
          );
        })}
        {checked > 0 && (
          <li className="flex gap-2.5">
            <span className="mt-0.5">
              <CheckIcon />
            </span>
            <span>{t.step.checked(checked)}</span>
          </li>
        )}
      </ol>
    </div>
  );
}
