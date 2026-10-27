import { applyDefaultEdgeVisuals } from "./flowEdgeStyle";
import { sourceHandleForSide, targetHandleForSide } from "./flowHandles";
import {
  addEdge,
  reconnectEdge,
  useEdgesState,
  useNodesState,
  type Connection,
  type EdgeChange,
  type OnEdgesChange,
  type OnNodesChange,
} from "@xyflow/react";
import { useCallback, useEffect, useMemo, useRef, useState } from "react";

import { fetchFlowDocumentLayout, saveFlowDocumentLayout } from "../../../api";
import { extractOverlay, mergeFlow, overlaysEqual } from "./flowLayout";
import { computeLaneY } from "./flowLanes";
import { buildPhaseMap, buildSentinelBlueprint } from "./flowPhaseView";
import {
  EMPTY_OVERLAY,
  GHOST_EDGE_ID_PREFIX,
  isGhostEdgeId,
  isGhostId,
  type FlowDefinition,
  type FlowId,
  type FlowOverlay,
  type HandleSide,
  type OperationEdge,
  type OperationNode,
  type ViewLevel,
  type Waypoint,
} from "./flowTypes";

const DRAFT_PREFIX = "nape.fluxo.draft";
const HISTORY_LIMIT = 40;
const DRAFT_DEBOUNCE_MS = 400;

export interface FlowDocumentKey {
  versionId: string;
  flowKey: FlowId;
}

export type FlowSaveState = "idle" | "saving" | "saved" | "error" | "offline";

interface HistoryState {
  items: FlowOverlay[];
  index: number;
}

interface Blueprint {
  nodes: OperationNode[];
  edges: OperationEdge[];
}

export interface FlowLayoutController {
  nodes: OperationNode[];
  edges: OperationEdge[];
  /** O que o diagrama desenha no nivel e na fase em foco. */
  visibleNodes: OperationNode[];
  visibleEdges: OperationEdge[];
  onNodesChange: OnNodesChange<OperationNode>;
  onEdgesChange: OnEdgesChange<OperationEdge>;
  onConnect: (connection: Connection) => void;
  onReconnect: (edge: OperationEdge, connection: Connection) => void;
  selectedEdgeId: string | null;
  selectEdge: (edgeId: string | null) => void;
  setEdgeLabel: (edgeId: string, label: string) => void;
  /** Escolhe o lado da origem ou do destino da conexao selecionada. */
  setEdgeSide: (edgeId: string, side: HandleSide, end: "source" | "target") => void;
  mapNodes: OperationNode[];
  mapEdges: OperationEdge[];
  onMapNodesChange: OnNodesChange<OperationNode>;
  level: ViewLevel;
  setLevel: (level: ViewLevel) => void;
  activePhaseId: string;
  focusPhase: (phaseId: string) => void;
  editing: boolean;
  setEditing: (value: boolean) => void;
  saveState: FlowSaveState;
  modified: boolean;
  hiddenEdgeCount: number;
  canUndo: boolean;
  canRedo: boolean;
  undo: () => void;
  redo: () => void;
  resetLayout: () => void;
  restoreHiddenEdges: () => void;
  exportLayout: () => void;
  importLayout: (file: File) => Promise<string>;
  setEdgeWaypoints: (edgeId: string, waypoints: Waypoint[]) => void;
  /**
   * Aplica a posicao exata vinda do encaixe de alinhamento.
   *
   * Precisa criar um objeto de no NOVO: o `applyNodeChanges` muta o objeto no
   * lugar, e o React Flow compara a referencia (`checkEquality`) para decidir se
   * reconstroi o no interno. Sem identidade nova, a posicao ajustada entra no
   * estado mas nao chega a ser renderizada.
   */
  setNodePosition: (nodeId: string, position: { x: number; y: number }, source: "flow" | "map") => void;
  commitHistory: () => void;
  updatedAt: string;
  dirty: boolean;
  saveLayout: () => Promise<void>;
  discardDraft: () => void;
  revision: number;
}

/**
 * Normaliza o que veio do arquivo/cache.
 *
 * `ghosts` e `ghostEdges` eram o formato antigo, de quando os sentinelas eram
 * recalculados a cada render. Eles sao descartados: os ids antigos nao diziam a
 * qual fase o sentinela pertencia (`ghost-in-f7` serve a mais de uma fase), entao
 * nao ha como converte-los sem risco de aplicar o ajuste no lugar errado.
 */
function normalizeOverlay(value: unknown): FlowOverlay {
  if (!value || typeof value !== "object") {
    return { nodes: {}, edges: {}, mapNodes: {} };
  }
  const candidate = value as Partial<FlowOverlay>;
  return {
    nodes: candidate.nodes && typeof candidate.nodes === "object" ? candidate.nodes : {},
    edges: candidate.edges && typeof candidate.edges === "object" ? candidate.edges : {},
    mapNodes: candidate.mapNodes && typeof candidate.mapNodes === "object" ? candidate.mapNodes : {},
  };
}

/**
 * Converte ajustes do formato antigo (`ghosts` / `ghostEdges`) para o atual.
 *
 * Os ids antigos nao diziam a qual fase o sentinela pertencia. Quando o padrao
 * atual permite identificar sem ambiguidade (um unico candidato), o ajuste e
 * aproveitado; quando nao permite, e descartado em vez de aplicado no lugar
 * errado.
 */
function draftStorageKey(key: FlowDocumentKey): string {
  return `${DRAFT_PREFIX}.${key.versionId}.${key.flowKey}`;
}

function readDraft(key: FlowDocumentKey | null): FlowOverlay | undefined {
  if (!key) {
    return undefined;
  }
  try {
    const raw = window.localStorage.getItem(draftStorageKey(key));
    if (!raw) {
      return undefined;
    }
    return normalizeOverlay(JSON.parse(raw));
  } catch {
    return undefined;
  }
}

function writeDraft(key: FlowDocumentKey | null, overlay: FlowOverlay): void {
  if (!key) {
    return;
  }
  try {
    window.localStorage.setItem(draftStorageKey(key), JSON.stringify(overlay));
  } catch {
    /* rascunho local indisponivel */
  }
}

function clearDraft(key: FlowDocumentKey | null): void {
  if (!key) {
    return;
  }
  try {
    window.localStorage.removeItem(draftStorageKey(key));
  } catch {
    /* ignora */
  }
}

/** Definicao completa: etapas do codigo mais os sentinelas de todas as fases. */
function withSentinels(definition: FlowDefinition, blueprint: Blueprint): FlowDefinition {
  return {
    ...definition,
    nodes: [...definition.nodes, ...blueprint.nodes],
    edges: [...definition.edges, ...blueprint.edges],
  };
}

/**
 * Acrescenta e remove os itens sinteticos para casar com o padrao atual,
 * PRESERVANDO o objeto dos que ja existiam.
 *
 * Preservar a identidade e o ponto central: um objeto novo a cada render faz o
 * React Flow remedir o no e reposicionar o que o usuario ajustou. E o que
 * acontecia quando os sentinelas eram recalculados a cada render.
 */
function reconcile<T extends { id: string }>(
  current: T[],
  blueprint: T[],
  isSynthetic: (id: string) => boolean,
  refresh?: (existing: T, next: T) => T,
): T[] | null {
  const kept = current.filter((item) => !isSynthetic(item.id));
  const existing = new Map(current.filter((item) => isSynthetic(item.id)).map((item) => [item.id, item]));
  const next = [
    ...kept,
    ...blueprint.map((item) => {
      const previous = existing.get(item.id);
      if (!previous) {
        return item;
      }
      return refresh ? refresh(previous, item) : previous;
    }),
  ];
  const same = next.length === current.length && next.every((item, index) => item === current[index]);
  return same ? null : next;
}

export function useFlowLayout(definition: FlowDefinition, documentKey: FlowDocumentKey | null): FlowLayoutController {
  const flowId = definition.id;

  // Padrao inicial (sem estado ainda): necessario para montar o primeiro render.
  const initialBlueprint = useMemo(
    () => buildSentinelBlueprint(definition, definition.nodes, definition.edges),
    [definition],
  );
  const cachedOverlay = useMemo(() => readDraft(documentKey) ?? EMPTY_OVERLAY, [documentKey]);
  const initialFull = useMemo(() => withSentinels(definition, initialBlueprint), [definition, initialBlueprint]);
  const initial = useMemo(() => mergeFlow(initialFull, cachedOverlay), [initialFull, cachedOverlay]);
  const initialMap = useMemo(
    () => buildPhaseMap(definition, cachedOverlay.mapNodes ?? {}),
    [definition, cachedOverlay],
  );
  const mapDefaults = useMemo(() => buildPhaseMap(definition, {}), [definition]);

  const [nodes, setNodes, applyNodeChanges] = useNodesState<OperationNode>(initial.nodes);
  const [edges, setEdges, applyEdgeChanges] = useEdgesState<OperationEdge>(initial.edges);
  const [mapNodeState, setMapNodes, applyMapNodeChanges] = useNodesState<OperationNode>(initialMap.nodes);
  const [mapEdges, setMapEdges] = useState<OperationEdge[]>(initialMap.edges);
  const [level, setLevel] = useState<ViewLevel>("map");
  const [activePhaseId, setActivePhaseId] = useState(definition.phases[0]?.id ?? "");
  const [editing, setEditing] = useState(false);
  const [saveState, setSaveState] = useState<FlowSaveState>("idle");
  const [updatedAt, setUpdatedAt] = useState("");
  const [revision, setRevision] = useState(1);
  const [selectedEdgeId, setSelectedEdgeId] = useState<string | null>(null);
  const [history, setHistory] = useState<HistoryState>({ items: [cachedOverlay], index: 0 });

  const nodesRef = useRef(nodes);
  const edgesRef = useRef(edges);
  useEffect(() => {
    nodesRef.current = nodes;
  }, [nodes]);
  useEffect(() => {
    edgesRef.current = edges;
  }, [edges]);

  const mapNodeOverrides = useMemo(
    () =>
      extractOverlay(
        { ...definition, nodes: mapDefaults.nodes, edges: mapDefaults.edges },
        mapNodeState,
        mapDefaults.edges,
      ).nodes,
    [definition, mapDefaults, mapNodeState],
  );

  /**
   * Padrao dos sentinelas, montado a partir do fluxo REAL.
   *
   * As conexoes pontilhadas ficam de fora de proposito: se entrassem, o padrao
   * dependeria do resultado dele mesmo. Como consequencia, ocultar uma conexao
   * real (ou criar uma nova entre fases) acrescenta e remove o sentinela
   * correspondente de forma automatica.
   */
  const sentinelBlueprint = useMemo(
    () =>
      buildSentinelBlueprint(
        definition,
        nodes.filter((node) => !isGhostId(node.id)),
        edges.filter((edge) => !isGhostEdgeId(edge.id)),
      ),
    [definition, edges, nodes],
  );
  const fullDefinition = useMemo(
    () => withSentinels(definition, sentinelBlueprint),
    [definition, sentinelBlueprint],
  );

  /** Texto padrao das conexoes pontilhadas: herdado da conexao real. */
  const sentinelLabelsRef = useRef<Record<string, string>>({});

  useEffect(() => {
    const previousLabels = sentinelLabelsRef.current;
    const nextLabels: Record<string, string> = {};
    for (const edge of sentinelBlueprint.edges) {
      nextLabels[edge.id] = typeof edge.label === "string" ? edge.label : "";
    }
    sentinelLabelsRef.current = nextLabels;

    setNodes((current) => reconcile(current, sentinelBlueprint.nodes, isGhostId) ?? current);
    setEdges((current) => {
      const reconciled = reconcile(current, sentinelBlueprint.edges, isGhostEdgeId, (existing, next) => {
        const previousDefault = previousLabels[next.id];
        const currentLabel = typeof existing.label === "string" ? existing.label : "";
        const nextLabel = typeof next.label === "string" ? next.label : "";
        // Acompanha a conexao real enquanto o usuario nao escrever um texto proprio.
        if (previousDefault !== undefined && currentLabel === previousDefault && currentLabel !== nextLabel) {
          return { ...existing, label: nextLabel };
        }
        return existing;
      });
      return reconciled ?? current;
    });
  }, [sentinelBlueprint, setEdges, setNodes]);

  /** Conexoes do sub-fluxo em foco, sem os ajustes de posicao (que sao do no). */
  const visibleNodes = useMemo(() => {
    if (level === "map") {
      return mapNodeState;
    }
    if (level === "phase") {
      return nodes.filter((node) => node.data.phaseId === activePhaseId);
    }
    return nodes.filter((node) => !isGhostId(node.id));
  }, [activePhaseId, level, mapNodeState, nodes]);

  const visibleEdges = useMemo(() => {
    if (level === "map") {
      return mapEdges;
    }
    if (level === "phase") {
      const ownIds = new Set(
        nodes
          .filter((node) => !isGhostId(node.id) && node.data.phaseId === activePhaseId)
          .map((node) => node.id),
      );
      return edges.filter((edge) => {
        if (edge.hidden) {
          return false;
        }
        if (isGhostEdgeId(edge.id)) {
          return edge.data?.phaseId === activePhaseId;
        }
        return ownIds.has(edge.source) && ownIds.has(edge.target);
      });
    }
    return edges.filter((edge) => !isGhostEdgeId(edge.id));
  }, [activePhaseId, edges, level, mapEdges, nodes]);

  /**
   * O que o diagrama recebe: as conexoes visiveis com a altura do degrau ja
   * resolvida, para que degraus vizinhos fiquem na mesma linha.
   */
  const renderedEdges = useMemo(() => {
    if (level === "map") {
      return visibleEdges;
    }
    const lanes = computeLaneY(nodes, visibleEdges);
    if (Object.keys(lanes).length === 0) {
      return visibleEdges;
    }
    return visibleEdges.map((edge) => {
      const withLane =
        lanes[edge.id] === undefined ? edge : { ...edge, data: { ...edge.data, laneY: lanes[edge.id] } };
      return withLane.markerEnd ? withLane : applyDefaultEdgeVisuals(withLane);
    });
  }, [level, nodes, visibleEdges]);

  const overlay = useMemo<FlowOverlay>(() => {
    const extracted = extractOverlay(fullDefinition, nodes, edges);
    return { nodes: extracted.nodes, edges: extracted.edges, mapNodes: mapNodeOverrides };
  }, [edges, fullDefinition, mapNodeOverrides, nodes]);

  const overlayRef = useRef(overlay);
  const savedRef = useRef<FlowOverlay>(EMPTY_OVERLAY);
  const hydratedRef = useRef(false);
  const revisionRef = useRef(1);

  useEffect(() => {
    overlayRef.current = overlay;
  }, [overlay]);

  const applyOverlay = useCallback(
    (next: FlowOverlay) => {
      const merged = mergeFlow(fullDefinition, next);
      const mapped = buildPhaseMap(definition, next.mapNodes ?? {});
      setNodes(merged.nodes);
      setEdges(merged.edges);
      setMapNodes(mapped.nodes);
      setMapEdges(mapped.edges);
      setSelectedEdgeId(null);
      setHistory({ items: [next], index: 0 });
    },
    [definition, fullDefinition, setEdges, setMapNodes, setNodes],
  );

  const saveLayout = useCallback(async () => {
    if (!documentKey) {
      return;
    }
    const next = overlayRef.current;
    setSaveState("saving");
    try {
      const result = await saveFlowDocumentLayout(
        documentKey.versionId,
        documentKey.flowKey,
        revisionRef.current,
        next as unknown as Record<string, unknown>,
      );
      if (result.conflict && result.document) {
        const remote = normalizeOverlay(result.document.layout);
        savedRef.current = remote;
        revisionRef.current = result.document.revision;
        setRevision(result.document.revision);
        applyOverlay(remote);
        clearDraft(documentKey);
        setSaveState("error");
        return;
      }
      if (!result.ok) {
        setSaveState("error");
        return;
      }
      savedRef.current = next;
      if (typeof result.revision === "number") {
        revisionRef.current = result.revision;
        setRevision(result.revision);
      }
      setUpdatedAt(result.updatedAt ?? new Date().toISOString());
      clearDraft(documentKey);
      setSaveState("saved");
    } catch {
      setSaveState("error");
    }
  }, [applyOverlay, documentKey]);

  const discardDraft = useCallback(() => {
    clearDraft(documentKey);
    applyOverlay(savedRef.current);
    setSaveState("idle");
  }, [applyOverlay, documentKey]);

  useEffect(() => {
    hydratedRef.current = false;
    savedRef.current = EMPTY_OVERLAY;
    setSaveState("idle");
    setUpdatedAt("");
    revisionRef.current = 1;
    setRevision(1);
  }, [documentKey?.versionId, documentKey?.flowKey, definition.id]);

  useEffect(() => {
    if (!documentKey) {
      hydratedRef.current = true;
      applyOverlay(EMPTY_OVERLAY);
      return;
    }
    let active = true;
    void (async () => {
      try {
        const state = await fetchFlowDocumentLayout(documentKey.versionId, documentKey.flowKey);
        if (!active) {
          return;
        }
        const serverOverlay = normalizeOverlay(state.layout);
        const draft = readDraft(documentKey);
        savedRef.current = serverOverlay;
        revisionRef.current = state.revision;
        setRevision(state.revision);
        setUpdatedAt(state.updatedAt ?? "");
        hydratedRef.current = true;

        let overlayToApply = serverOverlay;
        if (draft && !overlaysEqual(draft, serverOverlay)) {
          const restore = window.confirm(
            "Existem alteracoes de layout nao salvas neste navegador. Restaurar o rascunho local?",
          );
          if (restore) {
            overlayToApply = draft;
          } else {
            clearDraft(documentKey);
          }
        }
        if (!overlaysEqual(overlayToApply, cachedOverlay) || !overlaysEqual(overlayToApply, EMPTY_OVERLAY)) {
          applyOverlay(overlayToApply);
        } else if (!overlaysEqual(serverOverlay, cachedOverlay)) {
          applyOverlay(serverOverlay);
        }
        setSaveState("idle");
      } catch {
        if (active) {
          hydratedRef.current = true;
          setSaveState("offline");
          if (!overlaysEqual(cachedOverlay, EMPTY_OVERLAY)) {
            applyOverlay(cachedOverlay);
          }
        }
      }
    })();
    return () => {
      active = false;
    };
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [documentKey?.versionId, documentKey?.flowKey, definition.id]);

  useEffect(() => {
    if (!hydratedRef.current || !documentKey) {
      return;
    }
    if (overlaysEqual(overlay, savedRef.current)) {
      clearDraft(documentKey);
      return;
    }
    const timer = window.setTimeout(() => {
      writeDraft(documentKey, overlay);
    }, DRAFT_DEBOUNCE_MS);
    return () => window.clearTimeout(timer);
  }, [documentKey, overlay]);

  const dirty = useMemo(() => !overlaysEqual(overlay, savedRef.current), [overlay]);

  useEffect(() => {
    const warn = (event: BeforeUnloadEvent) => {
      if (!dirty) {
        return;
      }
      event.preventDefault();
      event.returnValue = "";
    };
    window.addEventListener("beforeunload", warn);
    return () => window.removeEventListener("beforeunload", warn);
  }, [dirty]);

  const commitHistory = useCallback(() => {
    window.setTimeout(() => {
      const snapshot = overlayRef.current;
      setHistory((current) => {
        if (overlaysEqual(current.items[current.index], snapshot)) {
          return current;
        }
        const items = [...current.items.slice(0, current.index + 1), snapshot].slice(-HISTORY_LIMIT);
        return { items, index: items.length - 1 };
      });
    }, 0);
  }, []);

  const undo = useCallback(() => {
    setHistory((current) => {
      if (current.index <= 0) {
        return current;
      }
      const index = current.index - 1;
      applyOverlay(current.items[index]);
      return { ...current, index };
    });
  }, [applyOverlay]);

  const redo = useCallback(() => {
    setHistory((current) => {
      if (current.index >= current.items.length - 1) {
        return current;
      }
      const index = current.index + 1;
      applyOverlay(current.items[index]);
      return { ...current, index };
    });
  }, [applyOverlay]);

  const setEdgeWaypoints = useCallback(
    (edgeId: string, waypoints: Waypoint[]) => {
      setEdges((current) =>
        current.map((edge) =>
          edge.id === edgeId ? { ...edge, selected: true, data: { ...edge.data, waypoints } } : edge,
        ),
      );
    },
    [setEdges],
  );

  const setNodePosition = useCallback(
    (nodeId: string, position: { x: number; y: number }, source: "flow" | "map") => {
      const setter = source === "map" ? setMapNodes : setNodes;
      setter((current) =>
        current.map((node) => (node.id === nodeId ? { ...node, position: { ...position } } : node)),
      );
    },
    [setMapNodes, setNodes],
  );

  const setEdgeLabel = useCallback(
    (edgeId: string, label: string) => {
      setEdges((current) => current.map((edge) => (edge.id === edgeId ? { ...edge, label } : edge)));
      commitHistory();
    },
    [commitHistory, setEdges],
  );

  const selectEdge = useCallback(
    (edgeId: string | null) => {
      setSelectedEdgeId(edgeId);
      setEdges((current) => current.map((edge) => ({ ...edge, selected: edge.id === edgeId })));
    },
    [setEdges],
  );

  const handleForSide = useCallback((nodeId: string, side: HandleSide, end: "source" | "target") => {
    if (isGhostId(nodeId)) {
      return side;
    }
    return end === "source" ? sourceHandleForSide(side) : targetHandleForSide(side);
  }, []);

  const realEdgeIdFromGhost = useCallback((ghostEdgeId: string, ownerPhaseId?: string) => {
    if (!ownerPhaseId) {
      return null;
    }
    const prefix = `${GHOST_EDGE_ID_PREFIX}${ownerPhaseId}-`;
    if (!ghostEdgeId.startsWith(prefix)) {
      return null;
    }
    return ghostEdgeId.slice(prefix.length);
  }, []);

  /**
   * Escolhe o lado da origem ou do destino (nos reais usam *-in/*-out; sentinelas
   * usam ids simples). Conexoes pontilhadas espelham o handle da etapa real.
   */
  const setEdgeSide = useCallback(
    (edgeId: string, side: HandleSide, end: "source" | "target") => {
      setEdges((current) => {
        const selected = current.find((edge) => edge.id === edgeId);
        if (!selected) {
          return current;
        }
        const nodeId = end === "source" ? selected.source : selected.target;
        const handle = handleForSide(nodeId, side, end);
        const pairedRealId =
          isGhostEdgeId(edgeId) ? realEdgeIdFromGhost(edgeId, selected.data?.phaseId as string | undefined) : null;

        return current.map((edge) => {
          if (edge.id === edgeId) {
            return end === "source" ? { ...edge, sourceHandle: handle } : { ...edge, targetHandle: handle };
          }
          if (pairedRealId && edge.id === pairedRealId && !isGhostEdgeId(edge.id)) {
            return end === "source" ? { ...edge, sourceHandle: handle } : { ...edge, targetHandle: handle };
          }
          return edge;
        });
      });
      commitHistory();
    },
    [commitHistory, handleForSide, realEdgeIdFromGhost, setEdges],
  );

  // Remover uma conexao no modo edicao apenas a oculta: o padrao continua no codigo
  // e o usuario pode restaurar depois.
  const onEdgesChange = useCallback<OnEdgesChange<OperationEdge>>(
    (changes: EdgeChange<OperationEdge>[]) => {
      const selectChanges = changes.filter((change) => change.type === "select");
      for (const change of selectChanges) {
        if (change.selected) {
          setSelectedEdgeId(change.id);
        } else {
          setSelectedEdgeId((current) => (current === change.id ? null : current));
        }
      }
      const removals = changes.filter((change) => change.type === "remove");
      const rest = changes.filter((change) => change.type !== "remove");
      if (removals.length > 0) {
        const ids = new Set(removals.map((change) => change.id));
        setEdges((current) =>
          current.map((edge) => (ids.has(edge.id) ? { ...edge, hidden: true, selected: false } : edge)),
        );
        setSelectedEdgeId((current) => (current && ids.has(current) ? null : current));
        commitHistory();
      }
      if (rest.length > 0) {
        applyEdgeChanges(rest);
      }
    },
    [applyEdgeChanges, commitHistory, setEdges],
  );

  const onNodesChange = useCallback<OnNodesChange<OperationNode>>(
    (changes) => {
      applyNodeChanges(changes);
    },
    [applyNodeChanges],
  );

  const onMapNodesChange = useCallback<OnNodesChange<OperationNode>>(
    (changes) => {
      applyMapNodeChanges(changes);
    },
    [applyMapNodeChanges],
  );

  const onConnect = useCallback(
    (connection: Connection) => {
      const id = `manual-${Date.now().toString(36)}`;
      setEdges((current) =>
        addEdge<OperationEdge>(
          applyDefaultEdgeVisuals({
            ...connection,
            id,
            type: "waypoint",
            label: "Conexao manual",
            style: { stroke: "#2563eb", strokeWidth: 1.9, strokeDasharray: "7 4" },
            data: { waypoints: [] },
          }),
          current,
        ),
      );
      commitHistory();
    },
    [commitHistory, setEdges],
  );

  const onReconnect = useCallback(
    (edge: OperationEdge, connection: Connection) => {
      if (isGhostEdgeId(edge.id)) {
        // Conexao pontilhada: so o LADO onde ela encosta pode mudar. Trocar de no
        // mudaria o fluxo real, o que nao cabe nesta visao.
        if (edge.source !== connection.source || edge.target !== connection.target) {
          return;
        }
      }
      // `shouldReplaceId: false` e essencial: por padrao o `reconnectEdge` DESCARTA
      // a conexao antiga e cria outra com id novo. Com o id trocando, o ajuste
      // gravado deixa de casar com a conexao (e a pontilhada some, virando uma
      // conexao manual).
      setEdges((current) => reconnectEdge(edge, connection, current, { shouldReplaceId: false }));
      commitHistory();
    },
    [commitHistory, setEdges],
  );

  const resetLayout = useCallback(() => {
    applyOverlay(EMPTY_OVERLAY);
    writeDraft(documentKey, EMPTY_OVERLAY);
    setSaveState("idle");
  }, [applyOverlay, documentKey]);

  const restoreHiddenEdges = useCallback(() => {
    setEdges((current) => current.map((edge) => (edge.hidden ? { ...edge, hidden: false } : edge)));
    commitHistory();
  }, [commitHistory, setEdges]);

  const exportLayout = useCallback(() => {
    const payload = {
      version: 1,
      updatedAt: new Date().toISOString(),
      flows: { [flowId]: overlayRef.current },
    };
    const blob = new Blob([`${JSON.stringify(payload, null, 2)}\n`], { type: "application/json" });
    const url = URL.createObjectURL(blob);
    const anchor = document.createElement("a");
    anchor.href = url;
    anchor.download = `layout-fluxo-${flowId}.json`;
    document.body.appendChild(anchor);
    anchor.click();
    document.body.removeChild(anchor);
    URL.revokeObjectURL(url);
  }, [flowId]);

  const importLayout = useCallback(
    async (file: File) => {
      const text = await file.text();
      const parsed = JSON.parse(text) as { flows?: Record<string, unknown> } & Record<string, unknown>;
      const source = parsed.flows && typeof parsed.flows === "object" ? parsed.flows[flowId] : parsed;
      const next = normalizeOverlay(source);
      applyOverlay(next);
      writeDraft(documentKey, next);
      return "Layout importado (nao salvo no servidor).";
    },
    [applyOverlay, documentKey],
  );

  const focusPhase = useCallback((phaseId: string) => {
    setActivePhaseId(phaseId);
    setLevel("phase");
  }, []);

  const hiddenEdgeCount = useMemo(
    () => edges.filter((edge) => edge.hidden && !isGhostEdgeId(edge.id)).length,
    [edges],
  );
  const modified = !overlaysEqual(overlay, EMPTY_OVERLAY);
  const canUndo = history.index > 0;
  const canRedo = history.index < history.items.length - 1;

  return {
    nodes,
    edges,
    visibleNodes,
    visibleEdges: renderedEdges,
    onNodesChange,
    onEdgesChange,
    onConnect,
    onReconnect,
    selectedEdgeId,
    selectEdge,
    setEdgeLabel,
    setEdgeSide,
    mapNodes: mapNodeState,
    mapEdges,
    onMapNodesChange,
    level,
    setLevel,
    activePhaseId,
    focusPhase,
    editing,
    setEditing,
    saveState,
    modified,
    hiddenEdgeCount,
    canUndo,
    canRedo,
    undo,
    redo,
    resetLayout,
    restoreHiddenEdges,
    exportLayout,
    importLayout,
    setEdgeWaypoints,
    setNodePosition,
    commitHistory,
    updatedAt,
    dirty,
    saveLayout,
    discardDraft,
    revision,
  };
}



