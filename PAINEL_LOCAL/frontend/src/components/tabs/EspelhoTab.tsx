import { useEffect, useState } from "react";
import { aplicarEspelho, baixarEspelho, fetchEspelhoConexoes, fetchEspelhoLog, fetchEspelhoState, validarEspelho } from "../../api";
import type { AppTab } from "../../constants/tabs";
import type { EspelhoState } from "../../types";

function chip(ok: boolean | null, label: string) {
  const tone = ok === null ? "bg-slate-100 text-muted" : ok ? "bg-accentSoft text-accent" : "bg-dangerSoft text-danger";
  return <span className={`rounded-full px-2.5 py-1 text-[10px] font-semibold ${tone}`}>{label}</span>;
}

function formatar(iso: string | null) {
  if (!iso) {
    return "—";
  }
  const data = new Date(iso);
  if (Number.isNaN(data.getTime())) {
    return iso;
  }
  return data.toLocaleString("pt-BR");
}

export function EspelhoTab({ onTabChange }: { onTabChange?: (tab: AppTab) => void }) {
  const [estado, setEstado] = useState<EspelhoState | null>(null);
  const [log, setLog] = useState<string>("");
  const [erro, setErro] = useState<string | null>(null);
  const [ocupado, setOcupado] = useState<string | null>(null);
  const [confirmar, setConfirmar] = useState(false);
  const [confirmarFull, setConfirmarFull] = useState(false);
  const [diffAberto, setDiffAberto] = useState(false);
  const [conexaoPrd, setConexaoPrd] = useState<boolean | null>(null);
  const [conexaoApp, setConexaoApp] = useState<boolean | null>(null);

  async function atualizar() {
    const payload = await fetchEspelhoState();
    setEstado(payload);
    if (payload.run_id) {
      const texto = await fetchEspelhoLog(payload.run_id);
      setLog(texto.linhas.join("\n"));
    }
  }

  async function sondar() {
    const conexoes = await fetchEspelhoConexoes();
    setConexaoPrd(conexoes.prd);
    setConexaoApp(conexoes.app);
  }

  useEffect(() => {
    void atualizar().catch((exc: unknown) => setErro(exc instanceof Error ? exc.message : "falha ao ler estado"));
    void sondar().catch(() => undefined);
    const timer = window.setInterval(() => {
      void atualizar().catch(() => undefined);
    }, 4000);
    return () => window.clearInterval(timer);
  }, []);

  async function acao(nome: string, fn: () => Promise<{ ok: boolean; erro?: string }>) {
    setOcupado(nome);
    setErro(null);
    try {
      const resposta = await fn();
      if (!resposta.ok) {
        setErro(resposta.erro || "ação recusada");
      }
      await atualizar();
    } catch (exc: unknown) {
      setErro(exc instanceof Error ? exc.message : "falha na ação");
    } finally {
      setOcupado(null);
    }
  }

  const fase = estado?.phase ?? "…";
  const jobAtivo = fase === "baixando" || fase === "aplicando" || fase === "gerando_rollups" || fase === "checando_schema";
  const schemaOk = estado?.schema_ok === true;
  const podeBaixar = Boolean(estado?.lock_livre) && !jobAtivo && schemaOk !== false;
  const podeAplicar = Boolean(estado?.lock_livre && estado.worker_parado && estado.run_id && schemaOk) && !jobAtivo;

  return (
    <div className="flex min-h-0 flex-col gap-3">
      <section className="rounded-xl border border-line bg-panel p-4 shadow-sm">
        <p className="text-[10px] font-bold uppercase tracking-[0.16em] text-accent">Espelho PRD → APP</p>
        <div className="mt-2 flex flex-wrap items-center justify-between gap-3">
          <h2 className="text-base font-semibold text-ink">Fase: {fase}</h2>
          <span className="rounded-full bg-accentSoft px-3 py-1.5 text-xs font-semibold text-accent">
            {estado?.modo === "diff_14d" ? "Diff 14 dias" : "Primeira carga"}
          </span>
        </div>
        <p className="mt-2 text-xs text-muted">
          Último download: {formatar(estado?.last_download_at ?? null)} · Última aplicação: {formatar(estado?.last_apply_at ?? null)}
        </p>
        <p className="mt-1 text-xs text-muted">run {estado?.run_id || "—"} · {estado?.progress || ""}</p>
        {estado?.fingerprint_desatualizado ? (
          <p className="mt-2 text-xs font-semibold text-danger">O schema do PRD mudou desde o último apply.</p>
        ) : null}
        {estado?.error ? <p className="mt-2 text-xs text-danger">{estado.error}</p> : null}
        {(estado?.avisos ?? []).map((aviso) => (
          <p key={aviso} className="mt-2 text-xs font-semibold text-amber">
            {aviso}
          </p>
        ))}
        {erro ? <p className="mt-2 text-xs text-danger">{erro}</p> : null}
      </section>

      <section className="rounded-xl border border-line bg-panel p-4 shadow-sm">
        <p className="text-[10px] font-bold uppercase tracking-[0.16em] text-accent">Pré-requisitos</p>
        <div className="mt-3 flex flex-wrap gap-2">
          {chip(conexaoPrd, conexaoPrd ? "Conexão PRD OK" : "Conexão PRD")}
          {chip(conexaoApp, conexaoApp ? "Conexão APP OK" : "Conexão APP")}
          {chip(estado?.schema_ok ?? null, estado?.schema_ok ? "Schema APP ≡ PRD" : "Schema")}
          {chip(estado?.worker_parado ?? null, estado?.worker_parado ? "Worker parado" : "Worker")}
          {chip(estado?.lock_livre ?? null, estado?.lock_livre ? "Lock livre" : "Job ativo")}
        </div>
        {estado?.worker_detalhe ? <p className="mt-2 text-xs text-muted">{estado.worker_detalhe}</p> : null}
      </section>

      <section className="rounded-xl border border-line bg-panel p-4 shadow-sm">
        <p className="text-[10px] font-bold uppercase tracking-[0.16em] text-accent">Tabelas do último run</p>
        <p className="mt-1 text-[11px] text-muted">
          PRD (ref.) = total atual no PRD · Baixadas = linhas do staging · APP = contagem ao vivo no MySQL APP
        </p>
        <div className="mt-3 overflow-x-auto">
          <table className="w-full text-left text-xs">
            <thead className="text-muted">
              <tr>
                <th className="py-1 pr-3 font-semibold">Tabela</th>
                <th className="py-1 pr-3 font-semibold">Processos</th>
                <th className="py-1 pr-3 font-semibold">PRD (ref.)</th>
                <th className="py-1 pr-3 font-semibold">Baixadas</th>
                <th className="py-1 font-semibold">APP</th>
              </tr>
            </thead>
            <tbody>
              {(estado?.tables ?? []).map((linha) => (
                <tr key={linha.table} className="border-t border-line">
                  <td className="py-1 pr-3">{linha.table}</td>
                  <td className="py-1 pr-3">{linha.distinct_nuprocesso ?? "—"}</td>
                  <td className="py-1 pr-3">{linha.rows_prd ?? "—"}</td>
                  <td className="py-1 pr-3">{linha.rows_downloaded ?? "—"}</td>
                  <td className="py-1">{linha.rows_app ?? "—"}</td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </section>

      <section className="rounded-xl border border-line bg-panel p-4 shadow-sm">
        <div className="flex flex-wrap gap-2">
          <button
            type="button"
            className="rounded-full border border-line bg-slate-50 px-4 py-2 text-sm font-semibold"
            disabled={ocupado !== null}
            onClick={() => void acao("validar", validarEspelho)}
          >
            {ocupado === "validar" ? "Validando..." : "Validar schema"}
          </button>
          <button
            type="button"
            className="rounded-full bg-gradient-to-r from-accent to-blue px-4 py-2 text-sm font-semibold text-white disabled:opacity-60"
            disabled={!podeBaixar || ocupado !== null}
            onClick={() => void acao("baixar", baixarEspelho)}
          >
            {ocupado === "baixar" ? "Iniciando..." : "Baixar do PRD"}
          </button>
          <button
            type="button"
            className="rounded-full bg-gradient-to-r from-accent to-blue px-4 py-2 text-sm font-semibold text-white disabled:opacity-60"
            disabled={!podeAplicar || ocupado !== null}
            onClick={() => setConfirmar(true)}
          >
            Aplicar no APP
          </button>
          <button
            type="button"
            className="rounded-full border border-line bg-slate-50 px-4 py-2 text-sm font-semibold"
            disabled={ocupado !== null}
            onClick={() => {
              void atualizar();
              void sondar();
            }}
          >
            Atualizar painel
          </button>
          <button
            type="button"
            className="rounded-full border border-line px-4 py-2 text-sm font-semibold disabled:opacity-60"
            disabled={!podeBaixar || ocupado !== null}
            onClick={() => setConfirmarFull(true)}
          >
            Recarga completa
          </button>
          <button
            type="button"
            className="rounded-full border border-line px-4 py-2 text-sm font-semibold"
            onClick={() => setDiffAberto((aberto) => !aberto)}
          >
            {diffAberto ? "Ocultar diferenças" : "Diferenças de schema"}
          </button>
        </div>
        {diffAberto ? (
          <ul className="mt-3 space-y-1 text-xs">
            {(estado?.blocking ?? []).map((item, index) => (
              <li key={`b-${index}`}>
                bloqueio {item.code} {item.object} {item.column || ""}
              </li>
            ))}
            {(estado?.warnings ?? []).map((item, index) => (
              <li key={`w-${index}`}>
                aviso {item.code} {item.object}
              </li>
            ))}
            {(estado?.blocking.length ?? 0) + (estado?.warnings.length ?? 0) === 0 ? <li>Nenhuma divergência no último relatório.</li> : null}
          </ul>
        ) : null}
        <div className="mt-3 flex flex-wrap gap-3 text-xs">
          <button type="button" className="font-semibold text-accent" onClick={() => onTabChange?.("rotina")}>
            Parar o sistema
          </button>
          <button type="button" className="font-semibold text-accent" onClick={() => onTabChange?.("monitoramento")}>
            Monitoramento
          </button>
          <a className="font-semibold text-accent" href="http://127.0.0.1:5000/watcher/" target="_blank" rel="noreferrer">
            Watcher local
          </a>
        </div>
      </section>

      <section className="rounded-xl border border-line bg-panel p-4 shadow-sm">
        <p className="text-[10px] font-bold uppercase tracking-[0.16em] text-accent">Log</p>
        <textarea className="mt-2 h-48 w-full rounded-lg border border-line bg-slate-50 p-2 font-mono text-[11px]" readOnly value={log} />
      </section>

      {confirmarFull ? (
        <div className="fixed inset-0 z-20 flex items-center justify-center bg-black/40 p-4">
          <div className="max-w-lg rounded-xl border border-line bg-panel p-4 shadow-sm">
            <p className="text-[10px] font-bold uppercase tracking-[0.16em] text-accent">Recarga completa</p>
            <p className="mt-2 text-sm text-ink">
              Ignora o diff de 14 dias e baixa de novo todas as tabelas do PRD. Nada é gravado no PRD nem no APP nesta etapa.
            </p>
            <div className="mt-4 flex gap-2">
              <button type="button" className="rounded-full border border-line px-4 py-2 text-sm" onClick={() => setConfirmarFull(false)}>
                Cancelar
              </button>
              <button
                type="button"
                className="rounded-full bg-gradient-to-r from-accent to-blue px-4 py-2 text-sm font-semibold text-white"
                onClick={() => {
                  setConfirmarFull(false);
                  void acao("baixar", () => baixarEspelho(true));
                }}
              >
                Baixar tudo
              </button>
            </div>
          </div>
        </div>
      ) : null}

      {confirmar ? (
        <div className="fixed inset-0 z-20 flex items-center justify-center bg-black/40 p-4">
          <div className="max-w-lg rounded-xl border border-line bg-panel p-4 shadow-sm">
            <p className="text-[10px] font-bold uppercase tracking-[0.16em] text-accent">Confirmar apply</p>
            <p className="mt-2 text-sm text-ink">
              Isso substitui no MySQL APP os dados do espelho pelo staging do PRD. Há dados pessoais de produção. Um backup local é gerado antes. O PRD não é alterado.
            </p>
            <p className="mt-2 text-xs text-muted">
              Modo: {estado?.modo === "diff_14d" ? "diff de 14 dias" : "carga completa"} · run {estado?.run_id}
            </p>
            <div className="mt-4 flex gap-2">
              <button type="button" className="rounded-full border border-line px-4 py-2 text-sm" onClick={() => setConfirmar(false)}>
                Cancelar
              </button>
              <button
                type="button"
                className="rounded-full bg-gradient-to-r from-accent to-blue px-4 py-2 text-sm font-semibold text-white"
                onClick={() => {
                  setConfirmar(false);
                  void acao("aplicar", aplicarEspelho);
                }}
              >
                Aplicar no APP
              </button>
            </div>
          </div>
        </div>
      ) : null}
    </div>
  );
}
