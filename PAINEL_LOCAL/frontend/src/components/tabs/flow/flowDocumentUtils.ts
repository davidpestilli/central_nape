import { flowDefinitions } from "./flowDefaults";
import type { FlowDefinition, FlowId, OperationEdge, OperationNode } from "./flowTypes";

const FALLBACK_VERSION = "2026-10-07_6951eeb";

export function storedDefinitionToFlowDefinition(
  stored: Record<string, unknown> | null | undefined,
  flowKey: FlowId,
): FlowDefinition | null {
  if (!stored || typeof stored !== "object") {
    return null;
  }
  const nodes = stored.nodes;
  const edges = stored.edges;
  const phases = stored.phases;
  if (!Array.isArray(nodes) || !Array.isArray(edges) || !Array.isArray(phases)) {
    return null;
  }
  return {
    id: flowKey,
    label: String(stored.label ?? flowKey),
    title: String(stored.title ?? ""),
    subtitle: String(stored.subtitle ?? ""),
    phases: phases as FlowDefinition["phases"],
    nodes: nodes as OperationNode[],
    edges: edges as OperationEdge[],
  };
}

export function offlineFallbackDefinition(versionId: string, flowKey: FlowId): FlowDefinition | null {
  if (versionId !== FALLBACK_VERSION) {
    return null;
  }
  return flowDefinitions[flowKey] ?? null;
}
