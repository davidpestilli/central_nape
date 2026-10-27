import type { HandleSide } from "./flowTypes";

const SIDES: HandleSide[] = ["top", "right", "bottom", "left"];

const RESERVED_TARGET_IDS = new Set(["merge-left", "merge-right"]);

/** Converte ids legados (`top`, `right`) para conectores de saida (`top-out`). */
export function toSourceHandleId(handle: string | null | undefined): string | undefined {
  if (!handle) {
    return undefined;
  }
  if (handle.endsWith("-out") || handle === "bottom-out" || handle === "right-out") {
    return handle;
  }
  if (RESERVED_TARGET_IDS.has(handle)) {
    return handle;
  }
  if (SIDES.includes(handle as HandleSide)) {
    return `${handle}-out`;
  }
  return handle;
}

/** Converte ids legados (`top`, `left`) para conectores de entrada (`top-in`). */
export function toTargetHandleId(handle: string | null | undefined): string | undefined {
  if (!handle) {
    return undefined;
  }
  if (handle.endsWith("-in") || RESERVED_TARGET_IDS.has(handle)) {
    return handle;
  }
  if (SIDES.includes(handle as HandleSide)) {
    return `${handle}-in`;
  }
  return handle;
}

export function sideFromHandleId(handle: string | null | undefined): HandleSide | null {
  if (!handle) {
    return null;
  }
  for (const side of SIDES) {
    if (handle === side || handle === `${side}-in` || handle === `${side}-out` || handle.startsWith(`${side}-`)) {
      return side;
    }
  }
  return null;
}

export function handleMatchesSide(
  handle: string | null | undefined,
  side: HandleSide,
  role: "source" | "target",
): boolean {
  if (sideFromHandleId(handle) === side) {
    return true;
  }
  const normalized = role === "source" ? toSourceHandleId(handle) : toTargetHandleId(handle);
  return sideFromHandleId(normalized) === side;
}

export function sourceHandleForSide(side: HandleSide): string {
  return `${side}-out`;
}

export function targetHandleForSide(side: HandleSide): string {
  return `${side}-in`;
}
