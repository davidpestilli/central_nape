import { MarkerType } from "@xyflow/react";

import type {
  FlowDefinition,
  HandleRole,
  HandleSide,
  HandleSlot,
  NodeOverride,
  OperationData,
  OperationEdge,
  OperationNode,
} from "./flowTypes";
import { GHOST_EDGE_ID_PREFIX, GHOST_ID_PREFIX, isGhostId } from "./flowTypes";

export type PhaseLinkKind = "forward" | "exception" | "cycle";

export interface PhaseLink {
  from: string;
  to: string;
  count: number;
  labels: string[];
  kind: PhaseLinkKind;
}

export interface PhaseNodeData extends OperationData {
  nodeCount: number;
  incoming: number;
  outgoing: number;
  phaseId: string;
}

const MAP_NODE_WIDTH = 250;
const MAP_COLUMN_PITCH = 310;
const MAP_ROW_PITCH = 215;
const MAP_MAX_COLUMNS = 4;
const GHOST_WIDTH = 205;

function edgeKind(edge: OperationEdge): PhaseLinkKind {
  if (edge.className === "cycle-return") {
    return "cycle";
  }
  if (edge.className === "exception-flow") {
    return "exception";
  }
  return "forward";
}

const KIND_PRIORITY: Record<PhaseLinkKind, number> = { forward: 0, exception: 1, cycle: 2 };

/** Conexoes entre fases, agregadas a partir das conexoes reais do fluxo. */
export function aggregatePhaseLinks(definition: FlowDefinition): PhaseLink[] {
  const phaseOfNode = new Map(definition.nodes.map((node) => [node.id, node.data.phaseId]));
  const links = new Map<string, PhaseLink>();

  for (const edge of definition.edges) {
    const from = phaseOfNode.get(edge.source);
    const to = phaseOfNode.get(edge.target);
    if (!from || !to || from === to) {
      continue;
    }
    const key = `${from}->${to}`;
    const kind = edgeKind(edge);
    const label = typeof edge.label === "string" ? edge.label : "";
    const existing = links.get(key);
    if (existing) {
      existing.count += 1;
      if (label && !existing.labels.includes(label)) {
        existing.labels.push(label);
      }
      if (KIND_PRIORITY[kind] > KIND_PRIORITY[existing.kind]) {
        existing.kind = kind;
      }
    } else {
      links.set(key, { from, to, count: 1, labels: label ? [label] : [], kind });
    }
  }

  return [...links.values()];
}

function linkStyle(kind: PhaseLinkKind): { style: Record<string, unknown>; markerColor: string } {
  if (kind === "cycle") {
    return {
      style: { stroke: "#0d9488", strokeWidth: 2.4 },
      markerColor: "#0d9488",
    };
  }
  if (kind === "exception") {
    return {
      style: { stroke: "#be7b62", strokeWidth: 1.5, strokeDasharray: "5 4" },
      markerColor: "#be7b62",
    };
  }
  return {
    style: { stroke: "#52727b", strokeWidth: 1.9 },
    markerColor: "#52727b",
  };
}

export interface PhaseMapView {
  nodes: OperationNode[];
  edges: OperationEdge[];
  links: PhaseLink[];
  slots: Record<string, HandleSlot[]>;
}

/** Mapa de fases: um no por fase, com as conexoes agregadas entre elas. */
export function buildPhaseMap(
  definition: FlowDefinition,
  mapOverrides: Record<string, NodeOverride> = {},
): PhaseMapView {
  const links = aggregatePhaseLinks(definition);
  const total = definition.phases.length;
  const columns = total <= 5 ? total : Math.min(MAP_MAX_COLUMNS, total);

  const nodes: OperationNode[] = definition.phases.map((phase, index) => {
    const row = Math.floor(index / columns);
    const positionInRow = index % columns;
    // Serpente: a segunda linha corre da direita para a esquerda, de modo que a
    // passagem de uma fase para a seguinte seja sempre um salto curto.
    const column = row % 2 === 0 ? positionInRow : columns - 1 - positionInRow;
    const id = `phase-${phase.id}`;
    const override = mapOverrides[id];
    const nodeCount = definition.nodes.filter((node) => node.data.phaseId === phase.id).length;
    const defaultX = 40 + column * MAP_COLUMN_PITCH;
    const defaultY = 60 + row * MAP_ROW_PITCH;

    return {
      id,
      type: "phase",
      width: MAP_NODE_WIDTH,
      position: { x: override?.x ?? defaultX, y: override?.y ?? defaultY },
      data: {
        kind: "data",
        phaseId: phase.id,
        eyebrow: phase.eyebrow,
        title: phase.title,
        summary: phase.summary,
        details: [
          `${nodeCount} ${nodeCount === 1 ? "etapa" : "etapas"} nesta fase.`,
          links.filter((link) => link.from === phase.id).length > 0
            ? `Saidas: ${links
                .filter((link) => link.from === phase.id)
                .map((link) => definition.phases.find((item) => item.id === link.to)?.title ?? link.to)
                .join(", ")}.`
            : "Fase final do fluxo: sem saidas para outras fases.",
          links.filter((link) => link.to === phase.id).length > 0
            ? `Entradas: ${links
                .filter((link) => link.to === phase.id)
                .map((link) => definition.phases.find((item) => item.id === link.from)?.title ?? link.from)
                .join(", ")}.`
            : "Fase inicial do fluxo: sem entradas de outras fases.",
        ],
        source: "Clique no cartao para abrir as etapas desta fase.",
        nodeCount,
        incoming: links.filter((link) => link.to === phase.id).length,
        outgoing: links.filter((link) => link.from === phase.id).length,
        synthetic: true,
      },
    };
  });

  const routing = buildPhaseLinks(definition, nodes);
  const nodesWithSlots: OperationNode[] = nodes.map((node) => ({
    ...node,
    data: { ...node.data, handleSlots: routing.slots[node.id] ?? [] },
  }));

  return { nodes: nodesWithSlots, edges: routing.edges, links, slots: routing.slots };
}

/** Escolhe os lados conforme a posicao relativa das fases, para o tracado ficar curto. */
function pickHandles(
  from: { x: number; y: number },
  to: { x: number; y: number },
): { sourceSide: HandleSide; targetSide: HandleSide } {
  const dx = to.x - from.x;
  const dy = to.y - from.y;
  if (Math.abs(dx) >= Math.abs(dy)) {
    return dx >= 0
      ? { sourceSide: "right", targetSide: "left" }
      : { sourceSide: "left", targetSide: "right" };
  }
  return dy >= 0
    ? { sourceSide: "bottom", targetSide: "top" }
    : { sourceSide: "top", targetSide: "bottom" };
}

export interface PhaseLinkRouting {
  edges: OperationEdge[];
  /** Conectores por id de cartao, ja com um ponto exclusivo para cada conexao. */
  slots: Record<string, HandleSlot[]>;
}

/**
 * Monta as conexoes do mapa distribuindo um conector exclusivo para cada
 * ligacao. Sem isso, saidas e entradas de fases diferentes caem no mesmo ponto
 * do cartao e o diagrama fica ambiguo (ex.: a saida da Fase 1 para a Fase 2 e a
 * volta da Fase 7 para a Fase 1 no mesmo pino da direita).
 */
export function buildPhaseLinks(definition: FlowDefinition, nodes: OperationNode[]): PhaseLinkRouting {
  const byId = new Map(nodes.map((node) => [node.id, node]));
  const links = aggregatePhaseLinks(definition);

  // 1) escolhe o lado de cada ligacao pela posicao relativa dos cartoes
  const assigned = links.map((link) => {
    const source = byId.get(`phase-${link.from}`);
    const target = byId.get(`phase-${link.to}`);
    const sides =
      source && target
        ? pickHandles(source.position, target.position)
        : { sourceSide: "right" as HandleSide, targetSide: "left" as HandleSide };
    return { link, sourceId: `phase-${link.from}`, targetId: `phase-${link.to}`, ...sides };
  });

  // 2) agrupa por cartao + lado, separando entradas de saidas
  const groups = new Map<string, { sources: typeof assigned; targets: typeof assigned }>();
  const groupOf = (nodeId: string, side: HandleSide) => {
    const key = `${nodeId}|${side}`;
    const existing = groups.get(key);
    if (existing) {
      return existing;
    }
    const created = { sources: [] as typeof assigned, targets: [] as typeof assigned };
    groups.set(key, created);
    return created;
  };
  for (const item of assigned) {
    groupOf(item.sourceId, item.sourceSide).sources.push(item);
    groupOf(item.targetId, item.targetSide).targets.push(item);
  }

  // 3) cria os conectores: entradas primeiro, saidas depois, espalhados no lado
  const slots: Record<string, HandleSlot[]> = {};
  const handleIdOf = new Map<string, { source?: string; target?: string }>();
  const handleKey = (linkId: string) => linkId;

  for (const [key, group] of groups) {
    const [nodeId, side] = key.split("|") as [string, HandleSide];
    const ordered: { role: HandleRole; linkId: string }[] = [
      ...group.targets.map((item) => ({ role: "target" as HandleRole, linkId: handleKey(item.link.from + "->" + item.link.to) })),
      ...group.sources.map((item) => ({ role: "source" as HandleRole, linkId: handleKey(item.link.from + "->" + item.link.to) })),
    ];
    const list = slots[nodeId] ?? [];
    ordered.forEach((entry, index) => {
      const id = `${entry.role}-${side}-${index}`;
      list.push({ id, side, role: entry.role, percent: ((index + 1) / (ordered.length + 1)) * 100 });
      const current = handleIdOf.get(entry.linkId) ?? {};
      current[entry.role] = id;
      handleIdOf.set(entry.linkId, current);
    });
    slots[nodeId] = list;
  }

  // 4) monta as conexoes usando o conector reservado
  const edges = assigned.map((item) => {
    const ids = handleIdOf.get(`${item.link.from}->${item.link.to}`) ?? {};
    const { style, markerColor } = linkStyle(item.link.kind);
    return {
      id: `link-${item.link.from}-${item.link.to}`,
      source: item.sourceId,
      target: item.targetId,
      sourceHandle: ids.source,
      targetHandle: ids.target,
      type: "waypoint",
      selectable: false,
      label: `${item.link.count} ${item.link.count === 1 ? "conexao" : "conexoes"}`,
      className: `phase-link ${item.link.kind}`,
      style,
      markerEnd: { type: MarkerType.ArrowClosed, width: 18, height: 18, color: markerColor },
      data: {},
    };
  });

  return { edges, slots };
}


const GHOST_ROW_PITCH = 130;
const GHOST_SIDES = ["right", "left", "top", "bottom"] as const;
type GhostSide = (typeof GHOST_SIDES)[number];

/** Lado do sentinela virado para a etapa ligada. */
function preferredSide(
  sentinel: { x: number; y: number },
  counterpart: { x: number; y: number },
  node: OperationNode,
): GhostSide {
  const sentinelCenter = { x: sentinel.x + GHOST_WIDTH / 2, y: sentinel.y };
  const counterpartCenter = {
    x: counterpart.x + (node.width ?? 248) / 2,
    y: counterpart.y + (node.measured?.height ?? node.height ?? 117) / 2,
  };
  const dx = counterpartCenter.x - sentinelCenter.x;
  const dy = counterpartCenter.y - sentinelCenter.y;
  if (Math.abs(dx) >= Math.abs(dy)) {
    return dx >= 0 ? "right" : "left";
  }
  return dy >= 0 ? "bottom" : "top";
}

/** Evita que duas conexoes do mesmo sentinela caiam no mesmo conector. */
function takeFreeSide(preferred: GhostSide, used: Set<string>): GhostSide {
  if (!used.has(preferred)) {
    return preferred;
  }
  const free = GHOST_SIDES.find((side) => !used.has(side));
  return free ?? preferred;
}

/**
 * Sentinela ("VEM DE" / "VAI PARA") de uma fase.
 *
 * O id carrega a fase dona e a fase ligada porque os sentinelas de todas as
 * fases existem ao mesmo tempo: sem isso, duas fases que se ligam a uma terceira
 * gerariam o mesmo id.
 */
export function sentinelNodeId(direction: "in" | "out", ownerPhaseId: string, otherPhaseId: string): string {
  return `${GHOST_ID_PREFIX}${direction}-${ownerPhaseId}-${otherPhaseId}`;
}

export function sentinelEdgeId(ownerPhaseId: string, realEdgeId: string): string {
  return `${GHOST_EDGE_ID_PREFIX}${ownerPhaseId}-${realEdgeId}`;
}

/**
 * Sentinela de uma fase: o cartao pontilhado que representa a ligacao com outra
 * fase, mais uma conexao pontilhada por conexao real que atravessa a fronteira.
 *
 * Tudo aqui e PADRAO, como as etapas comuns em `flowDefaults`: sem ajustes do
 * usuario. Os ajustes entram depois pelo mesmo caminho das etapas normais
 * (posicao, texto, lado, pontos de passagem), gravados no arquivo do projeto.
 */
function pushSentinel(
  definition: FlowDefinition,
  flowNodes: OperationNode[],
  ownerPhaseId: string,
  direction: "in" | "out",
  otherPhaseId: string,
  group: OperationEdge[],
  automatic: { x: number; y: number },
  nodes: OperationNode[],
  edges: OperationEdge[],
): void {
  const other = definition.phases.find((item) => item.id === otherPhaseId);
  const sentinelId = sentinelNodeId(direction, ownerPhaseId, otherPhaseId);
  const sentinelPosition = { x: automatic.x, y: automatic.y };

  nodes.push({
    id: sentinelId,
    type: "operation",
    width: GHOST_WIDTH,
    selectable: false,
    position: sentinelPosition,
    data: {
      kind: direction === "in" ? "ghost-in" : "ghost-out",
      phaseId: ownerPhaseId,
      linkPhaseId: otherPhaseId,
      eyebrow: direction === "in" ? "VEM DE" : "VAI PARA",
      title: other?.title ?? otherPhaseId,
      summary: `${group.length} ${group.length === 1 ? "conexao" : "conexoes"} de ${
        direction === "in" ? "entrada" : "saida"
      }`,
      details: [],
      source: "",
      synthetic: true,
    },
  });

  // Um lado por conexao: a primeira fica no lado virado para a etapa ligada, as
  // demais usam os lados que sobrarem, para nao empilharem no mesmo pino.
  const usedSides = new Set<string>();
  const nodeById = new Map(flowNodes.map((node) => [node.id, node]));

  for (const edge of group) {
    const counterpart = nodeById.get(direction === "in" ? edge.target : edge.source);
    const preferred = counterpart
      ? preferredSide(sentinelPosition, counterpart.position, counterpart)
      : direction === "in"
        ? "right"
        : "left";
    const side = takeFreeSide(preferred, usedSides);
    usedSides.add(side);

    edges.push({
      id: sentinelEdgeId(ownerPhaseId, edge.id),
      source: direction === "in" ? sentinelId : edge.source,
      target: direction === "in" ? edge.target : sentinelId,
      // A ponta que encosta na etapa usa o MESMO conector da conexao real: a
      // pontilhada representa essa conexao, entao precisa sair e chegar no mesmo
      // lugar. A outra ponta e o lado escolhido no cartao-sentinela.
      sourceHandle: direction === "in" ? side : (edge.sourceHandle ?? "right"),
      targetHandle: direction === "in" ? (edge.targetHandle ?? "left") : side,
      type: "waypoint",
      // Selecionavel (recebe texto e escolha de lado) e religavel: sem estas duas
      // marcas o React Flow trata a ponta como um conector livre e CRIA uma
      // conexao nova ao arrastar, em vez de religar a existente.
      selectable: true,
      reconnectable: true,
      label: typeof edge.label === "string" ? edge.label : "",
      style: { stroke: "#94a3b8", strokeWidth: 1.6, strokeDasharray: "6 4" },
      markerEnd: { type: MarkerType.ArrowClosed, width: 16, height: 16, color: "#94a3b8" },
      data: { phaseId: ownerPhaseId, waypoints: [] },
    });
  }
}

/**
 * Padrao de TODOS os sentinelas do fluxo (todas as fases).
 *
 * Mesmo formato das etapas comuns: nos e conexoes declarados, com posicao e
 * tracado padrao. A diferenca e apenas que so aparecem na fase a que pertencem.
 * Assim eles passam pelo mesmo caminho de ajuste e gravacao das etapas normais,
 * sem a logica paralela que existia antes (objetos recalculados a cada render,
 * selecao, texto e religacao tratados a parte).
 */
export function buildSentinelBlueprint(
  definition: FlowDefinition,
  flowNodes: OperationNode[],
  flowEdges: OperationEdge[],
): { nodes: OperationNode[]; edges: OperationEdge[] } {
  const nodes: OperationNode[] = [];
  const edges: OperationEdge[] = [];
  const phaseOfNode = new Map(definition.nodes.map((node) => [node.id, node.data.phaseId]));

  const groupByPhase = (list: OperationEdge[], pick: (edge: OperationEdge) => string) => {
    const groups = new Map<string, OperationEdge[]>();
    for (const edge of list) {
      const key = pick(edge);
      const bucket = groups.get(key);
      if (bucket) {
        bucket.push(edge);
      } else {
        groups.set(key, [edge]);
      }
    }
    return groups;
  };

  for (const phase of definition.phases) {
    const ownNodes = flowNodes.filter((node) => !isGhostId(node.id) && node.data.phaseId === phase.id);
    if (ownNodes.length === 0) {
      continue;
    }
    const ownIds = new Set(ownNodes.map((node) => node.id));
    const incoming = flowEdges.filter(
      (edge) => ownIds.has(edge.target) && !ownIds.has(edge.source) && !edge.hidden,
    );
    const outgoing = flowEdges.filter(
      (edge) => ownIds.has(edge.source) && !ownIds.has(edge.target) && !edge.hidden,
    );
    const minX = Math.min(...ownNodes.map((node) => node.position.x));
    const minY = Math.min(...ownNodes.map((node) => node.position.y));
    const maxX = Math.max(...ownNodes.map((node) => node.position.x + (node.width ?? 248)));

    let row = 0;
    for (const [otherPhaseId, group] of groupByPhase(incoming, (edge) => phaseOfNode.get(edge.source) ?? "?")) {
      if (otherPhaseId === "?") {
        continue;
      }
      pushSentinel(
        definition,
        flowNodes,
        phase.id,
        "in",
        otherPhaseId,
        group,
        { x: minX - GHOST_WIDTH - 60, y: minY + row * GHOST_ROW_PITCH },
        nodes,
        edges,
      );
      row += 1;
    }

    row = 0;
    for (const [otherPhaseId, group] of groupByPhase(outgoing, (edge) => phaseOfNode.get(edge.target) ?? "?")) {
      if (otherPhaseId === "?") {
        continue;
      }
      pushSentinel(
        definition,
        flowNodes,
        phase.id,
        "out",
        otherPhaseId,
        group,
        { x: maxX + 60, y: minY + row * GHOST_ROW_PITCH },
        nodes,
        edges,
      );
      row += 1;
    }
  }

  return { nodes, edges };
}
