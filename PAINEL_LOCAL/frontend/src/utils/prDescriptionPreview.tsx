import type { ReactNode } from "react";

/** Subconjunto GFM alinhado ao que o Azure DevOps renderiza na descricao do PR. */
export function PrDescriptionPreview({ markdown }: { markdown: string }) {
  if (!markdown.trim()) {
    return <p className="text-sm text-muted">Nada para pre-visualizar.</p>;
  }

  const blocks: ReactNode[] = [];
  let listItems: ReactNode[] | null = null;
  let listKind: "ul" | "task" | null = null;

  function flushList() {
    if (!listItems || !listKind) {
      return;
    }
    if (listKind === "task") {
      blocks.push(
        <ul key={`list-${blocks.length}`} className="my-2 space-y-1">
          {listItems}
        </ul>,
      );
    } else {
      blocks.push(
        <ul key={`list-${blocks.length}`} className="my-2 list-disc space-y-1 pl-5">
          {listItems}
        </ul>,
      );
    }
    listItems = null;
    listKind = null;
  }

  for (const rawLine of markdown.replace(/\r\n/g, "\n").split("\n")) {
    const line = rawLine.trimEnd();
    const trimmed = line.trim();

    if (!trimmed) {
      flushList();
      continue;
    }

    const h2 = /^##\s+(.+)$/.exec(trimmed);
    if (h2) {
      flushList();
      blocks.push(
        <h2 key={`h2-${blocks.length}`} className="mt-3 text-base font-semibold text-ink first:mt-0">
          {h2[1]}
        </h2>,
      );
      continue;
    }

    const h3 = /^###\s+(.+)$/.exec(trimmed);
    if (h3) {
      flushList();
      blocks.push(
        <h3 key={`h3-${blocks.length}`} className="mt-2 text-sm font-semibold text-ink">
          {h3[1]}
        </h3>,
      );
      continue;
    }

    const task = /^-\s+\[( |x|X)\]\s+(.+)$/.exec(trimmed);
    if (task) {
      if (listKind !== "task") {
        flushList();
        listKind = "task";
        listItems = [];
      }
      const checked = task[1].toLowerCase() === "x";
      listItems!.push(
        <li key={`task-${listItems!.length}`} className="flex items-start gap-2 text-sm text-ink">
          <input type="checkbox" readOnly checked={checked} className="mt-0.5 h-4 w-4 rounded border-line" />
          <span>{inlineFormatting(task[2])}</span>
        </li>,
      );
      continue;
    }

    const bullet = /^-\s+(.+)$/.exec(trimmed);
    if (bullet) {
      if (listKind !== "ul") {
        flushList();
        listKind = "ul";
        listItems = [];
      }
      listItems!.push(
        <li key={`ul-${listItems!.length}`} className="text-sm text-ink">
          {inlineFormatting(bullet[1])}
        </li>,
      );
      continue;
    }

    flushList();
    blocks.push(
      <p key={`p-${blocks.length}`} className="text-sm leading-relaxed text-ink">
        {inlineFormatting(trimmed)}
      </p>,
    );
  }

  flushList();

  return <div className="space-y-1">{blocks}</div>;
}

function inlineFormatting(text: string): ReactNode {
  const parts: ReactNode[] = [];
  const pattern = /(`[^`]+`|\*\*[^*]+\*\*)/g;
  let lastIndex = 0;
  let match: RegExpExecArray | null;
  let key = 0;
  while ((match = pattern.exec(text)) !== null) {
    if (match.index > lastIndex) {
      parts.push(text.slice(lastIndex, match.index));
    }
    const token = match[0];
    if (token.startsWith("`")) {
      parts.push(
        <code key={key++} className="rounded bg-slate-100 px-1 py-0.5 font-mono text-[12px]">
          {token.slice(1, -1)}
        </code>,
      );
    } else {
      parts.push(
        <strong key={key++} className="font-semibold">
          {token.slice(2, -2)}
        </strong>,
      );
    }
    lastIndex = match.index + token.length;
  }
  if (lastIndex < text.length) {
    parts.push(text.slice(lastIndex));
  }
  return parts.length === 1 ? parts[0] : <>{parts}</>;
}
