import { useEffect } from "react";

import type { FlowId } from "./flowTypes";

interface FlowCreationHelperModalProps {
  open: boolean;
  onClose: () => void;
  flowKey: FlowId;
  draftVersionId: string;
}

const FLOW_LABELS: Record<FlowId, string> = {
  enderecos: "Enderecos",
  obitos: "Obitos",
};

export function FlowCreationHelperModal({ open, onClose, flowKey, draftVersionId }: FlowCreationHelperModalProps) {
  useEffect(() => {
    if (!open) {
      return;
    }
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        onClose();
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [open, onClose]);

  if (!open) {
    return null;
  }

  const modeLabel = FLOW_LABELS[flowKey];
  const versionHint = draftVersionId || "(escolha uma pasta em VERSOES/)";

  return (
    <div className="fixed inset-0 z-50 flex items-center justify-center p-4" role="presentation">
      <button
        type="button"
        className="absolute inset-0 bg-slate-900/40"
        aria-label="Fechar ajuda"
        onClick={onClose}
      />
      <div
        role="dialog"
        aria-modal="true"
        aria-labelledby="flow-helper-title"
        className="relative z-10 flex max-h-[min(85vh,640px)] w-full max-w-lg flex-col overflow-hidden rounded-xl border border-line bg-panel shadow-lg"
      >
        <header className="flex shrink-0 items-start justify-between gap-3 border-b border-line px-4 py-3">
          <div>
            <p className="text-[10px] font-bold uppercase tracking-[0.16em] text-accent">Ajuda</p>
            <h2 id="flow-helper-title" className="mt-0.5 text-base font-semibold text-ink">
              Criar fluxograma com IA externa
            </h2>
            <p className="mt-1 text-xs text-muted">
              Modo atual: <strong className="font-semibold text-ink">{modeLabel}</strong> · Versao local:{" "}
              <strong className="font-mono text-[11px] font-semibold text-ink">{versionHint}</strong>
            </p>
          </div>
          <button
            type="button"
            onClick={onClose}
            className="rounded-full border border-line bg-white px-2.5 py-1 text-xs font-semibold text-muted hover:text-ink"
          >
            Fechar
          </button>
        </header>

        <div className="min-h-0 flex-1 overflow-y-auto px-4 py-3 text-xs leading-relaxed text-slate-700">
          <p className="mb-3 text-muted">
            Cada versao de codigo tem ate dois fluxogramas no Supabase: <strong>enderecos</strong> e{" "}
            <strong>obitos</strong>. Repita estes passos para o outro modo se precisar dos dois.
          </p>

          <ol className="list-decimal space-y-3 pl-4">
            <li>
              <span className="font-semibold text-ink">Escolher o modo</span>
              <p className="mt-0.5 text-muted">
                Use os botoes Enderecos ou Obitos no topo. O cadastro de rascunho usa o modo selecionado agora (
                {modeLabel}).
              </p>
            </li>
            <li>
              <span className="font-semibold text-ink">Cadastrar rascunho</span>
              <p className="mt-0.5 text-muted">
                Selecione a versao em VERSOES/ (ex.: <span className="font-mono">{versionHint}</span>) e clique em
                Cadastrar rascunho. Cria o documento no Supabase ainda sem diagrama. Se o par versao+modo ja existir,
                o cadastro e recusado.
              </p>
            </li>
            <li>
              <span className="font-semibold text-ink">Baixar pacote IA</span>
              <p className="mt-0.5 text-muted">
                Baixa um ZIP com prompt, schema JSON, manifesto e trechos de codigo de{" "}
                <span className="font-mono">VERSOES/…/ajustado/nape-api</span>. Envie o pacote a uma IA externa.
              </p>
            </li>
            <li>
              <span className="font-semibold text-ink">Gerar e importar JSON</span>
              <p className="mt-0.5 text-muted">
                A IA deve devolver um unico JSON de definicao (fases, nos, arestas), sem nos sentinela ghost-*. Clique
                Importar JSON. Se a validacao falhar, o rascunho no servidor nao muda.
              </p>
            </li>
            <li>
              <span className="font-semibold text-ink">Revisar e publicar</span>
              <p className="mt-0.5 text-muted">
                Confira o diagrama na tela e clique Publicar. So entao o fluxo entra no seletor de fluxogramas
                publicados e fica disponivel em outras maquinas.
              </p>
            </li>
            <li>
              <span className="font-semibold text-ink">Ajustar layout (opcional)</span>
              <p className="mt-0.5 text-muted">
                Com status publicado, abra Edicao, arraste nos e conexoes e use Salvar para gravar o layout no Supabase
                (nao ha autosave por arraste).
              </p>
            </li>
          </ol>

          <div className="mt-4 rounded-lg border border-line bg-slate-50/80 px-3 py-2 text-[11px] text-muted">
            <p className="font-semibold text-slate-600">Resumo rapido</p>
            <p className="mt-1 font-mono text-[10px] leading-snug text-slate-600">
              {modeLabel} → versao local → Cadastrar rascunho → Baixar pacote IA → Importar JSON → Publicar → (Edicao +
              Salvar)
            </p>
          </div>
        </div>
      </div>
    </div>
  );
}
