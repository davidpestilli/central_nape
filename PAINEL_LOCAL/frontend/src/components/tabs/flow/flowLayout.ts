import type {
  EdgeOverride,
  FlowDefinition,
  FlowOverlay,
  NodeOverride,
  OperationEdge,
  OperationNode,
  Waypoint,
} from "./flowTypes";
import { applyDefaultEdgeVisuals } from "./flowEdgeStyle";
import { toSourceHandleId, toTargetHandleId } from "./flowHandles";
import { isGhostId } from "./flowTypes";

const EPSILON = 0.5;

const EDGE_STYLE_MANUAL = {
  stroke: "#2563eb",
  strokeWidth: 1.9,
  strokeDasharray: "7 4",
} as const;

function round(value: number): number {
  return Math.round(value * 100) / 100;
}

/**
 * Combina as posicoes/tracados padrao (versionados no codigo) com os ajustes
 * feitos pelo usuario no modo edicao.
 */
function renderSourceHandle(
  edge: OperationEdge,
  handle: string | null | undefined,
  ghostNodeIds: Set<string>,
): string | undefined {
  if (ghostNodeIds.has(edge.source)) {
    return handle ?? undefined;
  }
  return toSourceHandleId(handle ?? undefined);
}

function renderTargetHandle(
  edge: OperationEdge,
  handle: string | null | undefined,
  ghostNodeIds: Set<string>,
): string | undefined {
  if (ghostNodeIds.has(edge.target)) {
    return handle ?? undefined;
  }
  return toTargetHandleId(handle ?? undefined);
}

export function mergeFlow(
  definition: FlowDefinition,
  overlay: FlowOverlay | undefined,
): { nodes: OperationNode[]; edges: OperationEdge[] } {
  const nodeOverrides = overlay?.nodes ?? {};
  const edgeOverrides = overlay?.edges ?? {};
  const ghostNodeIds = new Set(definition.nodes.filter((node) => isGhostId(node.id)).map((node) => node.id));

  const nodes = definition.nodes.map((node) => {
    const override = nodeOverrides[node.id];
    const merged: OperationNode = { ...node, data: { ...node.data } };
    if (override) {
      merged.position = {
        x: override.x ?? node.position.x,
        y: override.y ?? node.position.y,
      };
      if (override.width !== undefined) {
        merged.width = override.width;
      }
      if (override.height !== undefined) {
        merged.height = override.height;
      }
    }
    return merged;
  });

  const edges = definition.edges.map((edge) => {
    const override = edgeOverrides[edge.id];
    const waypoints: Waypoint[] = override?.waypoints ?? edge.data?.waypoints ?? [];
    const baseLabel = typeof edge.label === "string" ? edge.label : "";
    const rawSource =
      override && "sourceHandle" in override ? override.sourceHandle : edge.sourceHandle;
    const rawTarget =
      override && "targetHandle" in override ? override.targetHandle : edge.targetHandle;
    const merged: OperationEdge = applyDefaultEdgeVisuals({
      ...edge,
      sourceHandle: renderSourceHandle(edge, rawSource ?? undefined, ghostNodeIds),
      targetHandle: renderTargetHandle(edge, rawTarget ?? undefined, ghostNodeIds),
      label: override?.label !== undefined ? override.label : baseLabel,
      type: "waypoint",
      hidden: Boolean(override?.hidden),
      data: { ...edge.data, waypoints },
    });
    return merged;
  });

  for (const [edgeId, override] of Object.entries(edgeOverrides)) {
    if (!override.created) {
      continue;
    }
    const waypoints: Waypoint[] = override.waypoints ?? [];
    edges.push(
      applyDefaultEdgeVisuals({
        id: edgeId,
        source: override.created.source,
        target: override.created.target,
        sourceHandle: renderSourceHandle(
          { id: edgeId, source: override.created.source, target: override.created.target } as OperationEdge,
          override.sourceHandle ?? undefined,
          ghostNodeIds,
        ),
        targetHandle: renderTargetHandle(
          { id: edgeId, source: override.created.source, target: override.created.target } as OperationEdge,
          override.targetHandle ?? undefined,
          ghostNodeIds,
        ),
        type: "waypoint",
        hidden: Boolean(override.hidden),
        label: "Conexao manual",
        style: EDGE_STYLE_MANUAL,
        data: { waypoints },
      }),
    );
  }

  return { nodes, edges };
}

/** Extrai apenas o que difere do padrao, para manter o arquivo de ajustes pequeno. */
export function extractOverlay(
  definition: FlowDefinition,
  nodes: OperationNode[],
  edges: OperationEdge[],
): FlowOverlay {
  const nodeDefaults = new Map(definition.nodes.map((node) => [node.id, node]));
  const edgeDefaults = new Map(definition.edges.map((edge) => [edge.id, edge]));

  const nodeResult: Record<string, NodeOverride> = {};
  for (const node of nodes) {
    const base = nodeDefaults.get(node.id);
    if (!base) {
      continue;
    }
    const override: NodeOverride = {};
    if (Math.abs(node.position.x - base.position.x) > EPSILON) {
      override.x = round(node.position.x);
    }
    if (Math.abs(node.position.y - base.position.y) > EPSILON) {
      override.y = round(node.position.y);
    }
    if (node.width !== undefined && node.width !== base.width) {
      override.width = round(node.width);
    }
    if (node.height !== undefined) {
      override.height = round(node.height);
    }
    if (Object.keys(override).length > 0) {
      nodeResult[node.id] = override;
    }
  }

  const edgeResult: Record<string, EdgeOverride> = {};
  for (const edge of edges) {
    const base = edgeDefaults.get(edge.id);
    const override: EdgeOverride = {};
    const sourceHandle = toSourceHandleId(edge.sourceHandle ?? undefined) ?? null;
    const targetHandle = toTargetHandleId(edge.targetHandle ?? undefined) ?? null;
    const waypoints = (edge.data?.waypoints ?? []) as Waypoint[];
    const baseWaypoints = (base?.data?.waypoints ?? []) as Waypoint[];
    if (JSON.stringify(waypoints) !== JSON.stringify(baseWaypoints)) {
      override.waypoints = waypoints.map((point) => ({ x: round(point.x), y: round(point.y) }));
    }
    const label = typeof edge.label === "string" ? edge.label : "";
    const baseLabel = typeof base?.label === "string" ? base.label : "";
    if (label !== baseLabel) {
      override.label = label;
    }
    if (edge.hidden) {
      override.hidden = true;
    }

    if (!base) {
      override.created = { source: edge.source, target: edge.target };
      override.sourceHandle = sourceHandle;
      override.targetHandle = targetHandle;
      edgeResult[edge.id] = override;
      continue;
    }

    const baseSource = toSourceHandleId(base.sourceHandle ?? undefined) ?? null;
    const baseTarget = toTargetHandleId(base.targetHandle ?? undefined) ?? null;
    if (sourceHandle !== baseSource) {
      override.sourceHandle = sourceHandle;
    }
    if (targetHandle !== baseTarget) {
      override.targetHandle = targetHandle;
    }
    if (Object.keys(override).length > 0) {
      edgeResult[edge.id] = override;
    }
  }

  return { nodes: nodeResult, edges: edgeResult };
}

export function overlayIsEmpty(overlay: FlowOverlay | undefined): boolean {
  if (!overlay) {
    return true;
  }
  return Object.keys(overlay.nodes).length === 0 && Object.keys(overlay.edges).length === 0;
}

export function overlaysEqual(left: FlowOverlay | undefined, right: FlowOverlay | undefined): boolean {
  return JSON.stringify(left ?? {}) === JSON.stringify(right ?? {});
}

/** Uniao dos pontos de um tracado, util para calcular o rotulo da conexao. */
export function pathMidpoint(points: Waypoint[]): Waypoint {
  if (points.length === 0) {
    return { x: 0, y: 0 };
  }
  let best = { x: points[0].x, y: points[0].y };
  let bestDistance = -1;
  for (let index = 0; index < points.length - 1; index += 1) {
    const start = points[index];
    const end = points[index + 1];
    const distance = Math.hypot(end.x - start.x, end.y - start.y);
    if (distance > bestDistance) {
      bestDistance = distance;
      best = { x: (start.x + end.x) / 2, y: (start.y + end.y) / 2 };
    }
  }
  return best;
}
