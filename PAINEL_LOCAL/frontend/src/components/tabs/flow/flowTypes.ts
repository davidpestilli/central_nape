import type { Edge, Node } from "@xyflow/react";

export type FlowId = "enderecos" | "obitos";

export type NodeKind =
  | "start"
  | "process"
  | "decision"
  | "warning"
  | "success"
  | "data"
  | "ghost-in"
  | "ghost-out";

export interface Waypoint {
  x: number;
  y: number;
}

export type HandleSide = "left" | "right" | "top" | "bottom";
export type HandleRole = "source" | "target";

/** Um conector do cartao de fase: cada conexao recebe o seu proprio ponto. */
export interface HandleSlot {
  id: string;
  side: HandleSide;
  role: HandleRole;
  /** Posicao percentual ao longo do lado (0 a 100). */
  percent: number;
}

export interface OperationData extends Record<string, unknown> {
  title: string;
  eyebrow: string;
  summary: string;
  details: string[];
  source: string;
  kind: NodeKind;
  phaseId: string;
  /** Presente apenas em nos-sentinela: fase de origem/destino da ligacao. */
  linkPhaseId?: string;
  /** Marca nos gerados automaticamente (sentinela, mapa de fases). */
  synthetic?: boolean;
  /** Apenas no mapa de fases. */
  nodeCount?: number;
  incoming?: number;
  outgoing?: number;
  /** Conectores calculados para o cartao de fase. */
  handleSlots?: HandleSlot[];
}

export type FlowNodeType = "operation" | "phase";

export type OperationNode = Node<OperationData, FlowNodeType>;

export interface EdgeData extends Record<string, unknown> {
  waypoints?: Waypoint[];
  /** Distancia do "degrau" no roteamento ortogonal: separa conexoes paralelas. */
  offset?: number;
  /**
   * Fase dona da conexao, quando ela e uma conexao de sentinela. Serve para
   * exibir cada conexao pontilhada apenas na fase a que pertence, ja que os
   * sentinelas de todas as fases existem ao mesmo tempo.
   */
  phaseId?: string;
  /**
   * Altura do trecho horizontal, calculada a cada render para alinhar degraus
   * vizinhos. E derivada das posicoes, nao um ajuste do usuario: nunca e gravada.
   */
  laneY?: number;
}

export type OperationEdge = Edge<EdgeData>;

export interface FlowPhase {
  id: string;
  title: string;
  eyebrow: string;
  summary: string;
  band: string;
  dot: string;
}

export interface FlowDefinition {
  id: FlowId;
  label: string;
  title: string;
  subtitle: string;
  phases: FlowPhase[];
  nodes: OperationNode[];
  edges: OperationEdge[];
}

export interface NodeOverride {
  x?: number;
  y?: number;
  width?: number;
  height?: number;
}

export interface EdgeOverride {
  sourceHandle?: string | null;
  targetHandle?: string | null;
  waypoints?: Waypoint[];
  /** Texto exibido sobre a conexao (ex.: "Sim", "Nao" ou texto livre). */
  label?: string;
  /** Conexao removida no modo edicao: fica oculta e pode ser restaurada. */
  hidden?: boolean;
  /** Presente apenas em conexoes criadas pelo usuario dentro do modo edicao. */
  created?: { source: string; target: string };
}

/**
 * Ajustes de tracado do formato ANTIGO das conexoes pontilhadas.
 *
 * Existe apenas para ler arquivos gravados antes de os sentinelas passarem a ser
 * nos e conexoes comuns: `migrateOverlay` converte para `nodes`/`edges`.
 */
export interface GhostEdgeOverride {
  sourceHandle?: string;
  targetHandle?: string;
}

export interface FlowOverlay {
  nodes: Record<string, NodeOverride>;
  edges: Record<string, EdgeOverride>;
  /** Posicoes ajustadas no mapa de fases (nos sinteticos `phase-<id>`). */
  mapNodes?: Record<string, NodeOverride>;
  /** @deprecated formato antigo; convertido na leitura por `migrateOverlay`. */
  ghosts?: Record<string, NodeOverride>;
  /** @deprecated formato antigo; convertido na leitura por `migrateOverlay`. */
  ghostEdges?: Record<string, GhostEdgeOverride>;
}

export interface FlowLayoutState {
  version: number;
  updatedAt: string;
  flows: Partial<Record<FlowId, FlowOverlay>>;
}

export type ViewLevel = "map" | "phase" | "all";

export const EMPTY_OVERLAY: FlowOverlay = { nodes: {}, edges: {}, mapNodes: {} };

export const EMPTY_LAYOUT_STATE: FlowLayoutState = { version: 1, updatedAt: "", flows: {} };

/** Prefixo dos nos-sentinela ("VEM DE" / "VAI PARA") do sub-fluxo de uma fase. */
export const GHOST_ID_PREFIX = "ghost-";

/** Prefixo das conexoes derivadas (pontilhadas) que ligam etapa e sentinela. */
export const GHOST_EDGE_ID_PREFIX = "ghost-edge-";

export function isGhostId(id: string): boolean {
  return id.startsWith(GHOST_ID_PREFIX);
}

export function isGhostEdgeId(id: string): boolean {
  return id.startsWith(GHOST_EDGE_ID_PREFIX);
}

export function isGhostKind(kind: NodeKind): boolean {
  return kind === "ghost-in" || kind === "ghost-out";
}
