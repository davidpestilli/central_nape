import { ViewportPortal } from "@xyflow/react";

import type { AlignmentGuide } from "./flowAlignment";

interface FlowAlignmentGuidesProps {
  guides: AlignmentGuide[];
}

/** Desenha as guias de alinhamento no mesmo sistema de coordenadas do diagrama. */
export function FlowAlignmentGuides({ guides }: FlowAlignmentGuidesProps) {
  if (guides.length === 0) {
    return null;
  }

  return (
    <ViewportPortal>
      {guides.map((guide) =>
        guide.axis === "y" ? (
          <div
            key={guide.id}
            className="pointer-events-none absolute bg-accent/70"
            style={{
              left: guide.start,
              top: guide.position,
              width: Math.max(guide.end - guide.start, 0),
              height: 1,
            }}
          />
        ) : (
          <div
            key={guide.id}
            className="pointer-events-none absolute bg-accent/70"
            style={{
              left: guide.position,
              top: guide.start,
              width: 1,
              height: Math.max(guide.end - guide.start, 0),
            }}
          />
        ),
      )}
    </ViewportPortal>
  );
}
