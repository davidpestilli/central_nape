import { useEffect, useMemo, useRef, useState, type ReactNode } from "react";
import type { MonitorData, MonitorLine } from "../../types";

export type MonitorSubtab = "live" | "metrica";

const SUBTABS: Array<{ id: MonitorSubtab; label: string }> = [
  { id: "live", label: "Live" },
  { id: "metrica", label: "Metricas" },
];

const FILTER_PLACEHOLDERS: Record<MonitorSubtab, string> = {
  live: "Filtrar log: error, otp, localizador...",
  metrica: "Filtrar metricas: NAPE_METRICA, ok, warning...",
};

interface MonitorTabProps {
  monitorData: MonitorData | null;
  onRefresh: () => Promise<void>;
  /** Base do nape-api local (ex.: http://127.0.0.1:5000/). */
  panelUrl?: string;
  /** Painel Flask respondendo em /health (sistema iniciado pela central). */
  systemRunning?: boolean;
}

function panelSpaUrl(panelUrl: string, path: "watcher" | "atlas"): string {
  try {
    return new URL(`${path}/`, panelUrl).href;
  } catch {
    return `/${path}/`;
  }
}

function filterLines(lines: MonitorLine[], filter: string): MonitorLine[] {
  if (!filter.trim()) {
    return lines;
  }
  const term = filter.toLowerCase();
  return lines.filter((line) => line.raw.toLowerCase().includes(term));
}

function formatTime(date: Date): string {
  return date.toLocaleTimeString("pt-BR", { hour: "2-digit", minute: "2-digit", second: "2-digit" });
}

export function MonitorTab({
  monitorData,
  onRefresh,
  panelUrl = "http://127.0.0.1:5000/",
  systemRunning = false,
}: MonitorTabProps) {
  const watcherHref = panelSpaUrl(panelUrl, "watcher");
  const atlasHref = panelSpaUrl(panelUrl, "atlas");
  const [subtab, setSubtab] = useState<MonitorSubtab>("live");
  const [filter, setFilter] = useState("");
  const [refreshing, setRefreshing] = useState(false);
  const [lastUpdatedAt, setLastUpdatedAt] = useState<Date | null>(null);
  const [autoScroll, setAutoScroll] = useState(true);
  const [metricClearedAfter, setMetricClearedAfter] = useState<string | null>(null);
  const scrollRef = useRef<HTMLDivElement>(null);

  const filteredLines = useMemo(
    () => filterLines(monitorData?.lines ?? [], filter),
    [monitorData?.lines, filter],
  );
  const metricLines = useMemo(() => {
    const lines = monitorData?.metric_lines ?? [];
    if (metricClearedAfter === null) {
      return lines;
    }
    for (let index = lines.length - 1; index >= 0; index -= 1) {
      if (lines[index].raw === metricClearedAfter) {
        return lines.slice(index + 1);
      }
    }
    // Ultima linha limpa saiu da janela do log: tudo o que resta e novo.
    return lines;
  }, [monitorData?.metric_lines, metricClearedAfter]);
  const filteredMetricLines = useMemo(
    () => filterLines(metricLines, filter),
    [metricLines, filter],
  );
  useEffect(() => {
    if (monitorData) {
      setLastUpdatedAt(new Date());
    }
  }, [monitorData]);

  useEffect(() => {
    if (subtab !== "live" && subtab !== "metrica") {
      return;
    }
    if (!autoScroll) {
      return;
    }
    const container = scrollRef.current;
    if (container) {
      container.scrollTop = container.scrollHeight;
    }
  }, [subtab, filteredLines, filteredMetricLines, monitorData, autoScroll]);

  function handleClearMetrics() {
    const lines = monitorData?.metric_lines ?? [];
    if (lines.length) {
      setMetricClearedAfter(lines[lines.length - 1].raw);
    }
  }

  async function handleRefresh() {
    setRefreshing(true);
    try {
      await onRefresh();
      setLastUpdatedAt(new Date());
    } finally {
      setRefreshing(false);
    }
  }

  function handleSubtabChange(next: MonitorSubtab) {
    setSubtab(next);
    setFilter("");
  }

  const visibleCount = subtab === "live" ? filteredLines.length : filteredMetricLines.length;
  const totalCount = subtab === "live" ? monitorData?.lines.length ?? 0 : metricLines.length;

  return (
    <div className="flex min-h-0 flex-col gap-3 lg:max-h-[calc(100vh-7.5rem)] lg:h-full">
      <div className="shrink-0 rounded-xl border border-line bg-panel p-3 shadow-sm">
        <div className="flex flex-col gap-3 lg:flex-row lg:items-center lg:justify-between">
          <div className="flex flex-wrap gap-1.5">
            {SUBTABS.map((tab) => (
              <button
                key={tab.id}
                type="button"
                className={`rounded-full px-3 py-1.5 text-xs font-semibold transition ${
                  subtab === tab.id
                    ? "bg-gradient-to-r from-accent to-blue text-white shadow-sm"
                    : "bg-slate-50 text-muted hover:text-ink"
                }`}
                onClick={() => handleSubtabChange(tab.id)}
              >
                {tab.label}
              </button>
            ))}
          </div>

          <div className="flex flex-1 flex-wrap items-center gap-2 lg:justify-end">
            <input
              className="min-w-[200px] flex-1 rounded-lg border border-line bg-white px-3 py-2 text-sm text-ink outline-none transition focus:border-accent lg:max-w-xs"
              placeholder={FILTER_PLACEHOLDERS[subtab]}
              value={filter}
              onChange={(event) => setFilter(event.target.value)}
              aria-label="Filtrar conteudo do monitor"
            />
            <button
              type="button"
              className="shrink-0 rounded-full border border-line bg-slate-50 px-4 py-2 text-xs font-semibold text-accent transition hover:bg-accentSoft disabled:opacity-60"
              onClick={() => void handleRefresh()}
              disabled={refreshing}
            >
              {refreshing ? "Atualizando..." : "Atualizar agora"}
            </button>
            {systemRunning ? (
              <>
                <a
                  className="inline-flex shrink-0 items-center justify-center rounded-full bg-gradient-to-r from-accent to-blue px-4 py-2 text-xs font-semibold text-white shadow-sm transition hover:opacity-95 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2"
                  href={watcherHref}
                  target="_blank"
                  rel="noreferrer"
                  title={watcherHref}
                >
                  Abrir Watcher
                </a>
                <a
                  className="inline-flex shrink-0 items-center justify-center rounded-full bg-gradient-to-r from-accent to-blue px-4 py-2 text-xs font-semibold text-white shadow-sm transition hover:opacity-95 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-accent focus-visible:ring-offset-2"
                  href={atlasHref}
                  target="_blank"
                  rel="noreferrer"
                  title={atlasHref}
                >
                  Abrir Atlas
                </a>
              </>
            ) : (
              <>
                <button
                  type="button"
                  className="inline-flex shrink-0 cursor-not-allowed items-center justify-center rounded-full border border-line bg-slate-100 px-4 py-2 text-xs font-semibold text-muted opacity-70"
                  disabled
                  title="Inicie o sistema na aba Rotina diaria para abrir o Watcher no nape-api local."
                >
                  Watcher (inicie o sistema)
                </button>
                <button
                  type="button"
                  className="inline-flex shrink-0 cursor-not-allowed items-center justify-center rounded-full border border-line bg-slate-100 px-4 py-2 text-xs font-semibold text-muted opacity-70"
                  disabled
                  title="Inicie o sistema na aba Rotina diaria para abrir o Atlas no nape-api local."
                >
                  Atlas (inicie o sistema)
                </button>
              </>
            )}
          </div>
        </div>
      </div>

      <div className="flex min-h-0 flex-1 flex-col overflow-hidden rounded-xl border border-line bg-panel shadow-sm">
        {subtab === "live" ? (
          <MonitorSubtabBar
            pathLabel={monitorData?.log_path_short || "Log do sistema ainda indisponivel"}
            pathTitle={monitorData?.log_path_short}
            lineHint={
              monitorData?.lines.length != null
                ? ` · ${monitorData.lines.length} linha(s) na janela`
                : null
            }
            autoScroll={autoScroll}
            onAutoScrollChange={setAutoScroll}
          />
        ) : null}
        {subtab === "metrica" ? (
          <MonitorSubtabBar
            pathLabel={monitorData?.metric_log_path_short || "nape_metrica.log ainda nao criado"}
            pathTitle={monitorData?.metric_log_path_short}
            lineHint={
              monitorData?.metric_line_count != null
                ? ` · ${monitorData.metric_line_count} linha(s) na janela`
                : null
            }
            autoScroll={autoScroll}
            onAutoScrollChange={setAutoScroll}
            trailing={
              <button
                type="button"
                className="rounded-full border border-line bg-slate-50 px-3 py-1 text-xs font-semibold text-accent transition hover:bg-accentSoft disabled:opacity-60"
                onClick={handleClearMetrics}
                disabled={!metricLines.length}
                title="Limpar o conteudo do terminal de metricas"
              >
                Clear
              </button>
            }
          />
        ) : null}

        <div ref={scrollRef} className="min-h-0 flex-1 overflow-y-auto p-3">
          {subtab === "live" ? (
            <LogTerminal
              lines={filteredLines}
              emptyMessage="Nenhuma linha corresponde ao filtro atual."
              borderClass="border-[#2d4e4a]"
              bgClass="bg-[#0f172a]"
            />
          ) : null}

          {subtab === "metrica" ? (
            <LogTerminal
              lines={filteredMetricLines}
              emptyMessage={
                metricClearedAfter !== null
                  ? "Terminal limpo. Aguardando novas metricas..."
                  : "Nenhuma metrica NAPE_METRICA ainda."
              }
              borderClass="border-[#1e3a5f]"
              bgClass="bg-[#0b1628]"
              colorizeMetric
            />
          ) : null}

        </div>

        <footer className="flex shrink-0 flex-wrap items-center gap-x-3 gap-y-1 border-t border-line px-3 py-2 text-xs text-muted">
          <span>
            Ultima atualizacao: {lastUpdatedAt ? formatTime(lastUpdatedAt) : "—"}
          </span>
          <span aria-hidden="true">·</span>
          <span>
            {visibleCount} exibida(s)
            {filter.trim() ? ` de ${totalCount}` : null}
          </span>
          <span aria-hidden="true">·</span>
          <span>Auto-refresh 5s</span>
          {subtab === "live" && monitorData?.log_path_short ? (
            <>
              <span aria-hidden="true">·</span>
              <span className="truncate" title={monitorData.log_path_short}>
                {monitorData.log_path_short}
              </span>
            </>
          ) : null}
        </footer>
      </div>
    </div>
  );
}

function MonitorSubtabBar({
  pathLabel,
  pathTitle,
  lineHint,
  autoScroll,
  onAutoScrollChange,
  trailing,
}: {
  pathLabel: string;
  pathTitle?: string;
  lineHint: string | null;
  autoScroll: boolean;
  onAutoScrollChange: (value: boolean | ((current: boolean) => boolean)) => void;
  trailing?: ReactNode;
}) {
  return (
    <div className="flex shrink-0 flex-wrap items-center justify-between gap-2 border-b border-line px-3 py-2">
      <p className="min-w-0 truncate text-xs text-muted" title={pathTitle}>
        {pathLabel}
        {lineHint}
      </p>
      <div className="flex shrink-0 items-center gap-2">
        <button
          type="button"
          role="switch"
          aria-checked={autoScroll}
          className="flex items-center gap-2 rounded-full border border-line bg-slate-50 px-3 py-1 text-xs font-semibold text-ink transition hover:bg-accentSoft"
          onClick={() => onAutoScrollChange((current) => !current)}
          title="Rolar automaticamente para a ultima linha"
        >
          <span>Auto Rolagem</span>
          <span
            className={`relative inline-flex h-4 w-7 items-center rounded-full transition ${
              autoScroll ? "bg-accent" : "bg-slate-300"
            }`}
          >
            <span
              className={`inline-block h-3 w-3 rounded-full bg-white shadow transition ${
                autoScroll ? "translate-x-3.5" : "translate-x-0.5"
              }`}
            />
          </span>
          <span className={autoScroll ? "text-accent" : "text-muted"}>{autoScroll ? "ON" : "OFF"}</span>
        </button>
        {trailing}
      </div>
    </div>
  );
}

function LogTerminal({
  lines,
  emptyMessage,
  borderClass,
  bgClass,
  colorizeMetric = false,
}: {
  lines: MonitorLine[];
  emptyMessage: string;
  borderClass: string;
  bgClass: string;
  colorizeMetric?: boolean;
}) {
  return (
    <div className={`rounded-lg border p-3 text-sm text-slate-100 ${borderClass} ${bgClass}`}>
      <div className="font-mono text-[13px] leading-relaxed">
        {lines.length ? (
          lines.map((line, index) => (
            <div
              key={`${line.raw}-${index}`}
              className={`border-b border-white/5 py-0.5 whitespace-pre-wrap break-words ${
                colorizeMetric
                  ? line.css_class === "ok"
                    ? "text-emerald-300"
                    : line.css_class === "warning"
                      ? "text-amber-300"
                      : "text-slate-200"
                  : ""
              }`}
            >
              {line.raw}
            </div>
          ))
        ) : (
          <div className="py-1 text-slate-400">{emptyMessage}</div>
        )}
      </div>
    </div>
  );
}
