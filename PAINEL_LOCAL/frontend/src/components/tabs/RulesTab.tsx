import { useCallback, useEffect, useMemo, useRef, useState } from "react";

import {
  createFlowDocumentDraft,
  fetchFlowDocument,
  fetchFlowDocuments,
  flowDocumentPackageUrl,
  importFlowDefinition,
  publishFlowDocument,
} from "../../api";
import type { FlowDocumentListItem, LocalVersionOption } from "../../types";
import { flowDefinitions } from "./flow/flowDefaults";
import { FlowDiagram } from "./flow/FlowDiagram";
import { offlineFallbackDefinition, storedDefinitionToFlowDefinition } from "./flow/flowDocumentUtils";
import type { FlowDefinition, FlowId } from "./flow/flowTypes";
import { FlowCreationHelperModal } from "./flow/FlowCreationHelperModal";
import { useFlowLayout } from "./flow/useFlowLayout";

interface RulesTabProps {
  activeVersionId: string;
}

function pickInitialSelection(
  items: FlowDocumentListItem[],
  activeVersionId: string,
  flowKey: FlowId,
): { versionId: string; flowKey: FlowId } | null {
  const published = items.filter((item) => item.status === "publicado");
  const matchActive = published.find((item) => item.version_id === activeVersionId && item.flow_key === flowKey);
  if (matchActive) {
    return { versionId: matchActive.version_id, flowKey: matchActive.flow_key as FlowId };
  }
  const matchFlow = published.find((item) => item.flow_key === flowKey);
  if (matchFlow) {
    return { versionId: matchFlow.version_id, flowKey: matchFlow.flow_key as FlowId };
  }
  const anyPublished = published[0];
  if (anyPublished) {
    return { versionId: anyPublished.version_id, flowKey: anyPublished.flow_key as FlowId };
  }
  return null;
}

function FlowSection({
  definition,
  documentKey,
  versionLabel,
  documentStatus,
}: {
  definition: FlowDefinition;
  documentKey: { versionId: string; flowKey: FlowId } | null;
  versionLabel: string;
  documentStatus: string;
}) {
  const controller = useFlowLayout(definition, documentKey);

  return (
    <div className="flex min-h-0 flex-col gap-3">
      <section className="rounded-xl border border-line bg-panel p-3 shadow-sm">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <p className="text-[10px] font-bold uppercase tracking-[0.16em] text-accent">Regras do robo</p>
            <h2 className="mt-0.5 text-base font-semibold text-ink">{definition.title}</h2>
            <p className="mt-1 text-xs text-muted">
              {definition.subtitle} No modo edicao e possivel arrastar os nos e ajustar conexoes; use Salvar para
              persistir no Supabase.
            </p>
          </div>
          <div className="flex flex-col items-end gap-1">
            <span className="rounded-full border border-line bg-white px-3 py-1.5 font-mono text-[10px] text-slate-600">
              {versionLabel}
            </span>
            <span className="text-[10px] font-semibold uppercase tracking-wide text-muted">{documentStatus}</span>
          </div>
        </div>
      </section>
      <FlowDiagram definition={definition} controller={controller} />
    </div>
  );
}

export function RulesTab({ activeVersionId }: RulesTabProps) {
  const [mode, setMode] = useState<FlowId>("enderecos");
  const [section, setSection] = useState<"flow" | "tests">("flow");
  const [catalog, setCatalog] = useState<FlowDocumentListItem[]>([]);
  const [localVersions, setLocalVersions] = useState<LocalVersionOption[]>([]);
  const [backend, setBackend] = useState("");
  const [selection, setSelection] = useState<{ versionId: string; flowKey: FlowId } | null>(null);
  const [definition, setDefinition] = useState<FlowDefinition | null>(null);
  const [documentStatus, setDocumentStatus] = useState("");
  const [loadError, setLoadError] = useState("");
  const [adminMessage, setAdminMessage] = useState("");
  const [draftVersionId, setDraftVersionId] = useState("");
  const [busy, setBusy] = useState(false);
  const [helperOpen, setHelperOpen] = useState(false);
  const importRef = useRef<HTMLInputElement | null>(null);

  const refreshCatalog = useCallback(async () => {
    const data = await fetchFlowDocuments(true);
    setCatalog(data.items);
    setLocalVersions(data.local_versions);
    setBackend(data.backend);
    return data.items;
  }, []);

  useEffect(() => {
    void refreshCatalog()
      .then((items) => {
        setSelection((current) => current ?? pickInitialSelection(items, activeVersionId, mode));
      })
      .catch(() => setLoadError("Nao foi possivel listar fluxogramas."));
  }, [activeVersionId, mode, refreshCatalog]);

  useEffect(() => {
    if (!selection) {
      const fallback = offlineFallbackDefinition(activeVersionId, mode) ?? flowDefinitions[mode];
      setDefinition(fallback);
      setDocumentStatus("sem documento remoto");
      return;
    }
    let active = true;
    void (async () => {
      setLoadError("");
      try {
        const detail = await fetchFlowDocument(selection.versionId, selection.flowKey);
        if (!active) {
          return;
        }
        const doc = detail.document;
        setDocumentStatus(doc.status);
        const fromStore = storedDefinitionToFlowDefinition(doc.definition, selection.flowKey);
        if (fromStore) {
          setDefinition(fromStore);
          return;
        }
        const offline = offlineFallbackDefinition(selection.versionId, selection.flowKey);
        if (offline) {
          setDefinition(offline);
          setLoadError("Definicao remota ausente; exibindo fallback compilado.");
          return;
        }
        setDefinition(null);
        setLoadError("Este documento ainda nao tem definicao importada.");
      } catch {
        if (!active) {
          return;
        }
        const offline = offlineFallbackDefinition(selection.versionId, selection.flowKey);
        setDefinition(offline ?? flowDefinitions[selection.flowKey]);
        setDocumentStatus("offline");
        setLoadError("Backend indisponivel; exibindo fallback local quando existir.");
      }
    })();
    return () => {
      active = false;
    };
  }, [selection, activeVersionId, mode]);

  const publishedOptions = useMemo(
    () => catalog.filter((item) => item.status === "publicado"),
    [catalog],
  );

  const selectedMeta = useMemo(
    () => catalog.find((item) => item.version_id === selection?.versionId && item.flow_key === selection?.flowKey),
    [catalog, selection],
  );

  const versionLabel = selectedMeta?.version_title ?? selection?.versionId ?? activeVersionId;

  const tryChangeMode = (next: FlowId) => {
    if (section !== "flow") {
      setMode(next);
      return;
    }
    const target = pickInitialSelection(catalog, activeVersionId, next);
    setMode(next);
    setSelection(target);
  };

  const trySelectDocument = (versionId: string, flowKey: FlowId) => {
    setSelection({ versionId, flowKey });
    setMode(flowKey);
  };

  const handleCreateDraft = async () => {
    if (!draftVersionId) {
      setAdminMessage("Escolha uma versao local.");
      return;
    }
    setBusy(true);
    setAdminMessage("");
    try {
      const result = await createFlowDocumentDraft(draftVersionId, mode);
      if (!result.ok) {
        setAdminMessage(result.erro ?? "Falha ao cadastrar.");
        return;
      }
      await refreshCatalog();
      setSelection({ versionId: draftVersionId, flowKey: mode });
      setAdminMessage("Rascunho cadastrado.");
    } catch {
      setAdminMessage("Falha ao cadastrar rascunho.");
    } finally {
      setBusy(false);
    }
  };

  const handleImportDefinition = async (file: File) => {
    if (!selection) {
      setAdminMessage("Selecione um documento rascunho.");
      return;
    }
    setBusy(true);
    setAdminMessage("");
    try {
      const text = await file.text();
      const payload = JSON.parse(text) as Record<string, unknown>;
      const result = await importFlowDefinition(selection.versionId, selection.flowKey, payload);
      if (!result.ok) {
        setAdminMessage(result.erro ?? "Importacao recusada.");
        return;
      }
      await refreshCatalog();
      setDocumentStatus(result.document.status);
      const parsed = storedDefinitionToFlowDefinition(result.document.definition, selection.flowKey);
      if (parsed) {
        setDefinition(parsed);
      }
      setAdminMessage("Definicao importada. Revise e publique.");
    } catch {
      setAdminMessage("JSON invalido ou erro na importacao.");
    } finally {
      setBusy(false);
    }
  };

  const handlePublish = async () => {
    if (!selection) {
      return;
    }
    setBusy(true);
    setAdminMessage("");
    try {
      const result = await publishFlowDocument(selection.versionId, selection.flowKey);
      if (!result.ok) {
        setAdminMessage(result.erro ?? "Falha ao publicar.");
        return;
      }
      await refreshCatalog();
      setDocumentStatus("publicado");
      setAdminMessage("Fluxograma publicado.");
    } catch {
      setAdminMessage("Falha ao publicar.");
    } finally {
      setBusy(false);
    }
  };

  const adminTarget = selection ?? (draftVersionId ? { versionId: draftVersionId, flowKey: mode } : null);

  return (
    <div className="flex min-h-0 flex-col gap-3">
      <section className="rounded-xl border border-line bg-panel p-3 shadow-sm">
        <div className="flex flex-wrap items-center justify-between gap-3">
          <nav className="flex flex-wrap gap-1.5" aria-label="Secoes das regras do robo">
            <button
              type="button"
              aria-pressed={section === "flow"}
              className={`rounded-full px-3 py-1.5 text-xs font-semibold transition ${
                section === "flow" ? "bg-gradient-to-r from-accent to-blue text-white shadow-sm" : "bg-slate-50 text-muted hover:text-ink"
              }`}
              onClick={() => setSection("flow")}
            >
              Fluxos e controles
            </button>
            <button
              type="button"
              aria-pressed={section === "tests"}
              className={`rounded-full px-3 py-1.5 text-xs font-semibold transition ${
                section === "tests" ? "bg-gradient-to-r from-accent to-blue text-white shadow-sm" : "bg-slate-50 text-muted hover:text-ink"
              }`}
              onClick={() => setSection("tests")}
            >
              Testes validados
            </button>
          </nav>
          {section === "flow" ? (
            <div className="flex flex-wrap gap-1.5" aria-label="Modo do fluxo">
              {([
                ["enderecos", "Enderecos"],
                ["obitos", "Obitos"],
              ] as const).map(([id, label]) => (
                <button
                  key={id}
                  type="button"
                  aria-pressed={mode === id}
                  className={`rounded-full border px-3 py-1.5 text-xs font-semibold transition ${
                    mode === id ? "border-accent bg-accentSoft text-accent" : "border-line bg-white text-muted hover:text-ink"
                  }`}
                  onClick={() => tryChangeMode(id)}
                >
                  {label}
                </button>
              ))}
            </div>
          ) : null}
        </div>

        {section === "flow" ? (
          <div className="mt-3 space-y-2 border-t border-line pt-2">
            <div className="flex flex-wrap items-center gap-2">
              <span className="text-[10px] font-bold uppercase tracking-[0.14em] text-slate-400">Versao do codigo</span>
              <select
                className="rounded-lg border border-line bg-white px-2 py-1 text-xs text-ink"
                value={selection ? `${selection.versionId}|${selection.flowKey}` : ""}
                onChange={(event) => {
                  const [versionId, flowKey] = event.target.value.split("|");
                  if (versionId && flowKey) {
                    trySelectDocument(versionId, flowKey as FlowId);
                  }
                }}
              >
                <option value="" disabled>
                  Selecione um fluxograma publicado
                </option>
                {publishedOptions.map((item) => (
                  <option key={`${item.version_id}-${item.flow_key}`} value={`${item.version_id}|${item.flow_key}`}>
                    {item.version_title} · {item.flow_key}
                  </option>
                ))}
              </select>
              <span className="text-[10px] text-muted">Store: {backend || "—"}</span>
            </div>
            {loadError ? <p className="text-xs text-amber-700">{loadError}</p> : null}
          </div>
        ) : null}
      </section>

      {section === "flow" ? (
        <>
          <section className="rounded-xl border border-dashed border-line bg-slate-50/60 p-3 text-xs text-muted">
            <div className="flex flex-wrap items-center justify-between gap-2">
              <p className="text-[10px] font-bold uppercase tracking-[0.14em] text-slate-500">Novo fluxograma (IA externa)</p>
              <button
                type="button"
                className="rounded-full border border-line bg-white px-3 py-1 text-[11px] font-semibold text-accent hover:bg-accentSoft"
                onClick={() => setHelperOpen(true)}
              >
                Como criar?
              </button>
            </div>
            <div className="mt-2 flex flex-wrap items-end gap-2">
              <label className="flex flex-col gap-1">
                <span className="text-[10px] font-semibold uppercase text-slate-400">Versao local</span>
                <select
                  className="rounded-lg border border-line bg-white px-2 py-1 text-xs text-ink"
                  value={draftVersionId}
                  onChange={(event) => setDraftVersionId(event.target.value)}
                >
                  <option value="">Escolher pasta em VERSOES/</option>
                  {localVersions.map((version) => (
                    <option key={version.value} value={version.value}>
                      {version.label}
                    </option>
                  ))}
                </select>
              </label>
              <button
                type="button"
                disabled={busy}
                className="rounded-full border border-line bg-white px-3 py-1.5 text-xs font-semibold text-ink hover:bg-slate-100 disabled:opacity-50"
                onClick={() => void handleCreateDraft()}
              >
                Cadastrar rascunho
              </button>
              {adminTarget ? (
                <a
                  className="rounded-full border border-accent bg-accentSoft px-3 py-1.5 text-xs font-semibold text-accent hover:opacity-90"
                  href={flowDocumentPackageUrl(adminTarget.versionId, adminTarget.flowKey, true)}
                >
                  Baixar pacote IA
                </a>
              ) : null}
              <button
                type="button"
                disabled={busy || !selection}
                className="rounded-full border border-line bg-white px-3 py-1.5 text-xs font-semibold text-ink hover:bg-slate-100 disabled:opacity-50"
                onClick={() => importRef.current?.click()}
              >
                Importar JSON
              </button>
              <input
                ref={importRef}
                type="file"
                accept="application/json,.json"
                className="hidden"
                onChange={(event) => {
                  const file = event.target.files?.[0];
                  event.target.value = "";
                  if (file) {
                    void handleImportDefinition(file);
                  }
                }}
              />
              <button
                type="button"
                disabled={busy || !selection || !selectedMeta?.has_definition}
                className="rounded-full bg-accent px-3 py-1.5 text-xs font-semibold text-white hover:opacity-90 disabled:opacity-50"
                onClick={() => void handlePublish()}
              >
                Publicar
              </button>
            </div>
            {adminMessage ? <p className="mt-2 text-xs font-semibold text-slate-600">{adminMessage}</p> : null}
          </section>

          <FlowCreationHelperModal
            open={helperOpen}
            onClose={() => setHelperOpen(false)}
            flowKey={mode}
            draftVersionId={draftVersionId}
          />

          {definition ? (
            <FlowSection
              key={`${selection?.versionId ?? "local"}-${selection?.flowKey ?? mode}-${definition.title}`}
              definition={definition}
              documentKey={
                selection && documentStatus === "publicado"
                  ? { versionId: selection.versionId, flowKey: selection.flowKey }
                  : null
              }
              versionLabel={versionLabel}
              documentStatus={documentStatus}
            />
          ) : (
            <section className="rounded-xl border border-line bg-panel p-4 shadow-sm">
              <p className="text-sm text-muted">Nenhuma definicao disponivel para exibir.</p>
            </section>
          )}
        </>
      ) : (
        <section className="rounded-xl border border-line bg-panel p-4 shadow-sm">
          <p className="text-sm text-muted">Nenhum conteudo disponivel nesta secao.</p>
        </section>
      )}
    </div>
  );
}
