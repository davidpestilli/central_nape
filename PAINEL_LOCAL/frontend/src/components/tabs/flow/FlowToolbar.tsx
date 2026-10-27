import { useEffect, useRef, useState } from "react";

import { handleMatchesSide } from "./flowHandles";
import type { FlowDefinition, HandleSide, ViewLevel } from "./flowTypes";
import { isGhostId } from "./flowTypes";
import type { FlowLayoutController } from "./useFlowLayout";

interface FlowToolbarProps {
  controller: FlowLayoutController;
  definition: FlowDefinition;
  expanded: boolean;
  onToggleExpanded: () => void;
}

const LEVELS: { id: ViewLevel; label: string; title: string }[] = [
  { id: "map", label: "Mapa de fases", title: "Visao geral: uma fase por cartao, com as conexoes entre elas" },
  { id: "phase", label: "Fase", title: "Somente as etapas da fase escolhida, com as entradas e saidas" },
  { id: "all", label: "Tudo", title: "Todas as etapas do fluxo em um unico diagrama" },
];

function ToolButton({
  label,
  onClick,
  disabled,
  active,
  title,
}: {
  label: string;
  onClick: () => void;
  disabled?: boolean;
  active?: boolean;
  title?: string;
}) {
  return (
    <button
      type="button"
      title={title ?? label}
      disabled={disabled}
      onClick={onClick}
      className={`rounded-full border px-2.5 py-1 text-[11px] font-semibold transition disabled:cursor-not-allowed disabled:opacity-40 ${
        active ? "border-accent bg-accentSoft text-accent" : "border-line bg-white text-muted hover:text-ink"
      }`}
    >
      {label}
    </button>
  );
}

function describeSaveState(controller: FlowLayoutController): string {
  switch (controller.saveState) {
    case "saving":
      return "Salvando ajustes...";
    case "saved":
      return controller.updatedAt ? `Salvo em ${controller.updatedAt.replace("T", " ")}` : "Ajustes salvos";
    case "error":
      return controller.dirty
        ? "Conflito ou falha ao salvar (revise e tente de novo)"
        : "Nao foi possivel sincronizar com o servidor";
    case "offline":
      return "Backend indisponivel: rascunho apenas neste navegador";
    default:
      if (controller.dirty) {
        return "Alteracoes nao salvas";
      }
      return controller.modified ? "Layout ajustado" : "Layout padrao";
  }
}

export function FlowToolbar({ controller, definition, expanded, onToggleExpanded }: FlowToolbarProps) {
  const fileRef = useRef<HTMLInputElement | null>(null);
  const [message, setMessage] = useState("");
  const [customOpen, setCustomOpen] = useState(false);
  const [labelDraft, setLabelDraft] = useState("");

  const selectedEdge = controller.selectedEdgeId
    ? controller.edges.find((edge) => edge.id === controller.selectedEdgeId) ?? null
    : null;
  const selectedLabel = typeof selectedEdge?.label === "string" ? selectedEdge.label : "";
  const titleOf = (nodeId: string) =>
    controller.nodes.find((node) => node.id === nodeId)?.data.title ?? nodeId;

  // Ao trocar de conexao selecionada, reinicia o editor de texto.
  useEffect(() => {
    const atual = controller.edges.find((edge) => edge.id === controller.selectedEdgeId);
    setCustomOpen(false);
    setLabelDraft(typeof atual?.label === "string" ? atual.label : "");
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [controller.selectedEdgeId]);

  const applyDraft = () => {
    if (controller.selectedEdgeId) {
      controller.setEdgeLabel(controller.selectedEdgeId, labelDraft);
    }
  };

  const edgeRow =
    selectedEdge && controller.level !== "map" ? (
      <div className="flex flex-wrap items-center gap-1.5 rounded-lg border border-accent/30 bg-accentSoft/30 px-2 py-1.5">
        <span className="text-[10px] font-bold uppercase tracking-[0.14em] text-accent">Conexao</span>
        <span className="max-w-[320px] truncate text-[11px] font-semibold text-slate-600">
          {titleOf(selectedEdge.source)} &rarr; {titleOf(selectedEdge.target)}
        </span>
        {controller.editing ? (
          <>
            <span className="text-[10px] font-semibold uppercase tracking-wide text-slate-400">Texto</span>
            <ToolButton label="Sim" active={selectedLabel === "Sim"} onClick={() => controller.setEdgeLabel(selectedEdge.id, "Sim")} />
            <ToolButton label="Nao" active={selectedLabel === "Nao"} onClick={() => controller.setEdgeLabel(selectedEdge.id, "Nao")} />
            <ToolButton
              label="Custom"
              active={customOpen}
              title="Escrever um texto proprio para esta conexao"
              onClick={() => setCustomOpen(true)}
            />
            {customOpen ? (
              <input
                autoFocus
                value={labelDraft}
                placeholder="Texto da conexao"
                onChange={(event) => setLabelDraft(event.target.value)}
                onBlur={applyDraft}
                onKeyDown={(event) => {
                  if (event.key === "Enter") {
                    applyDraft();
                    setCustomOpen(false);
                  }
                  if (event.key === "Escape") {
                    setCustomOpen(false);
                  }
                }}
                className="w-44 rounded-full border border-line bg-white px-2.5 py-1 text-[11px] text-ink outline-none focus:border-accent"
              />
            ) : null}
            <ToolButton label="Limpar" onClick={() => controller.setEdgeLabel(selectedEdge.id, "")} title="Deixar a conexao sem texto" />
            {(["source", "target"] as const).map((end) => {
              const nodeId = end === "source" ? selectedEdge.source : selectedEdge.target;
              const nodeTitle = titleOf(nodeId);
              const endLabel = end === "source" ? "Origem" : "Destino";
              const hint = isGhostId(nodeId) ? "cartao pontilhado" : "etapa";
              return (
                <span key={end} className="flex flex-wrap items-center gap-1">
                  <span className="text-[10px] font-semibold uppercase tracking-wide text-slate-400">
                    {endLabel} ({hint}: {nodeTitle})
                  </span>
                  {([
                    ["left", "←", `Lado esquerdo — ${endLabel.toLowerCase()}`],
                    ["top", "↑", `Lado de cima — ${endLabel.toLowerCase()}`],
                    ["right", "→", `Lado direito — ${endLabel.toLowerCase()}`],
                    ["bottom", "↓", `Lado de baixo — ${endLabel.toLowerCase()}`],
                  ] as const).map(([side, seta, dica]) => (
                    <ToolButton
                      key={`${end}-${side}`}
                      label={seta}
                      title={dica}
                      active={handleMatchesSide(
                        end === "source" ? selectedEdge.sourceHandle : selectedEdge.targetHandle,
                        side as HandleSide,
                        end,
                      )}
                      onClick={() => controller.setEdgeSide(selectedEdge.id, side as HandleSide, end)}
                    />
                  ))}
                </span>
              );
            })}
          </>
        ) : (
          <>
            <span className="text-[11px] text-muted">Ative o modo Edicao para escrever nesta conexao.</span>
            <ToolButton label="Ativar edicao" onClick={() => controller.setEditing(true)} />
          </>
        )}
        <ToolButton label="Fechar" onClick={() => controller.selectEdge(null)} title="Sair da edicao desta conexao" />
      </div>
    ) : null;

  return (
    <div className="flex shrink-0 flex-col gap-2 border-b border-line bg-slate-50/80 px-3 py-2">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <div className="flex flex-wrap items-center gap-2">
          <div className="flex rounded-full border border-line bg-white p-0.5" role="group" aria-label="Nivel do diagrama">
            {LEVELS.map((item) => (
              <button
                key={item.id}
                type="button"
                title={item.title}
                aria-pressed={controller.level === item.id}
                onClick={() => controller.setLevel(item.id)}
                className={`rounded-full px-2.5 py-1 text-[11px] font-semibold transition ${
                  controller.level === item.id
                    ? "bg-gradient-to-r from-accent to-blue text-white shadow-sm"
                    : "text-muted hover:text-ink"
                }`}
              >
                {item.label}
              </button>
            ))}
          </div>

          <div className="flex rounded-full border border-line bg-white p-0.5" role="group" aria-label="Modo do diagrama">
            <button
              type="button"
              aria-pressed={!controller.editing}
              onClick={() => controller.setEditing(false)}
              className={`rounded-full px-2.5 py-1 text-[11px] font-semibold transition ${
                controller.editing ? "text-muted hover:text-ink" : "bg-gradient-to-r from-accent to-blue text-white shadow-sm"
              }`}
            >
              Exibicao
            </button>
            <button
              type="button"
              aria-pressed={controller.editing}
              onClick={() => controller.setEditing(true)}
              className={`rounded-full px-2.5 py-1 text-[11px] font-semibold transition ${
                controller.editing ? "bg-gradient-to-r from-accent to-blue text-white shadow-sm" : "text-muted hover:text-ink"
              }`}
            >
              Edicao
            </button>
          </div>

          {controller.editing ? (
            <div className="flex flex-wrap items-center gap-1.5">
              <ToolButton
                label="Salvar"
                onClick={() => void controller.saveLayout()}
                disabled={!controller.dirty || controller.saveState === "saving"}
                active={controller.dirty}
                title="Gravar layout no Supabase"
              />
              <ToolButton label="Desfazer" onClick={controller.undo} disabled={!controller.canUndo} />
              <ToolButton label="Refazer" onClick={controller.redo} disabled={!controller.canRedo} />
              <ToolButton label="Exportar" onClick={controller.exportLayout} title="Baixar os ajustes em JSON" />
              <ToolButton label="Importar" onClick={() => fileRef.current?.click()} title="Aplicar ajustes de um arquivo JSON" />
              {controller.hiddenEdgeCount > 0 ? (
                <ToolButton
                  label={`Restaurar ${controller.hiddenEdgeCount} conexao(oes)`}
                  onClick={controller.restoreHiddenEdges}
                  title="Trazer de volta as conexoes removidas no modo edicao"
                />
              ) : null}
              <ToolButton
                label="Restaurar padrao"
                onClick={() => {
                  if (window.confirm("Descartar todos os ajustes de layout deste fluxo e voltar ao padrao do codigo?")) {
                    controller.resetLayout();
                    setMessage("Layout restaurado para o padrao do codigo.");
                  }
                }}
              />
            </div>
          ) : null}
        </div>

        <div className="flex flex-wrap items-center gap-2">
          <span
            className={`text-[10px] font-semibold ${
              controller.saveState === "error" || controller.saveState === "offline" ? "text-rose-600" : "text-slate-500"
            }`}
            aria-live="polite"
          >
            {message || describeSaveState(controller)}
          </span>
          {controller.dirty ? (
            <span className="rounded-full border border-amber-200 bg-amber-50 px-2 py-0.5 text-[10px] font-semibold text-amber-700">
              nao salvo
            </span>
          ) : controller.modified ? (
            <span className="rounded-full border border-slate-200 bg-slate-50 px-2 py-0.5 text-[10px] font-semibold text-slate-600">
              layout salvo
            </span>
          ) : null}
          <ToolButton
            label={expanded ? "Recolher" : "Expandir"}
            onClick={onToggleExpanded}
            title="Alternar entre o tamanho normal e a tela cheia do diagrama"
          />
        </div>
      </div>

      {edgeRow}

      {controller.level === "phase" ? (
        <div className="flex flex-wrap items-center gap-1.5" aria-label="Fases do fluxo">
          <span className="text-[10px] font-bold uppercase tracking-[0.14em] text-slate-400">Fases</span>
          {definition.phases.map((phase) => (
            <button
              key={phase.id}
              type="button"
              aria-pressed={controller.activePhaseId === phase.id}
              onClick={() => {
                controller.focusPhase(phase.id);
              }}
              className={`inline-flex items-center gap-1.5 rounded-full border px-2.5 py-1 text-[11px] font-semibold transition ${
                controller.activePhaseId === phase.id
                  ? "border-accent bg-accentSoft text-accent"
                  : "border-line bg-white text-muted hover:text-ink"
              }`}
            >
              <span className={`h-1.5 w-1.5 rounded-full ${phase.dot}`} />
              {phase.title}
            </button>
          ))}
        </div>
      ) : null}

      <input
        ref={fileRef}
        type="file"
        accept="application/json,.json"
        className="hidden"
        onChange={(event) => {
          const file = event.target.files?.[0];
          event.target.value = "";
          if (!file) {
            return;
          }
          void controller
            .importLayout(file)
            .then((text) => setMessage(text))
            .catch(() => setMessage("Arquivo de layout invalido."));
        }}
      />
    </div>
  );
}
