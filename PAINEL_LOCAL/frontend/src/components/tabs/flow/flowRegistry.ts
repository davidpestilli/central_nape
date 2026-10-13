import type { EdgeTypes, NodeTypes } from "@xyflow/react";

import { OperationNodeView } from "./OperationNodeView";
import { PhaseNodeView } from "./PhaseNodeView";
import { WaypointEdge } from "./WaypointEdge";

/** Precisam ser estaveis: o React Flow avisa (e remonta nos) se mudarem a cada render. */
export const nodeTypes: NodeTypes = { operation: OperationNodeView, phase: PhaseNodeView };
export const edgeTypes: EdgeTypes = { waypoint: WaypointEdge };
