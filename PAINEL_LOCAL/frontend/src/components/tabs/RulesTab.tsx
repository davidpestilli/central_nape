import { useState } from "react";

import { flowDefinitions } from "./flow/flowDefaults";
import { FlowDiagram } from "./flow/FlowDiagram";
import type { FlowId } from "./flow/flowTypes";
import { useFlowLayout } from "./flow/useFlowLayout";

const VERSION_LABEL = "2026-10-07_6951eeb · hotfix de telemetria da juntada";

function FlowSection({ mode }: { mode: FlowId }) {
  const definition = flowDefinitions[mode];
  const controller = useFlowLayout(mode);

  return (
    <div className="flex min-h-0 flex-col gap-3">
      <section className="rounded-xl border border-line bg-panel p-3 shadow-sm">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <p className="text-[10px] font-bold uppercase tracking-[0.16em] text-accent">Regras do robo</p>
            <h2 className="mt-0.5 text-base font-semibold text-ink">Fluxos e controles do codigo</h2>
            <p className="mt-1 text-xs text-muted">
              {definition.subtitle} No modo exibicao o diagrama apenas mostra o fluxo; no modo edicao e possivel arrastar
              os nos, religar e ajustar as conexoes.
            </p>
          </div>
          <span className="rounded-full border border-line bg-white px-3 py-1.5 font-mono text-[10px] text-slate-600">
            {VERSION_LABEL}
          </span>
        </div>
      </section>
      <FlowDiagram definition={definition} controller={controller} />
    </div>
  );
}

export function RulesTab() {
  const [mode, setMode] = useState<FlowId>("enderecos");
  const [section, setSection] = useState<"flow" | "tests">("flow");

  return (
    <div className="flex min-h-0 flex-col gap-3">
      <section className="rounded-xl border border-line bg-panel p-3 shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <nav className="flex flex-wrap gap-1.5" aria-label="Secoes das regras do robo">
            <button
              type="button"
              aria-pressed={section === "flow"}
              className={`rounded-full px-3 py-1.5 text-xs font-semibold transition ${
                section === "flow" ? "bg-gradient-to-r from-accent to-blue text-white shadow-sm" : "bg-slate-50 text-muted hover:text-ink"
              }`}
              onClick={() => setSection("flow")}
            >
              Fluxos e controles
            </button>
            <button
              type="button"
              aria-pressed={section === "tests"}
              className={`rounded-full px-3 py-1.5 text-xs font-semibold transition ${
                section === "tests" ? "bg-gradient-to-r from-accent to-blue text-white shadow-sm" : "bg-slate-50 text-muted hover:text-ink"
              }`}
              onClick={() => setSection("tests")}
            >
              Testes validados
            </button>
          </nav>
          {section === "flow" ? (
            <div className="flex flex-wrap gap-1.5" aria-label="Modo do fluxo">
              {([
                ["enderecos", "Enderecos"],
                ["obitos", "Obitos"],
              ] as const).map(([id, label]) => (
                <button
                  key={id}
                  type="button"
                  aria-pressed={mode === id}
                  className={`rounded-full border px-3 py-1.5 text-xs font-semibold transition ${
                    mode === id ? "border-accent bg-accentSoft text-accent" : "border-line bg-white text-muted hover:text-ink"
                  }`}
                  onClick={() => setMode(id)}
                >
                  {label}
                </button>
              ))}
            </div>
          ) : null}
        </div>

        {section === "flow" ? (
          <div className="mt-3 flex flex-wrap gap-x-4 gap-y-2 border-t border-line pt-2 text-[10px] text-muted">
            <span className="inline-flex items-center gap-1.5"><i className="h-2 w-2 rounded-full bg-blue-500" />Inicio / ciclo</span>
            <span className="inline-flex items-center gap-1.5"><i className="h-2 w-2 rounded-full bg-cyan-600" />Dados / fila</span>
            <span className="inline-flex items-center gap-1.5"><i className="h-2 w-2 rounded-full bg-slate-500" />Operacao</span>
            <span className="inline-flex items-center gap-1.5"><i className="h-2 w-2 rounded-full bg-amber-500" />Decisao</span>
            <span className="inline-flex items-center gap-1.5"><i className="h-2 w-2 rounded-full bg-rose-500" />Erro / desvio</span>
            <span className="inline-flex items-center gap-1.5"><i className="h-2 w-2 rounded-full bg-emerald-600" />Conclusao</span>
            {mode === "enderecos" ? (
              <>
                <span className="inline-flex items-center gap-1.5"><i className="h-px w-5 bg-teal-600" />Proximo ciclo</span>
                <span className="inline-flex items-center gap-1.5"><i className="w-5 border-t border-dashed border-rose-400" />Excecao controlada</span>
              </>
            ) : null}
          </div>
        ) : null}
      </section>

      {section === "flow" ? (
        <FlowSection key={mode} mode={mode} />
      ) : (
        <section className="rounded-xl border border-line bg-panel p-4 shadow-sm">
          <p className="text-sm text-muted">Nenhum conteudo disponivel nesta secao.</p>
        </section>
      )}
    </div>
  );
}
