import type { OnBeforeDelete, OnNodesChange } from "@xyflow/react";
import {
  Background,
  BackgroundVariant,
  Controls,
  MiniMap,
  ReactFlow,
  ReactFlowProvider,
  useReactFlow,
  useStoreApi,
} from "@xyflow/react";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import "@xyflow/react/dist/style.css";

import type {
  FlowDefinition,
  NodeKind,
  OperationData,
  OperationEdge,
  OperationNode,
} from "./flowTypes";
import { computeSnap, guidesEqual, type AlignmentGuide, type Rect as AlignmentRect } from "./flowAlignment";
import { FlowAlignmentGuides } from "./FlowAlignmentGuides";
import { FlowEditorProvider } from "./flowContext";
import { edgeTypes, nodeTypes } from "./flowRegistry";
import { FlowToolbar } from "./FlowToolbar";
import type { FlowLayoutController } from "./useFlowLayout";

const FALLBACK_NODE_WIDTH = 248;
const FALLBACK_NODE_HEIGHT = 117;

interface FlowDiagramProps {
  definition: FlowDefinition;
  controller: FlowLayoutController;
}

interface FlowSurfaceProps extends FlowDiagramProps {
  expanded: boolean;
  onToggleExpanded: () => void;
}

function minimapColor(node: { data?: unknown }): string {
  const kind = (node.data as OperationData | undefined)?.kind as NodeKind | undefined;
  if (kind === "decision") {
    return "#f59e0b";
  }
  if (kind === "warning") {
    return "#e11d48";
  }
  if (kind === "success") {
    return "#059669";
  }
  if (kind === "ghost-in" || kind === "ghost-out") {
    return "#cbd5e1";
  }
  return "#0d9488";
}

function FlowSurface({ definition, controller, expanded, onToggleExpanded }: FlowSurfaceProps) {
  const reactFlow = useReactFlow();
  const store = useStoreApi();
  const [selectedId, setSelectedId] = useState(definition.nodes[0]?.id ?? "");
  const [detailsExpanded, setDetailsExpanded] = useState(false);
  const [guides, setGuides] = useState<AlignmentGuide[]>([]);
  const guidesRef = useRef<AlignmentGuide[]>([]);
  const mountedRef = useRef(false);
  const previousLevelRef = useRef(controller.level);

  const isMap = controller.level === "map";

  const publishGuides = useCallback((next: AlignmentGuide[]) => {
    if (guidesEqual(guidesRef.current, next)) {
      return;
    }
    guidesRef.current = next;
    setGuides(next);
  }, []);

  /**
   * Guias de alinhamento e encaixe exato.
   *
   * O `applyNodeChanges` muta o objeto do no no lugar; o React Flow decide
   * reconstruir o no interno comparando a referencia do objeto, entao uma posicao
   * ajustada durante o arraste nao seria renderizada (o proprio arraste escreve a
   * posicao interna a cada quadro). Por isso o encaixe exato e aplicado ao soltar,
   * criando um objeto novo; durante o arraste apenas mostramos as guias.
   */
  const handleNodesChange = useCallback<OnNodesChange<OperationNode>>(
    (changes) => {
      const apply = isMap ? controller.onMapNodesChange : controller.onNodesChange;
      if (!controller.editing) {
        apply(changes);
        return;
      }
      const { nodeLookup } = store.getState();
      let nextGuides: AlignmentGuide[] = [];
      let dragging = false;

      for (const change of changes) {
        if (change.type !== "position" || !change.position || !change.dragging) {
          continue;
        }
        const dragged = nodeLookup.get(change.id);
        if (!dragged) {
          continue;
        }
        const others: { id: string; rect: AlignmentRect }[] = [];
        for (const [id, node] of nodeLookup) {
          if (id === change.id || node.hidden) {
            continue;
          }
          others.push({
            id,
            rect: {
              x: node.position.x,
              y: node.position.y,
              width: node.measured?.width ?? node.width ?? FALLBACK_NODE_WIDTH,
              height: node.measured?.height ?? node.height ?? FALLBACK_NODE_HEIGHT,
            },
          });
        }
        const snapped = computeSnap(
          {
            x: change.position.x,
            y: change.position.y,
            width: dragged.measured?.width ?? dragged.width ?? FALLBACK_NODE_WIDTH,
            height: dragged.measured?.height ?? dragged.height ?? FALLBACK_NODE_HEIGHT,
          },
          others,
        );
        nextGuides = snapped.guides;
        dragging = true;
      }

      if (dragging) {
        publishGuides(nextGuides);
      }
      apply(changes);
    },
    [controller, isMap, publishGuides, store],
  );

  /** Ao soltar, aplica o alinhamento exato que as guias indicaram. */
  const handleNodeDragStop = useCallback(
    (_event: unknown, node: OperationNode, draggedNodes?: OperationNode[]) => {
      // Com varios nos selecionados o encaixe de um so quebraria o conjunto.
      const singleDrag = !draggedNodes || draggedNodes.length <= 1;
      if (controller.editing && singleDrag) {
        const { nodeLookup } = store.getState();
        const dragged = nodeLookup.get(node.id);
        if (dragged) {
          const others: { id: string; rect: AlignmentRect }[] = [];
          for (const [id, other] of nodeLookup) {
            if (id === node.id || other.hidden) {
              continue;
            }
            others.push({
              id,
              rect: {
                x: other.position.x,
                y: other.position.y,
                width: other.measured?.width ?? other.width ?? FALLBACK_NODE_WIDTH,
                height: other.measured?.height ?? other.height ?? FALLBACK_NODE_HEIGHT,
              },
            });
          }
          const snapped = computeSnap(
            {
              x: node.position.x,
              y: node.position.y,
              width: dragged.measured?.width ?? dragged.width ?? FALLBACK_NODE_WIDTH,
              height: dragged.measured?.height ?? dragged.height ?? FALLBACK_NODE_HEIGHT,
            },
            others,
          );
          if (snapped.position.x !== node.position.x || snapped.position.y !== node.position.y) {
            controller.setNodePosition(node.id, snapped.position, isMap ? "map" : "flow");
          }
        }
      }
      controller.commitHistory();
      publishGuides([]);
    },
    [controller, isMap, publishGuides, store],
  );

  const flowView = useMemo(
    () => ({ nodes: controller.visibleNodes, edges: controller.visibleEdges }),
    [controller.visibleEdges, controller.visibleNodes],
  );

  // Reenquadra o diagrama quando o tamanho disponivel ou o nivel muda.
  useEffect(() => {
    if (!mountedRef.current) {
      mountedRef.current = true;
      previousLevelRef.current = controller.level;
      return;
    }
    const levelChanged = previousLevelRef.current !== controller.level;
    previousLevelRef.current = controller.level;
    const timer = window.setTimeout(
      () => {
        void reactFlow.fitView({
          padding: isMap ? 0.12 : 0.08,
          minZoom: 0.1,
          maxZoom: isMap ? 1 : expanded ? 1 : 0.85,
          duration: levelChanged ? 0 : 240,
        });
      },
      levelChanged ? 200 : 160,
    );
    return () => window.clearTimeout(timer);
  }, [controller.level, controller.activePhaseId, expanded, isMap, reactFlow]);

  const selectedNode = useMemo(() => {
    const pool = isMap ? controller.mapNodes : controller.nodes;
    return pool.find((node) => node.id === selectedId) ?? pool.find((node) => !node.data.synthetic);
  }, [controller.mapNodes, controller.nodes, isMap, selectedId]);

  const editorApi = useMemo(
    () => ({
      editing: controller.editing,
      setEdgeWaypoints: controller.setEdgeWaypoints,
      commitHistory: controller.commitHistory,
      activePhaseId: controller.activePhaseId,
      focusPhase: controller.focusPhase,
    }),
    [controller.activePhaseId, controller.commitHistory, controller.editing, controller.focusPhase, controller.setEdgeWaypoints],
  );

  const handleBeforeDelete = useCallback<OnBeforeDelete<OperationNode, OperationEdge>>(
    // Os nos carregam a documentacao do fluxo: nunca sao removidos pelo usuario.
    async ({ edges }) => ({ nodes: [], edges }),
    [],
  );

  return (
    <FlowEditorProvider value={editorApi}>
      <div
        className={
          expanded
            ? "fixed inset-0 z-50 flex flex-col gap-2 bg-shell p-3"
            : "relative grid gap-3 lg:h-[min(74vh,740px)] lg:min-h-[420px] lg:grid-cols-[minmax(0,1fr)_minmax(270px,310px)]"
        }
      >
        <section
          className={`relative flex min-w-0 flex-col overflow-hidden rounded-xl border border-line bg-white shadow-sm ${
            expanded ? "min-h-0 flex-1" : "h-[42vh] min-h-[320px] lg:h-full lg:min-h-0"
          }`}
        >
          <FlowToolbar
            controller={controller}
            definition={definition}
            expanded={expanded}
            onToggleExpanded={onToggleExpanded}
          />
          <div className="min-h-0 flex-1">
            <ReactFlow
              key={isMap ? "map" : "flow"}
              nodes={flowView.nodes}
              edges={flowView.edges}
              nodeTypes={nodeTypes}
              edgeTypes={edgeTypes}
              fitView
              fitViewOptions={{ padding: isMap ? 0.12 : 0.08, minZoom: 0.15, maxZoom: isMap ? 1 : 0.85 }}
              minZoom={0.1}
              maxZoom={2}
              nodesDraggable={controller.editing}
              nodesConnectable={controller.editing && !isMap}
              edgesReconnectable={controller.editing && !isMap}
              elementsSelectable
              panOnScroll
              zoomOnDoubleClick={false}
              snapToGrid={controller.editing}
              snapGrid={[10, 10]}
              deleteKeyCode={controller.editing && !isMap ? ["Backspace", "Delete"] : null}
              onNodesChange={handleNodesChange}
              onEdgesChange={isMap ? undefined : controller.onEdgesChange}
              onConnect={controller.onConnect}
              onReconnect={controller.onReconnect}
              onNodeDragStop={handleNodeDragStop}
              onBeforeDelete={handleBeforeDelete}
              onNodeClick={(_, node) => {
                if (node.data.synthetic) {
                  return;
                }
                setSelectedId(node.id);
                setDetailsExpanded(true);
              }}
              proOptions={{ hideAttribution: false }}
            >
              <Background variant={BackgroundVariant.Dots} gap={20} size={1} color="#dbe4e8" />
              <MiniMap pannable zoomable nodeColor={minimapColor} maskColor="rgba(241, 245, 249, 0.72)" />
              <Controls showInteractive={false} />
              <FlowAlignmentGuides guides={guides} />
            </ReactFlow>
          </div>
        </section>

        {selectedNode ? (
          <section
            className={`absolute z-10 rounded-xl border border-line bg-white/95 shadow-lg backdrop-blur-sm ${
              expanded
                ? "bottom-3 right-3 max-h-[72%] w-[330px] overflow-y-auto p-4"
                : `bottom-2 left-2 right-2 p-3 lg:static lg:max-h-full lg:min-h-0 lg:overflow-y-auto lg:rounded-xl lg:bg-panel lg:p-4 lg:shadow-sm lg:backdrop-blur-none ${
                    detailsExpanded ? "max-h-[43%] overflow-y-auto" : "max-h-11 overflow-hidden"
                  }`
            }`}
            aria-live="polite"
            aria-label={`Detalhes da etapa: ${selectedNode.data.title}`}
          >
            <div className="flex items-start justify-between gap-2">
              <div className="min-w-0">
                <p className="hidden text-[10px] font-bold uppercase tracking-[0.16em] text-accent lg:block">
                  {selectedNode.data.eyebrow}
                </p>
                <h3 className="mt-0.5 text-sm font-semibold leading-snug text-ink lg:mt-1">{selectedNode.data.title}</h3>
                <p className="mt-1 hidden text-xs leading-relaxed text-muted lg:block">{selectedNode.data.summary}</p>
              </div>
              <span className="hidden shrink-0 rounded-full border border-line bg-white px-2 py-1 text-[9px] font-semibold uppercase tracking-wide text-slate-500 lg:inline-flex">
                {selectedNode.data.kind === "decision"
                  ? "Decisao"
                  : selectedNode.data.kind === "warning"
                    ? "Excecao"
                    : "Operacao"}
              </span>
              {!expanded ? (
                <button
                  type="button"
                  className="shrink-0 rounded-full border border-line bg-white px-2.5 py-1 text-[10px] font-semibold text-accent lg:hidden"
                  aria-expanded={detailsExpanded}
                  onClick={() => setDetailsExpanded((value) => !value)}
                >
                  {detailsExpanded ? "Recolher" : "Detalhes"}
                </button>
              ) : null}
            </div>
            <p className={`mt-1 hidden text-xs leading-relaxed text-muted ${detailsExpanded ? "max-lg:block" : ""}`}>
              {selectedNode.data.summary}
            </p>
            <ul className={`mt-3 grid gap-2 ${detailsExpanded || expanded ? "max-lg:block" : "max-lg:hidden"}`}>
              {selectedNode.data.details.map((detail) => (
                <li
                  key={detail}
                  className="rounded-lg border border-line bg-white px-3 py-2 text-[11px] leading-relaxed text-slate-700"
                >
                  {detail}
                </li>
              ))}
            </ul>
            {selectedNode.data.source ? (
              <p
                className={`mt-3 break-words rounded-lg bg-slate-900 px-3 py-2 font-mono text-[9px] leading-relaxed text-slate-100 ${
                  detailsExpanded || expanded ? "max-lg:block" : "max-lg:hidden"
                }`}
              >
                {selectedNode.data.source}
              </p>
            ) : null}
          </section>
        ) : null}
      </div>
    </FlowEditorProvider>
  );
}

export function FlowDiagram({ definition, controller }: FlowDiagramProps) {
  const [expanded, setExpanded] = useState(false);
  const toggleExpanded = useCallback(() => setExpanded((value) => !value), []);

  return (
    <ReactFlowProvider>
      <FlowSurface
        definition={definition}
        controller={controller}
        expanded={expanded}
        onToggleExpanded={toggleExpanded}
      />
    </ReactFlowProvider>
  );
}




