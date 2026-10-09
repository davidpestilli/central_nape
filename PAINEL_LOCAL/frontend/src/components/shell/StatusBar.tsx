type StatusTone = "ok" | "warning" | "error";

interface StatusPillProps {
  label: string;
  status: StatusTone;
  text: string;
}

function StatusPill({ label, status, text }: StatusPillProps) {
  const toneClass =
    status === "ok"
      ? "border-accent/25 bg-accentSoft text-ink"
      : status === "warning"
        ? "border-amber/25 bg-amberSoft text-ink"
        : "border-danger/25 bg-dangerSoft text-ink";

  const dotClass =
    status === "ok" ? "bg-accent" : status === "warning" ? "bg-amber" : "bg-danger";

  return (
    <div className={`flex items-center gap-2 rounded-full border px-3 py-1.5 text-xs ${toneClass}`}>
      <span className={`h-2 w-2 shrink-0 rounded-full ${dotClass}`} aria-hidden="true" />
      <span className="font-semibold">{label}</span>
      <span className="text-muted">{text}</span>
    </div>
  );
}

interface StatusBarProps {
  healthOk: boolean;
  workerStatus: StatusTone;
  workerText: string;
  versionId: string;
  branchName: string | null;
  onOpenBranching: () => void;
  onOpenMonitor: () => void;
  onMenuToggle: () => void;
  menuExpanded: boolean;
}

export function StatusBar({
  healthOk,
  workerStatus,
  workerText,
  versionId,
  branchName,
  onOpenBranching,
  onOpenMonitor,
  onMenuToggle,
  menuExpanded,
}: StatusBarProps) {
  return (
    <header className="flex shrink-0 flex-wrap items-center gap-2 border-b border-line bg-white/90 px-4 py-2.5 backdrop-blur sm:gap-3 sm:px-6">
      <button
        type="button"
        className="inline-flex items-center justify-center rounded-lg border border-line bg-panel p-2 text-sm font-semibold text-ink transition hover:bg-slate-50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2 xl:hidden"
        aria-controls="app-sidebar"
        aria-expanded={menuExpanded}
        aria-label={menuExpanded ? "Fechar menu de navegacao" : "Abrir menu de navegacao"}
        onClick={onMenuToggle}
      >
        ☰
      </button>

      <StatusPill label="App" status={healthOk ? "ok" : "error"} text={healthOk ? "respondendo" : "indisponivel"} />
      <StatusPill label="Worker" status={workerStatus} text={workerText} />

      <div className="hidden h-4 w-px bg-line md:block" aria-hidden="true" />

      <div className="hidden min-w-0 items-center gap-1.5 text-xs md:flex">
        <span className="font-semibold text-ink">Versao</span>
        <span className="truncate text-muted">{versionId}</span>
      </div>

      <button
        type="button"
        className="hidden min-w-0 items-center gap-1.5 rounded-full border border-transparent px-2 py-1 text-xs transition hover:border-line hover:bg-slate-50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2 lg:inline-flex"
        onClick={onOpenBranching}
        title="Abrir aba Branching"
      >
        <span className="font-semibold text-ink">Branch</span>
        <span className="max-w-[200px] truncate text-muted">{branchName || "nenhuma"}</span>
      </button>

      <button
        type="button"
        className="ml-auto rounded-full border border-line bg-panel px-3 py-1.5 text-xs font-semibold text-accent transition hover:border-accent/40 hover:bg-accentSoft focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2"
        onClick={onOpenMonitor}
      >
        Ver monitor
      </button>
    </header>
  );
}
