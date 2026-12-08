import { useEffect, useMemo, useState } from "react";
import type { ActionFeedback } from "../../types";

interface ToastProps {
  feedback: ActionFeedback | null;
  onDismiss: () => void;
}

function buildCopyText(feedback: ActionFeedback): string {
  const parts = [feedback.title, feedback.summary];
  if (feedback.output?.trim()) {
    parts.push(feedback.output.trim());
  }
  return parts.join("\n\n");
}

export function Toast({ feedback, onDismiss }: ToastProps) {
  const [expanded, setExpanded] = useState(false);
  const [copyHint, setCopyHint] = useState("");

  const sticky = useMemo(() => {
    if (!feedback) {
      return false;
    }
    return !feedback.ok || Boolean(feedback.output?.trim());
  }, [feedback]);

  useEffect(() => {
    setExpanded(Boolean(feedback?.output?.trim()));
    setCopyHint("");
  }, [feedback]);

  useEffect(() => {
    if (!feedback || sticky) {
      return;
    }

    const timer = window.setTimeout(onDismiss, 8000);
    return () => {
      window.clearTimeout(timer);
    };
  }, [feedback, onDismiss, sticky]);

  if (!feedback) {
    return null;
  }

  const activeFeedback = feedback;

  async function handleCopy() {
    const text = buildCopyText(activeFeedback);
    try {
      await navigator.clipboard.writeText(text);
      setCopyHint("Copiado.");
    } catch {
      setCopyHint("Nao foi possivel copiar automaticamente.");
    }
  }

  return (
    <div
      className="pointer-events-none fixed bottom-4 right-4 z-[100] w-[calc(100%-2rem)] max-w-lg"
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
            {sticky ? (
              <p className="mt-1 text-[11px] text-muted">Esta notificacao permanece ate voce fechar.</p>
            ) : null}
          </div>
          <div className="flex shrink-0 flex-col items-end gap-1">
            <button
              type="button"
              className="rounded-lg border border-line bg-white px-2.5 py-1 text-xs font-semibold text-ink transition hover:bg-slate-50"
              onClick={() => void handleCopy()}
            >
              Copiar
            </button>
            <button
              type="button"
              className="rounded-lg px-2 py-1 text-xs font-semibold text-muted transition hover:bg-white/60 hover:text-ink"
              onClick={onDismiss}
              aria-label="Fechar notificacao"
            >
              Fechar
            </button>
          </div>
        </div>

        {copyHint ? <p className="mt-2 text-[11px] font-semibold text-accent">{copyHint}</p> : null}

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
              <pre className="mt-2 max-h-72 overflow-auto rounded-lg bg-slate-900 p-3 font-mono text-xs leading-relaxed text-slate-100">
                {feedback.output}
              </pre>
            ) : null}
          </div>
        ) : null}
      </div>
    </div>
  );
}