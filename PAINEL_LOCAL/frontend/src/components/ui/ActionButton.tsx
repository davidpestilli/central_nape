interface ActionButtonProps {
  label: string;
  action: string;
  runningAction: string | null;
  onClick: (action: string) => Promise<void>;
  subtle?: boolean;
  className?: string;
}

export function ActionButton({ label, action, runningAction, onClick, subtle = false, className = "" }: ActionButtonProps) {
  return (
    <button
      className={`inline-flex justify-center rounded-full px-4 py-2.5 text-sm font-semibold transition focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2 ${
        subtle
          ? "border border-line bg-slate-50 text-ink hover:bg-slate-100"
          : "bg-gradient-to-r from-accent to-blue text-white shadow-sm"
      } disabled:opacity-60 ${className}`}
      type="button"
      disabled={runningAction === action}
      onClick={() => void onClick(action)}
    >
      {runningAction === action ? "Executando..." : label}
    </button>
  );
}
