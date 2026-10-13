import { Handle, NodeResizer, Position, type NodeProps } from "@xyflow/react";
import { memo, useRef, type CSSProperties } from "react";

import { useFlowEditor } from "./flowContext";
import { isGhostKind, type NodeKind, type OperationData } from "./flowTypes";

interface PaletteEntry {
  border: string;
  badge: string;
  dot: string;
}

const palette: Record<NodeKind, PaletteEntry> = {
  start: { border: "border-blue-200", badge: "bg-blue-50 text-blue-700", dot: "bg-blue-500" },
  process: { border: "border-slate-200", badge: "bg-slate-100 text-slate-600", dot: "bg-slate-500" },
  decision: { border: "border-amber-200", badge: "bg-amber-50 text-amber-700", dot: "bg-amber-500" },
  warning: { border: "border-rose-200", badge: "bg-rose-50 text-rose-700", dot: "bg-rose-500" },
  success: { border: "border-emerald-200", badge: "bg-emerald-50 text-emerald-700", dot: "bg-emerald-600" },
  data: { border: "border-cyan-200", badge: "bg-cyan-50 text-cyan-700", dot: "bg-cyan-600" },
  "ghost-in": { border: "border-dashed border-slate-300", badge: "bg-slate-100 text-slate-500", dot: "bg-slate-400" },
  "ghost-out": { border: "border-dashed border-slate-300", badge: "bg-slate-100 text-slate-500", dot: "bg-slate-400" },
};

const handleClass = "!h-2 !w-2 !border-2 !border-white !bg-slate-400";
const sourceHandleClass = "!h-2 !w-2 !border-2 !border-white !bg-accent";

interface ExtraHandle {
  id: string;
  type: "source" | "target";
  position: Position;
  style: CSSProperties;
  /** Esconde o conector padrao do mesmo lado, quando ele deixa de ser usado. */
  hideDefault?: "top" | "right" | "bottom" | "left";
}

/**
 * Conectores extras: quando duas conexoes saem (ou entram) pelo mesmo lado, cada
 * uma ganha o seu proprio ponto para o tracado nao virar um pino unico ambiguo.
 */
const EXTRA_HANDLES: Record<string, ExtraHandle[]> = {
  queue: [
    { id: "merge-left", type: "target", position: Position.Top, style: { left: "50%" }, hideDefault: "top" },
    { id: "merge-right", type: "target", position: Position.Top, style: { left: "78%" } },
  ],
  // a10 (para a fila) e a25 (Inconsistente) saem os dois pela base
  "reminder-parts": [{ id: "bottom-out", type: "source", position: Position.Bottom, style: { left: "72%" } }],
  // a28 (Sim) e a29 (Nao) saem os dois pela direita
  "petition-result": [{ id: "right-out", type: "source", position: Position.Right, style: { top: "72%" } }],
};

function OperationNodeViewComponent({ id, data, selected }: NodeProps) {
  const nodeData = data as OperationData;
  const { editing, focusPhase, commitHistory } = useFlowEditor();
  const colors = palette[nodeData.kind] ?? palette.process;
  const extras = EXTRA_HANDLES[id] ?? [];
  const ghostPointerStart = useRef<{ x: number; y: number } | null>(null);

  if (isGhostKind(nodeData.kind)) {
    const isIncoming = nodeData.kind === "ghost-in";
    return (
      // Sem a classe "nodrag": ela e o que impede o React Flow de iniciar o arraste.
      <div
        role="button"
        tabIndex={0}
        onPointerDown={(event) => {
          ghostPointerStart.current = { x: event.clientX, y: event.clientY };
        }}
        onClick={(event) => {
          const start = ghostPointerStart.current;
          ghostPointerStart.current = null;
          // Veio de um arraste, nao de um clique: nao navega para a outra fase.
          if (start && Math.hypot(event.clientX - start.x, event.clientY - start.y) > 4) {
            return;
          }
          if (nodeData.linkPhaseId) {
            focusPhase(nodeData.linkPhaseId);
          }
        }}
        onKeyDown={(event) => {
          if ((event.key === "Enter" || event.key === " ") && nodeData.linkPhaseId) {
            event.preventDefault();
            focusPhase(nodeData.linkPhaseId);
          }
        }}
        className={`flex w-full items-start gap-2 rounded-lg border border-dashed bg-white/90 px-2.5 py-2 text-left text-[10px] font-semibold text-slate-500 shadow-sm transition hover:border-accent hover:text-accent ${
          editing ? "cursor-grab active:cursor-grabbing" : "cursor-pointer"
        } ${selected ? "border-accent ring-2 ring-accent/20" : "border-slate-300"}`}
        title={editing ? "Arraste para reposicionar · clique para abrir a fase" : "Clique para abrir a fase"}
      >
        <span className="text-sm leading-none">{isIncoming ? "◀" : "▶"}</span>
        <span className="min-w-0 flex-1">
          <span className="block text-[9px] font-bold uppercase tracking-[0.14em] text-slate-400">
            {nodeData.eyebrow}
          </span>
          <span className="block truncate text-[11px] font-semibold text-slate-600">{nodeData.title}</span>
          {/*
            A dica fica sempre no layout, apenas invisivel fora do modo edicao:
            se ela aparecesse e sumisse, a altura do cartao mudaria entre os modos,
            a alca (que fica a 50% da altura) andaria junto e a conexao alinhada
            ganharia de volta o degrau que o encaixe acabou de tirar.
          */}
          <span
            className={`mt-0.5 block text-[9px] font-medium normal-case text-slate-400 ${
              editing ? "" : "invisible"
            }`}
          >
            arraste para mover
          </span>
        </span>
        {/*
          Sentinela tem conector nos QUATRO lados, no papel que lhe cabe: o
          "VEM DE" emite a linha (source) e o "VAI PARA" recebe (target). Assim a
          conexao pode ser encaixada no lado que fizer mais sentido.
        */}
        <Handle type={isIncoming ? "source" : "target"} position={Position.Right} id="right" className={isIncoming ? sourceHandleClass : handleClass} />
        <Handle type={isIncoming ? "source" : "target"} position={Position.Left} id="left" className={isIncoming ? sourceHandleClass : handleClass} />
        <Handle type={isIncoming ? "source" : "target"} position={Position.Top} id="top" className={isIncoming ? sourceHandleClass : handleClass} />
        <Handle type={isIncoming ? "source" : "target"} position={Position.Bottom} id="bottom" className={isIncoming ? sourceHandleClass : handleClass} />
      </div>
    );
  }

  return (
    <div
      className={`w-full rounded-xl border bg-white p-3 shadow-md transition ${
        selected
          ? "border-accent ring-2 ring-accent/20 shadow-lg"
          : id === "breaker"
            ? "border-amber-400 bg-amber-50/70 shadow-lg"
            : colors.border
      }`}
    >
      {editing ? (
        <NodeResizer
          minWidth={180}
          minHeight={80}
          isVisible={Boolean(selected)}
          onResizeEnd={commitHistory}
          lineClassName="!border-accent"
          handleClassName="!h-1.5 !w-1.5 !rounded-sm !border !border-white !bg-accent"
        />
      ) : null}
      <Handle type="target" position={Position.Top} id="top" className={handleClass} hidden={extras.some((item) => item.hideDefault === "top")} />
      <Handle type="target" position={Position.Left} id="left" className={handleClass} />
      <Handle type="target" position={Position.Right} id="right" className={handleClass} />
      {extras.map((item) => (
        <Handle
          key={item.id}
          id={item.id}
          type={item.type}
          position={item.position}
          style={item.style}
          className={item.type === "target" ? handleClass : sourceHandleClass}
        />
      ))}
      <div className="flex items-center justify-between gap-2">
        <span className={`inline-flex items-center gap-1.5 rounded-full px-2 py-1 text-[9px] font-bold tracking-[0.12em] ${colors.badge}`}>
          <span className={`h-1.5 w-1.5 rounded-full ${colors.dot}`} />
          {nodeData.eyebrow}
        </span>
        {nodeData.kind === "decision" ? <span className="text-xs font-bold text-amber-600">?</span> : null}
      </div>
      <h3 className="mt-2 text-sm font-semibold leading-snug text-slate-900">{nodeData.title}</h3>
      <p className="mt-1 line-clamp-2 text-[11px] leading-relaxed text-slate-500">{nodeData.summary}</p>
      <Handle type="source" position={Position.Bottom} id="bottom" className={sourceHandleClass} />
      <Handle type="source" position={Position.Left} id="left" className={sourceHandleClass} />
      <Handle type="source" position={Position.Right} id="right" className={sourceHandleClass} />
    </div>
  );
}

export const OperationNodeView = memo(OperationNodeViewComponent);
