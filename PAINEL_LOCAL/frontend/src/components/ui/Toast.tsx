import { useEffect, useState } from "react";
import type { ActionFeedback } from "../../types";

interface ToastProps {
  feedback: ActionFeedback | null;
  onDismiss: () => void;
}

export function Toast({ feedback, onDismiss }: ToastProps) {
  const [expanded, setExpanded] = useState(false);

  useEffect(() => {
    setExpanded(false);
  }, [feedback]);

  useEffect(() => {
    if (!feedback) {
      return;
    }

    const timer = window.setTimeout(onDismiss, 6000);
    return () => {
      window.clearTimeout(timer);
    };
  }, [feedback, onDismiss]);

  if (!feedback) {
    return null;
  }

  return (
    <div
      className="pointer-events-none fixed bottom-4 right-4 z-50 w-[calc(100%-2rem)] max-w-md"
      role="status"
      aria-live="polite"
    >
      <div
        className={`pointer-events-auto rounded-xl border p-4 shadow-lg backdrop-blur-sm ${
          feedback.ok ? "border-accent/30 bg-accentSoft/95" : "border-danger/30 bg-dangerSoft/95"
        }`}
      >
        <div className="flex items-start justify-between gap-3">
          <div className="min-w-0 flex-1">
            <strong className="block text-sm font-semibold text-ink">{feedback.title}</strong>
            <p className="mt-1 text-sm leading-relaxed text-muted">{feedback.summary}</p>
          </div>
          <button
            type="button"
            className="shrink-0 rounded-lg px-2 py-1 text-xs font-semibold text-muted transition hover:bg-white/60 hover:text-ink"
            onClick={onDismiss}
            aria-label="Fechar notificacao"
          >
            Fechar
          </button>
        </div>

        {feedback.output ? (
          <div className="mt-3">
            <button
              type="button"
              className="text-xs font-semibold text-accent transition hover:text-ink"
              onClick={() => setExpanded((current) => !current)}
            >
              {expanded ? "Ocultar saida" : "Ver saida completa"}
            </button>
            {expanded ? (
              <pre className="mt-2 max-h-48 overflow-auto rounded-lg bg-slate-900 p-3 font-mono text-xs leading-relaxed text-slate-100">
                {feedback.output}
              </pre>
            ) : null}
          </div>
        ) : null}
      </div>
    </div>
  );
}
