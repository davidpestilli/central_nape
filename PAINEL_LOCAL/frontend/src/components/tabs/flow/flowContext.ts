import { createContext, useContext } from "react";

import type { Waypoint } from "./flowTypes";

export interface FlowEditorApi {
  /** Modo edicao ligado: arrastar, religar, redimensionar e ajustar tracados. */
  editing: boolean;
  /** Atualiza os pontos de passagem de uma conexao (sem entrar no historico). */
  setEdgeWaypoints: (edgeId: string, waypoints: Waypoint[]) => void;
  /** Fecha uma alteracao e grava um ponto de desfazer. */
  commitHistory: () => void;
  /** Fase em foco no momento (usado pelos nos-sentinela). */
  activePhaseId: string | null;
  /** Leva o usuario para outra fase do fluxo. */
  focusPhase: (phaseId: string) => void;
}

const FlowEditorContext = createContext<FlowEditorApi>({
  editing: false,
  setEdgeWaypoints: () => undefined,
  commitHistory: () => undefined,
  activePhaseId: null,
  focusPhase: () => undefined,
});

export const FlowEditorProvider = FlowEditorContext.Provider;

export function useFlowEditor(): FlowEditorApi {
  return useContext(FlowEditorContext);
}
