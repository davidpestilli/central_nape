import { MarkerType } from "@xyflow/react";

import type { OperationEdge } from "./flowTypes";

const MARKER_SIZE = 18;

function strokeColorForEdge(edge: OperationEdge): string {
  const fromStyle = edge.style?.stroke;
  if (typeof fromStyle === "string" && fromStyle.length > 0) {
    return fromStyle;
  }
  if (edge.className === "cycle-return") {
    return "#0d9488";
  }
  if (edge.className === "exception-flow") {
    return "#be7b62";
  }
  if (edge.id.startsWith("manual-")) {
    return "#2563eb";
  }
  return "#52727b";
}

function baseStyleForEdge(edge: OperationEdge): OperationEdge["style"] {
  const stroke = strokeColorForEdge(edge);
  if (edge.className === "cycle-return") {
    return { stroke, strokeWidth: 2.4 };
  }
  if (edge.className === "exception-flow") {
    return { stroke, strokeWidth: 1.4, strokeDasharray: "5 4" };
  }
  if (edge.id.startsWith("manual-")) {
    return { stroke, strokeWidth: 1.9, strokeDasharray: "7 4" };
  }
  return { stroke, strokeWidth: 1.9 };
}

/**
 * Garante seta no destino e traco minimo legivel — importacoes da IA e conexoes
 * manuais costumam vir so com source/target.
 */
export function applyDefaultEdgeVisuals<T extends OperationEdge>(edge: T): T {
  const style = { ...baseStyleForEdge(edge), ...edge.style };
  const color = typeof style.stroke === "string" ? style.stroke : strokeColorForEdge(edge);
  const markerEnd = edge.markerEnd ?? {
    type: MarkerType.ArrowClosed,
    width: MARKER_SIZE,
    height: MARKER_SIZE,
    color,
  };
  return { ...edge, style, markerEnd };
}
