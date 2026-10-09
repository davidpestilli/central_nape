export interface StepperStep {
  id: string;
  label: string;
}

interface StepperProps {
  steps: StepperStep[];
  activeIndex: number;
}

function stepStatusLabel(isComplete: boolean, isActive: boolean): string {
  if (isComplete) {
    return "concluida";
  }
  if (isActive) {
    return "atual";
  }
  return "pendente";
}

export function Stepper({ steps, activeIndex }: StepperProps) {
  const activeStep = steps[activeIndex];

  return (
    <nav aria-label="Progresso do fluxo de branch" className="shrink-0 overflow-x-auto">
      <p className="sr-only" aria-live="polite">
        Etapa atual: {activeStep?.label ?? "desconhecida"} ({activeIndex + 1} de {steps.length})
      </p>
      <ol
        className="flex min-w-max items-center gap-1"
        aria-valuenow={activeIndex + 1}
        aria-valuemin={1}
        aria-valuemax={steps.length}
      >
        {steps.map((step, index) => {
          const isComplete = index < activeIndex;
          const isActive = index === activeIndex;
          const statusLabel = stepStatusLabel(isComplete, isActive);

          return (
            <li key={step.id} className="flex items-center" aria-label={`${step.label}, ${statusLabel}`}>
              <div
                className={`flex items-center gap-2 rounded-full px-3 py-1.5 text-xs font-semibold transition ${
                  isComplete
                    ? "bg-accentSoft text-accent"
                    : isActive
                      ? "bg-gradient-to-r from-accent to-blue text-white shadow-sm"
                      : "border border-line bg-slate-50 text-muted"
                }`}
                aria-current={isActive ? "step" : undefined}
              >
                <span
                  className={`flex h-5 w-5 shrink-0 items-center justify-center rounded-full text-[10px] ${
                    isComplete ? "bg-accent text-white" : isActive ? "bg-white/20 text-white" : "bg-slate-200 text-muted"
                  }`}
                  aria-hidden="true"
                >
                  {isComplete ? "✓" : index + 1}
                </span>
                <span className="whitespace-nowrap">{step.label}</span>
              </div>
              {index < steps.length - 1 ? (
                <span className="mx-1 hidden h-px w-4 bg-line sm:block" aria-hidden="true" />
              ) : null}
            </li>
          );
        })}
      </ol>
    </nav>
  );
}
