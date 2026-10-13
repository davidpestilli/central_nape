import { Handle, NodeResizer, Position, type NodeProps } from "@xyflow/react";
import { memo, type CSSProperties } from "react";

import { useFlowEditor } from "./flowContext";
import type { HandleSide, HandleSlot, OperationData } from "./flowTypes";

const SIDE_POSITION: Record<HandleSide, Position> = {
  left: Position.Left,
  right: Position.Right,
  top: Position.Top,
  bottom: Position.Bottom,
};

const TARGET_HANDLE = "!h-2 !w-2 !border-2 !border-white !bg-slate-400";
const SOURCE_HANDLE = "!h-2 !w-2 !border-2 !border-white !bg-accent";

/** Sem conectores calculados, mantem um ponto de entrada e um de saida por lado. */
const FALLBACK_SLOTS: HandleSlot[] = (["left", "right", "top", "bottom"] as HandleSide[]).flatMap((side) => [
  { id: `target-${side}-0`, side, role: "target" as const, percent: 50 },
  { id: `source-${side}-0`, side, role: "source" as const, percent: 70 },
]);

function slotStyle(slot: HandleSlot): CSSProperties {
  const offset = `${slot.percent}%`;
  return slot.side === "left" || slot.side === "right" ? { top: offset } : { left: offset };
}

const PALETTE = [
  { band: "border-blue-200", badge: "bg-blue-50 text-blue-700", dot: "bg-blue-500" },
  { band: "border-cyan-200", badge: "bg-cyan-50 text-cyan-700", dot: "bg-cyan-600" },
  { band: "border-teal-200", badge: "bg-teal-50 text-teal-700", dot: "bg-teal-600" },
  { band: "border-rose-200", badge: "bg-rose-50 text-rose-700", dot: "bg-rose-500" },
  { band: "border-amber-200", badge: "bg-amber-50 text-amber-700", dot: "bg-amber-500" },
  { band: "border-indigo-200", badge: "bg-indigo-50 text-indigo-700", dot: "bg-indigo-500" },
  { band: "border-emerald-200", badge: "bg-emerald-50 text-emerald-700", dot: "bg-emerald-600" },
];

function paletteFor(eyebrow: string) {
  const match = /(\d+)/.exec(eyebrow);
  const index = match ? Number.parseInt(match[1], 10) - 1 : 0;
  return PALETTE[((index % PALETTE.length) + PALETTE.length) % PALETTE.length];
}

function PhaseNodeViewComponent({ data, selected }: NodeProps) {
  const nodeData = data as OperationData;
  const { editing, focusPhase, commitHistory } = useFlowEditor();
  const colors = paletteFor(nodeData.eyebrow);
  const slots = nodeData.handleSlots?.length ? nodeData.handleSlots : FALLBACK_SLOTS;

  return (
    <div
      className={`w-full rounded-xl border bg-white p-3 text-left shadow-md transition ${
        selected ? "border-accent ring-2 ring-accent/20 shadow-lg" : colors.band
      }`}
    >
      {editing ? (
        <NodeResizer
          minWidth={190}
          minHeight={90}
          isVisible={Boolean(selected)}
          onResizeEnd={commitHistory}
          lineClassName="!border-accent"
          handleClassName="!h-1.5 !w-1.5 !rounded-sm !border !border-white !bg-accent"
        />
      ) : null}
      {slots.map((slot) => (
        <Handle
          key={slot.id}
          id={slot.id}
          type={slot.role}
          position={SIDE_POSITION[slot.side]}
          style={slotStyle(slot)}
          className={slot.role === "target" ? TARGET_HANDLE : SOURCE_HANDLE}
        />
      ))}
      <div className="flex items-center justify-between gap-2">
        <span className={`inline-flex items-center gap-1.5 rounded-full px-2 py-1 text-[9px] font-bold tracking-[0.12em] ${colors.badge}`}>
          <span className={`h-1.5 w-1.5 rounded-full ${colors.dot}`} />
          {nodeData.eyebrow}
        </span>
        <span className="rounded-full border border-line px-1.5 py-0.5 text-[9px] font-semibold text-slate-500">
          {nodeData.nodeCount ?? 0} etapas
        </span>
      </div>
      <h3 className="mt-2 text-sm font-semibold leading-snug text-slate-900">{nodeData.title}</h3>
      <p className="mt-1 line-clamp-3 text-[11px] leading-relaxed text-slate-500">{nodeData.summary}</p>
      <button
        type="button"
        className="nodrag mt-2 w-full rounded-lg border border-line bg-slate-50 px-2 py-1 text-[10px] font-semibold text-accent transition hover:border-accent hover:bg-accentSoft"
        onClick={(event) => {
          event.stopPropagation();
          focusPhase(nodeData.phaseId);
        }}
      >
        Abrir etapas desta fase
      </button>
    </div>
  );
}

export const PhaseNodeView = memo(PhaseNodeViewComponent);
