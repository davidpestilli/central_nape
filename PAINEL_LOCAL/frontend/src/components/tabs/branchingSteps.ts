import type { BranchFlowState } from "../../types";

export const BRANCH_STEPS = [
  { id: "plan", label: "Planejar" },
  { id: "create", label: "Criar" },
  { id: "run", label: "Subir/Validar" },
  { id: "review", label: "Revisar diff" },
  { id: "push", label: "Push" },
  { id: "pr", label: "Pull request" },
] as const;

export function getBranchActiveStepIndex(flow: BranchFlowState): number {
  if (flow.status === "idle") {
    return 0;
  }
  if (flow.status === "planned") {
    return 1;
  }
  if (flow.status === "created") {
    return 2;
  }
  if (flow.status === "validated") {
    if (!flow.commit_hash) {
      return 3;
    }
    if (!flow.pushed_at) {
      return 4;
    }
    return 5;
  }
  return 0;
}
