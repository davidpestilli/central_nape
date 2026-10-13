import type { OperationEdge, OperationNode } from "./flowTypes";

const FALLBACK_WIDTH = 248;
const FALLBACK_HEIGHT = 117;

/**
 * Tolerancia do encaixe, em pixels de tela. Mesmo valor usado no alinhamento de
 * nos (`computeSnap`): degraus mais proximos que isso sao considerados "o mesmo
 * degrau" e passam a compartilhar a mesma altura.
 */
export const LANE_TOLERANCE = 12;

interface Box {
  x: number;
  y: number;
  width: number;
  height: number;
}

function boxOf(node: OperationNode): Box {
  return {
    x: node.position.x,
    y: node.position.y,
    width: node.measured?.width ?? node.width ?? FALLBACK_WIDTH,
    height: node.measured?.height ?? node.height ?? FALLBACK_HEIGHT,
  };
}

/**
 * Lado a partir do id do conector. Existem conectores extras com sufixo
 * ("bottom-out", "right-out", "merge-left"), entao comparar por prefixo e mais
 * seguro do que por igualdade.
 */
function sideOf(handleId: string | null | undefined): "top" | "bottom" | "left" | "right" | null {
  if (!handleId) {
    return null;
  }
  for (const side of ["top", "bottom", "left", "right"] as const) {
    if (handleId === side || handleId.startsWith(`${side}-`)) {
      return side;
    }
  }
  return null;
}

/** Altura em que a conexao encosta no no, conforme o lado do conector. */
function handleY(node: OperationNode, side: string | null | undefined): number {
  const box = boxOf(node);
  const lado = sideOf(side);
  if (lado === "top") {
    return box.y;
  }
  if (lado === "bottom") {
    return box.y + box.height;
  }
  return box.y + box.height / 2;
}

/**
 * O roteador do React Flow so aceita uma altura de degrau fixa quando os dois
 * conectores sao opostos NO EIXO VERTICAL (base->topo ou topo->base): nesse caso
 * o tracado desce, corre na horizontal e desce de novo, e a altura do trecho
 * horizontal e escolhida por nos.
 *
 * Quando uma das pontas esta na lateral da caixa (base->esquerda, por exemplo) o
 * roteador monta um "L" e escolhe a altura sozinho, ignorando o pedido. Por isso
 * esses casos ficam de fora: alinhar ali exigiria reescrever o roteamento.
 */
function isVerticalRun(edge: OperationEdge): boolean {
  const source = sideOf(edge.sourceHandle);
  const target = sideOf(edge.targetHandle);
  return (
    (source === "bottom" && target === "top") || (source === "top" && target === "bottom")
  );
}

/**
 * Altura do trecho horizontal ("degrau") de cada conexao.
 *
 * Por padrao o React Flow coloca o degrau no meio do caminho entre a origem e o
 * destino. Quando varias conexoes saem do mesmo no — ou apenas correm lado a
 * lado — e os nos de destino tem alturas diferentes, cada degrau cai em uma
 * altura distinta e o conjunto fica desalinhado. Aqui os degraus que ficariam a
 * menos de `LANE_TOLERANCE` um do outro passam a compartilhar a mesma altura,
 * pela media. O valor e devolvido por id de conexao e aplicado como `centerY`.
 */
export function computeLaneY(
  nodes: OperationNode[],
  edges: OperationEdge[],
  tolerance = LANE_TOLERANCE,
): Record<string, number> {
  const byId = new Map(nodes.map((node) => [node.id, node]));
  const items: { id: string; natural: number }[] = [];

  for (const edge of edges) {
    if (edge.hidden || !isVerticalRun(edge)) {
      continue;
    }
    // Tracado definido a mao (pontos de passagem): nao ha degrau a calcular.
    if ((edge.data?.waypoints ?? []).length > 0) {
      continue;
    }
    const source = byId.get(edge.source);
    const target = byId.get(edge.target);
    if (!source || !target) {
      continue;
    }
    const sourceY = handleY(source, edge.sourceHandle);
    const targetY = handleY(target, edge.targetHandle);
    if (Math.abs(targetY - sourceY) < 1) {
      continue;
    }
    items.push({ id: edge.id, natural: (sourceY + targetY) / 2 });
  }

  items.sort((a, b) => a.natural - b.natural || a.id.localeCompare(b.id));

  const lanes: Record<string, number> = {};
  let group: typeof items = [];
  const close = () => {
    if (group.length === 0) {
      return;
    }
    const average = group.reduce((sum, item) => sum + item.natural, 0) / group.length;
    const value = Math.round(average * 2) / 2;
    for (const item of group) {
      lanes[item.id] = value;
    }
    group = [];
  };

  for (const item of items) {
    // Compara sempre com o PRIMEIRO do grupo: assim a diferenca dentro do grupo
    // nunca passa da tolerancia (encadear pelo anterior juntaria uma faixa
    // inteira de degraus).
    if (group.length > 0 && item.natural - group[0].natural > tolerance) {
      close();
    }
    group.push(item);
  }
  close();

  return lanes;
}
